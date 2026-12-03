#!/usr/bin/env python3
"""Generate the per-project ``*_60_questions.json`` benchmark files.

Each file holds exactly 60 yes/no questions, 20 in each of three categories,
in one canonical phrasing per category::

    component_datasheet  Does the component {ref} have {feature} according to its datasheet?
    spice_behaviour      Does the net {net} maintain a voltage of {volts}V during the entire simulation?
                         Does the net {net} have a steady state voltage of {volts}V after the entire simulation?
    theory_layout        Is the component {ref} connected to {net}?

Question **order is never changed**. Every results CSV under
``outputs/*/results/`` labels its rows ``Q1..Q60`` by position only, so
reordering a questions file silently misaligns every recorded answer. When a
project already has a questions file this script keeps each question at its
existing index and only ever rewrites phrasing and answers in place.

Where answers come from
-----------------------
``theory_layout`` and ``spice_behaviour`` are **derived**: the answer is
computed from the project's own circuit JSON and ngspice ``.raw`` output, so
they are reproducible and verifiable.

``component_datasheet`` is **not** derivable -- the ``{feature}`` phrases are
human-written readings of each datasheet ("a collector base voltage of 50V",
"a 3.6kO pull-up resistor between its data channels"). Those questions are
carried through from the existing file, and for a new project the script
proposes candidates from the datasheet text in ``embeddings/*_chunks.json``
and marks them ``needs_review`` for a human to confirm.

Usage
-----
::

    # report drift between every questions file and the project data
    python scripts/generate_questions.py check

    # rewrite answers/phrasing in place, keeping order (prints a diff first)
    python scripts/generate_questions.py regenerate --write

    # build a fresh 60-question file for a project that has none
    python scripts/generate_questions.py new --project <Name> --write

    # write <board>_120_questions.json beside the 60-question file
    python scripts/generate_questions.py balance --write

    # score the datasheet readers against the curated answers
    python scripts/generate_questions.py score

Where the files live
--------------------
Question sets and their review sidecars sit in a ``questions/`` directory under
each board, away from the netlists and SPICE decks::

    outputs/Clean/<Board>/questions/
        <board>_60_questions.json           curated; the input to everything here
        <board>_120_questions.json          balanced; written by `balance`
        <board>_120_questions_REVIEW.md     the machine-decided answers in it

``balance`` copies the 60 curated questions to Q1..Q60 and adds an
opposite-answer counterpart for each at Q61..Q120, giving 60 YES / 60 NO. It
never modifies the 60-question file, so results already scored against that set
stay matched to it and both sets remain usable.

``configs/projects.json`` points at the 60-question file; point your runner at
the ``_120_questions.json`` path to use the balanced set.

Run from the repo root, or point ``--config`` at ``configs/projects.json``.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import random
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterable

# --------------------------------------------------------------------------- #
# Canonical shape
# --------------------------------------------------------------------------- #

CATEGORIES = ("component_datasheet", "spice_behaviour", "theory_layout")
PER_CATEGORY = 20
TOTAL = PER_CATEGORY * len(CATEGORIES)

T_DATASHEET = "Does the component {ref} have {feature} according to its datasheet?"
T_THEORY = "Is the component {ref} connected to {net}?"
T_SPICE_MAINTAIN = (
    "Does the net {net} maintain a voltage of {volts}V during the entire simulation?"
)
T_SPICE_STEADY = (
    "Does the net {net} have a steady state voltage of {volts}V after the entire simulation?"
)

#: Absolute tolerance, in volts, for calling a trace "at" a voltage.
VOLT_TOL = 0.15

#: Rails offered as plausible wrong answers when building a NO question.
CANDIDATE_RAILS = (0.0, 1.8, 3.3, 5.0, 10.0, 12.0, 24.0)


def fmt_volts(v: float) -> str:
    """Render a voltage the way the questions do: ``5``, ``3.3``, ``-0.5``."""
    s = f"{v:.3f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def balanced_sample(pool: list["Question"], count: int,
                    rng: random.Random) -> list["Question"]:
    """Take ``count`` questions, as close to an even YES/NO split as the pool allows.

    Tops up from whichever side is longer rather than returning a short list --
    a board with few datasheets or few simulated nets must still reach 20.
    Duplicate question texts are dropped first.
    """
    seen: set[str] = set()
    unique: list[Question] = []
    for q in pool:
        if q.question not in seen:
            seen.add(q.question)
            unique.append(q)

    yes = [q for q in unique if q.answer == "YES"]
    no = [q for q in unique if q.answer == "NO"]
    rng.shuffle(yes)
    rng.shuffle(no)

    half = count // 2
    picked = yes[:half] + no[: count - half]
    if len(picked) < count:
        taken = {q.question for q in picked}
        spare = [q for q in yes + no if q.question not in taken]
        rng.shuffle(spare)
        picked += spare[: count - len(picked)]
    rng.shuffle(picked)
    return picked[:count]


# --------------------------------------------------------------------------- #
# Reading the existing questions (tolerant: the hand-made files vary)
# --------------------------------------------------------------------------- #

#: Historic ``spice_behaviour`` phrasings. ``mode`` is "all" when the claim is
#: about every timestep and "final" when it is about the settled value.
_SPICE_FORMS: tuple[tuple[re.Pattern, str], ...] = (
    (re.compile(r"^Does the net (?P<net>.+?) maintain a voltage of ~?(?P<v>-?[\d.]+)\s*V "
                r"(?:during|for) the entire simulation\?$"), "all"),
    (re.compile(r"^Does the (?P<net>.+?) signal maintain a voltage of ~?(?P<v>-?[\d.]+)\s*V "
                r"(?:during|for) the entire simulation\?$"), "all"),
    (re.compile(r"^Is the net (?P<net>.+?) at ~?(?P<v>-?[\d.]+)\s*V "
                r"(?:for|during) the entire simulation\?$"), "all"),
    (re.compile(r"^Is the (?P<net>.+?) signal at ~?(?P<v>-?[\d.]+)\s*V "
                r"(?:for|during) the entire simulation\?$"), "all"),
    (re.compile(r"^Is the (?P<net>.+?) power rail stable at approximately "
                r"~?(?P<v>-?[\d.]+)\s*V throughout the simulation\?$"), "all"),
    (re.compile(r"^Does the net (?P<net>.+?) (?:have|reach) a steady state voltage of "
                r"~?(?P<v>-?[\d.]+)\s*V (?:after|for|during) the entire simulation\?$"), "final"),
    (re.compile(r"^Does the net (?P<net>.+?) obtain a steady state of "
                r"~?(?P<v>-?[\d.]+)\s*V after the entire simulation\?$"), "final"),
)

_THEORY_FORM = re.compile(r"^Is the component (?P<ref>\S+) connected to (?P<net>.+?)\?$")
_DATASHEET_FORM = re.compile(
    r"^(?:Does the component (?P<ref>\S+) have (?P<feature>.+?)"
    r"|Is the component (?P<ref2>\S+) (?P<feature2>.+?))"
    r" according to its datasheet\?$"
)


@dataclass
class Question:
    """One benchmark question, plus how its answer was reached."""

    category: str
    question: str
    answer: str
    index: int = -1
    #: Parsed slots: ref/net/feature/volts/mode, when the phrasing was understood.
    slots: dict[str, Any] = field(default_factory=dict)
    #: "derived" (computed from project data), "carried" (kept from the old
    #: file), "proposed" (heuristic, needs a human), or "unparsed".
    provenance: str = "unparsed"
    note: str = ""

    def as_record(self) -> dict[str, str]:
        """The on-disk form: exactly the three keys the existing files use."""
        return {"category": self.category, "question": self.question, "answer": self.answer}


def parse_question(rec: dict, index: int) -> Question:
    """Read one stored question, recovering its slots where the phrasing allows."""
    cat, text = rec.get("category", ""), rec.get("question", "")
    q = Question(category=cat, question=text,
                 answer=(rec.get("answer") or "").strip().upper(), index=index)

    if cat == "theory_layout":
        m = _THEORY_FORM.match(text)
        if m:
            q.slots = {"ref": m.group("ref"), "net": m.group("net")}
    elif cat == "spice_behaviour":
        for rx, mode in _SPICE_FORMS:
            m = rx.match(text)
            if m:
                net = m.group("net").strip()
                # "Is the +3.3V power rail ..." names the rail without its sign
                # in some files; the raw calls it v(+3.3v).
                q.slots = {"net": net, "volts": float(m.group("v")), "mode": mode}
                break
    elif cat == "component_datasheet":
        m = _DATASHEET_FORM.match(text)
        if m:
            q.slots = {"ref": m.group("ref") or m.group("ref2"),
                       "feature": m.group("feature") or m.group("feature2")}
    return q


# --------------------------------------------------------------------------- #
# Project data
# --------------------------------------------------------------------------- #

@dataclass
class ProjectData:
    """Everything needed to answer a question about one board."""

    name: str
    paths: dict[str, Any]
    #: net name -> set of component refs on it (hierarchy flattened)
    net_members: dict[str, set[str]] = field(default_factory=dict)
    #: component ref -> its circuit-JSON entry
    components: dict[str, dict] = field(default_factory=dict)
    #: lowercased ngspice variable name (``v(vcc)``) -> list of values
    series: dict[str, list[float]] = field(default_factory=dict)
    #: component ref -> concatenated datasheet text, lowercased
    datasheet_text: dict[str, str] = field(default_factory=dict)

    @property
    def questions_path(self) -> str:
        return self.paths["questions_json_file"]


def load_circuit(path: str) -> tuple[dict[str, set[str]], dict[str, dict]]:
    """Flatten a hierarchical circuit JSON into net->refs and ref->component.

    Nets and components live both at the top level and inside ``subcircuits``;
    CF-Chef and Meshinger keep *everything* in subcircuits, so a top-level-only
    read finds nothing. Refs are matched exactly -- ``CircuitJSON``'s
    ``is_component_in_net_from_circuit`` uses ``ref in conn["component"]``,
    which makes ``U1`` match ``U10``.
    """
    with open(path) as fh:
        root = json.load(fh)

    nets: dict[str, set[str]] = {}
    comps: dict[str, dict] = {}

    def absorb(sheet: dict) -> None:
        for net, conns in (sheet.get("nets") or {}).items():
            bucket = nets.setdefault(net, set())
            for conn in conns:
                ref = conn.get("component")
                if ref:
                    bucket.add(ref)
        for ref, comp in (sheet.get("components") or {}).items():
            comps.setdefault(ref, comp)

    absorb(root)
    for sub in root.get("subcircuits") or []:
        absorb(sub)
    return nets, comps


def parse_raw(path: str) -> dict[str, list[float]]:
    """Parse an ngspice ASCII ``.raw`` into variable -> values.

    Read in preference to the derived ``*_SPICE_circuit.json``, which is
    misaligned on at least fan_controller: it reports ``v(vcc)`` and
    ``v(net-_q1-g_)`` as flat 0V where the raw (and the hand-written answers)
    say 5V. Interleaved ``i(...)`` current columns are the likely cause.
    """
    with open(path, errors="replace") as fh:
        txt = fh.read()

    m_nv = re.search(r"No\. Variables:\s*(\d+)", txt)
    m_np = re.search(r"No\. Points:\s*(\d+)", txt)
    if not (m_nv and m_np and "Variables:" in txt and "Values:" in txt):
        raise ValueError(f"{path}: not an ngspice ASCII rawfile")
    n_vars, n_pts = int(m_nv.group(1)), int(m_np.group(1))

    head = txt[txt.index("Variables:"):txt.index("Values:")]
    names: list[str] = []
    for line in head.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[0].isdigit():
            names.append(parts[1].strip().lower())
    if len(names) != n_vars:
        raise ValueError(f"{path}: header lists {len(names)} variables, declares {n_vars}")

    body = txt[txt.index("Values:") + len("Values:"):].split()
    series: dict[str, list[float]] = {n: [] for n in names}
    cursor = 0
    for _ in range(n_pts):
        cursor += 1  # each point block opens with its own index
        if cursor + n_vars > len(body):
            break  # truncated rawfile; keep the points we did read
        for col in range(n_vars):
            series[names[col]].append(float(body[cursor]))
            cursor += 1
    return series


def load_datasheet_text(parent_dir: str) -> dict[str, str]:
    """Component ref -> its datasheet text, from ``embeddings/<REF>_chunks.json``.

    Original case is kept so evidence quotes stay readable; matching lowercases
    as it goes.
    """
    out: dict[str, str] = {}
    for path in sorted(glob.glob(os.path.join(parent_dir, "embeddings", "*_chunks.json"))):
        ref = os.path.basename(path)[: -len("_chunks.json")]
        try:
            with open(path) as fh:
                chunks = json.load(fh)
        except (OSError, json.JSONDecodeError):
            continue
        items = chunks if isinstance(chunks, list) else list(chunks.values())
        texts = [c.get("text", "") for c in items if isinstance(c, dict)]
        out[ref] = "\n".join(texts)
    return out


def load_project(name: str, paths: dict, strict: bool = False) -> ProjectData:
    """Assemble a :class:`ProjectData`, tolerating missing optional inputs."""
    data = ProjectData(name=name, paths=paths)
    parent = paths.get("parent_directory") or os.path.dirname(paths["netlist_file"])

    circuit = paths.get("circuit_json_file")
    if circuit and os.path.exists(circuit):
        data.net_members, data.components = load_circuit(circuit)
    elif strict:
        raise FileNotFoundError(f"{name}: circuit_json_file missing ({circuit})")

    raws = sorted(glob.glob(os.path.join(parent, "*.raw")))
    if raws:
        try:
            data.series = parse_raw(raws[0])
        except ValueError as exc:
            if strict:
                raise
            print(f"  warning: {name}: {exc}", file=sys.stderr)
    elif strict:
        raise FileNotFoundError(f"{name}: no .raw under {parent}")

    data.datasheet_text = load_datasheet_text(parent)
    return data


# --------------------------------------------------------------------------- #
# Answering
# --------------------------------------------------------------------------- #

def resolve_net(name: str, nets: Iterable[str]) -> str | None:
    """Match a question's net name to a real one, forgiving small drift.

    The hand-made files contain ``p_3V3`` for ``_p_3V3`` and name the rail in
    "+3.3V power rail" without the sign that ``v(+3.3v)`` carries.
    """
    pool = list(nets)
    if name in pool:
        return name
    lowered = {n.lower(): n for n in pool}
    for cand in (name, name.lower(), f"_{name}", f"+{name}", name.lstrip("+_")):
        if cand in pool:
            return cand
        if cand.lower() in lowered:
            return lowered[cand.lower()]
    return None


def answer_theory(ref: str, net: str, data: ProjectData) -> tuple[str | None, str]:
    """YES/NO for "is {ref} connected to {net}", or ``None`` if unanswerable."""
    real = resolve_net(net, data.net_members)
    if real is None:
        return None, f"net {net!r} not in circuit JSON"
    if data.components and ref not in data.components:
        return None, f"component {ref!r} not in circuit JSON"
    return ("YES" if ref in data.net_members[real] else "NO"), ""


def spice_key(net: str, data: ProjectData) -> str | None:
    """The ngspice variable holding ``net``'s voltage, if it was simulated."""
    bare = {k[2:-1]: k for k in data.series if k.startswith("v(") and k.endswith(")")}
    real = resolve_net(net.lower(), bare)
    return bare.get(real) if real else None


def answer_spice(net: str, volts: float, mode: str,
                 data: ProjectData) -> tuple[str | None, str]:
    """YES/NO for a voltage claim, or ``None`` when the net was not simulated."""
    key = spice_key(net, data)
    if key is None:
        return None, f"net {net!r} has no v(...) column in the rawfile"
    vals = data.series[key]
    if not vals:
        return None, f"net {net!r} has an empty trace"
    if mode == "final":
        hit = abs(vals[-1] - volts) <= VOLT_TOL
    else:
        hit = all(abs(v - volts) <= VOLT_TOL for v in vals)
    return ("YES" if hit else "NO"), ""


# --------------------------------------------------------------------------- #
# Datasheet capabilities, read out of embeddings/*_chunks.json
# --------------------------------------------------------------------------- #

#: Feature phrase -> (strong signals, weak signals).
#:
#: A *strong* signal is wording a datasheet only uses about its own part ("two-wire
#: serial interface"); it counts on a single occurrence. A *weak* signal is a bare
#: term that also turns up in pin tables, related-product lists and footers
#: ("i2c", "flash"), so it needs ``WEAK_MIN_HITS`` occurrences before it counts.
#:
#: Measured by the ``score`` subcommand against the hand-curated answers:
#: **52/53 (98%)** over components whose datasheet text is usable, or 56/58 (97%)
#: including the thin ones. Strong signals alone score 77%, missing 14 true
#: positives, so the weak tier earns its place.
#:
#: The one disagreement is AcornRobotElectronics/U32, an LIS3MDL magnetometer the
#: curator marked YES for "motion sensor capabilities"; it has no accelerometer or
#: gyroscope, so arguably the curated answer is the debatable one.
#:
#: Errors here are deliberately biased towards NO. A false YES writes wrong
#: ground truth into the benchmark; a false NO only loses a question.
CAPABILITIES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    # "superflash" and "flashflex" are SST/Microchip flash-memory technology
    # names, so they are strong evidence despite not containing "flash memory".
    "flash capabilities": (
        ("bytes of in-system programmable flash", "flash program memory",
         "kb flash", "flash memory", "in-system programmable flash",
         "superflash", "flashflex"),
        ("flash",)),
    "SPI capabilities": (
        ("serial peripheral interface", "spi interface", "spi bus", "master/slave spi"),
        ("spi", "mosi", "miso")),
    "UART capabilities": (
        ("universal asynchronous receiver", "usart", "uart interface"),
        ("uart", "txd", "rxd")),
    "a UART port": (
        ("universal asynchronous receiver", "usart", "uart interface"),
        ("uart", "txd", "rxd")),
    "I2C capabilities": (
        ("two-wire serial interface", "i2c interface", "i2c bus",
         "inter-integrated circuit"),
        ("i2c", "scl", "sda", "twi")),
    # No weak tier for USB: a bare "usb" is usually about the application, not
    # an interface -- a current-limit switch advertising "USB-powered
    # peripherals", or an accessory called the "EZO Carrier Board USB".
    "USB capabilities": (
        ("usb 2.0", "usb interface", "usb device controller", "full-speed usb"),
        ()),
    "a USB connection": (
        ("usb 2.0", "usb interface", "usb device controller", "full-speed usb"),
        ()),
    "Ethernet capabilities": (
        ("ethernet mac", "10/100", "ethernet controller", "ieee 802.3"),
        ("ethernet",)),
    "WiFi capabilities": (("802.11", "wi-fi", "wlan"), ("wifi",)),
    # "ble" is NOT a weak signal: PDF hyphenation turns "possible" into
    # "possi- ble", which word boundaries happily accept, and that credited an
    # ATtiny with a Bluetooth module.
    "Bluetooth capabilities": (
        ("bluetooth low energy", "bluetooth 4", "bluetooth 5"), ("bluetooth",)),
    "a Bluetooth module": (
        ("bluetooth low energy", "bluetooth 4", "bluetooth 5"), ("bluetooth",)),
    "ADC channels": (
        ("analog-to-digital converter", "analog to digital converter",
         "-bit adc", "adc channels"),
        ("adc",)),
    "DAC channels": (
        ("digital-to-analog converter", "digital to analog converter", "-bit dac"),
        ("dac",)),
    "a PWM module": (
        ("pulse width modulation", "pwm channels", "pwm output"), ("pwm",)),
    "an internal CAN clock": (
        ("can 2.0", "can controller", "controller area network"), ("can bus",)),
    # No weak tier for memory either: sensors store trim values in "nonvolatile
    # memory" or "OTP memory" without being memory chips.
    "a memory chip": (("eeprom", "sram", "memory array", "flash memory"), ()),
    "voltage regulation capabilities": (
        ("low-dropout regulator", "ldo regulator", "voltage regulator",
         "step-down converter", "buck converter", "dc-dc converter"),
        ("regulator",)),
    "motion sensor capabilities": (
        ("accelerometer", "gyroscope", "inertial measurement"), ("imu",)),
    "magnetic sensor capabilities": (
        ("magnetometer", "hall effect", "magnetic field sensor"), ("magnetic sensor",)),
    "RFID capabilities": (("rfid", "iso 14443", "iso/iec 14443"), ("nfc",)),
}

#: Spelling variants the curated files use for features already in CAPABILITIES.
#: Registered as aliases so they are recognised rather than treated as bespoke
#: numeric specs. ``WiFi``/``Wifi`` both occur; neither is "wrong", so both map.
CAPABILITY_ALIASES: dict[str, str] = {
    "Wifi capabilities": "WiFi capabilities",
    "wifi capabilities": "WiFi capabilities",
    "a memory chip according": "a memory chip",
}

#: Features worth *generating*. Aliases are recognised but never emitted, so a
#: file does not end up asking about both "WiFi capabilities" and "Wifi
#: capabilities".
GENERATED_FEATURES: tuple[str, ...] = tuple(CAPABILITIES)

for _alias, _canon in CAPABILITY_ALIASES.items():
    CAPABILITIES.setdefault(_alias, CAPABILITIES[_canon])

#: How many times a weak term must appear before it counts as evidence.
WEAK_MIN_HITS = 3

#: Minimum extracted characters before a component's text is worth answering
#: from. Real datasheets here run 11k-440k characters (median ~48k); five
#: components fall far below that because the PDF was a product blurb or the
#: extraction failed -- Meshinger/S1 yields 137 characters. A "NO" derived from
#: an empty extraction is simply wrong, so those components are not used.
MIN_DATASHEET_CHARS = 5000

#: Phrases that contain a signal term but do not mean the feature. Blanked out
#: before matching. These are all package-geometry notes: "mold flash" and
#: "interlead flash" are moulding artefacts measured in millimetres, nothing to
#: do with memory, and they are what credited an ADC with flash. Word-boundary
#: matching handles the rest -- "disclaimer" no longer registers as "scl".
FALSE_FRIENDS: tuple[str, ...] = (
    "mold flash", "interlead flash", "flash point",
)


def _mask_false_friends(low: str) -> str:
    """Replace known false-friend phrases with spaces, keeping offsets stable."""
    for phrase in FALSE_FRIENDS:
        if phrase in low:
            low = low.replace(phrase, " " * len(phrase))
    return low


def detect_capability(text: str, feature: str) -> tuple[str, str]:
    """``(YES|NO, evidence)`` for ``feature`` in a datasheet's text.

    ``evidence`` quotes the surrounding words so a reviewer can judge the call
    without opening the PDF, and says so when the verdict rests on the weak tier.

    Weak terms match on word boundaries, after masking out false friends: a bare
    ``"scl" in text`` fires on "disclaimer", and ``"flash"`` on "mold flash",
    which is how an ADC and a boost converter were being credited with I2C and
    flash memory.
    """
    strong, weak = CAPABILITIES[feature]
    low = _mask_false_friends(text.lower())

    def quote_at(at: int, length: int, label: str) -> tuple[str, str]:
        snippet = " ".join(text[max(0, at - 45):at + length + 45].split())
        return "YES", f"{label}: ...{snippet}..."

    for sig in strong:
        at = low.find(sig)
        if at >= 0:
            return quote_at(at, len(sig), "strong")

    for sig in weak:
        # \b does not anchor against '+'/'-' style terms, so only wrap plain words.
        pattern = rf"\b{re.escape(sig)}\b" if sig.isalnum() else re.escape(sig)
        found = list(re.finditer(pattern, low))
        if len(found) >= WEAK_MIN_HITS:
            return quote_at(found[0].start(), len(sig),
                            f"weak ({sig!r} x{len(found)})")

    return "NO", "no signal for this feature"


def thin_datasheets(data: ProjectData) -> list[tuple[str, int]]:
    """Components whose extracted text is too short to answer specs from."""
    return sorted(((ref, len(txt)) for ref, txt in data.datasheet_text.items()
                   if len(txt) < MIN_DATASHEET_CHARS), key=lambda t: t[1])


def propose_datasheet(data: ProjectData, rng: random.Random,
                      count: int) -> list[Question]:
    """Suggest ``count`` datasheet questions, each with its evidence.

    Only *capability* features are proposed. The numeric specs the curated files
    also ask about ("a dropout voltage of 0.25V", "a quiescent Current of 22µA",
    "a flash size of 128Kbit") are left to a human: extracting those from the
    chunk text scored 60-75% on temperatures and 64% on maximum voltages, and a
    third of the phrasings could not be modelled at all. Guessing them would put
    wrong ground truth into the benchmark.
    """
    pool: list[Question] = []
    for ref in sorted(data.datasheet_text):
        text = data.datasheet_text[ref]
        if len(text) < MIN_DATASHEET_CHARS:
            continue  # reported by thin_datasheets(); answering would be guessing
        for feature in GENERATED_FEATURES:
            answer, evidence = detect_capability(text, feature)
            pool.append(Question(
                category="component_datasheet",
                question=T_DATASHEET.format(ref=ref, feature=feature),
                answer=answer,
                slots={"ref": ref, "feature": feature},
                provenance="proposed",
                note=evidence,
            ))
        # Specs the datasheet states outright. Without these a board of
        # passives and discretes has no YES datasheet question at all:
        # stack-chan's three parts are two MOSFETs and an RS485 transceiver,
        # and not one of them matches a digital capability.
        for feat, evidence in spec_facts(text):
            pool.append(Question(
                category="component_datasheet",
                question=T_DATASHEET.format(ref=ref, feature=feat),
                answer="YES",
                slots={"ref": ref, "feature": feat},
                provenance="derived-spec",
                note=evidence,
            ))
            flipped = flip_numeric_feature(feat, rng, text)
            if flipped and flipped != feat:
                pool.append(Question(
                    category="component_datasheet",
                    question=T_DATASHEET.format(ref=ref, feature=flipped),
                    answer="NO",
                    slots={"ref": ref, "feature": flipped},
                    provenance="derived-spec",
                    note=f"value changed to one the datasheet does not state. "
                         f"{evidence}",
                ))
    return balanced_sample(pool, count, rng)


# --------------------------------------------------------------------------- #
# Canonical phrasing
# --------------------------------------------------------------------------- #

def canonical_text(q: Question) -> str:
    """The canonical phrasing for a parsed question, else its original text."""
    s = q.slots
    if not s:
        return q.question
    if q.category == "theory_layout":
        return T_THEORY.format(ref=s["ref"], net=s["net"])
    if q.category == "component_datasheet":
        return T_DATASHEET.format(ref=s["ref"], feature=s["feature"])
    if q.category == "spice_behaviour":
        tmpl = T_SPICE_STEADY if s.get("mode") == "final" else T_SPICE_MAINTAIN
        return tmpl.format(net=s["net"], volts=fmt_volts(s["volts"]))
    return q.question


# --------------------------------------------------------------------------- #
# Regenerating in place (order preserved)
# --------------------------------------------------------------------------- #

@dataclass
class Drift:
    """One difference between a stored question and the project data."""

    index: int
    category: str
    kind: str  # "answer" | "phrasing" | "unanswerable" | "unparsed"
    detail: str


def regenerate(data: ProjectData, existing: list[Question]) -> tuple[list[Question], list[Drift]]:
    """Recompute a project's questions **at their existing indices**.

    Returns the rebuilt list (same length, same order, same categories) and the
    drift found. Datasheet questions are carried through untouched apart from
    phrasing: nothing here can re-derive a human's datasheet reading.
    """
    out: list[Question] = []
    drift: list[Drift] = []

    for q in existing:
        rebuilt = Question(category=q.category, question=q.question, answer=q.answer,
                           index=q.index, slots=dict(q.slots))

        if not q.slots:
            rebuilt.provenance = "unparsed"
            drift.append(Drift(q.index, q.category, "unparsed",
                               f"phrasing not recognised: {q.question!r}"))
            out.append(rebuilt)
            continue

        text = canonical_text(q)
        if text != q.question:
            drift.append(Drift(q.index, q.category, "phrasing",
                               f"{q.question!r} -> {text!r}"))
        rebuilt.question = text

        if q.category == "theory_layout":
            ans, why = answer_theory(q.slots["ref"], q.slots["net"], data)
        elif q.category == "spice_behaviour":
            ans, why = answer_spice(q.slots["net"], q.slots["volts"],
                                    q.slots.get("mode", "all"), data)
        else:
            ans, why = None, "datasheet answers are human-curated"
            rebuilt.provenance = "carried"

        if ans is None:
            if q.category != "component_datasheet":
                rebuilt.provenance = "carried"
                drift.append(Drift(q.index, q.category, "unanswerable", why))
        else:
            rebuilt.provenance = "derived"
            if ans != q.answer:
                drift.append(Drift(q.index, q.category, "answer",
                                   f"stored {q.answer} but data says {ans} -- {text}"))
            rebuilt.answer = ans

        out.append(rebuilt)

    return out, drift


# --------------------------------------------------------------------------- #
# Building a fresh file
# --------------------------------------------------------------------------- #

def build_theory(data: ProjectData, rng: random.Random, count: int) -> list[Question]:
    """``count`` connectivity questions, balanced YES/NO."""
    nets = sorted(n for n, members in data.net_members.items() if members)
    refs = sorted(data.components) or sorted({r for m in data.net_members.values() for r in m})
    if not nets or not refs:
        return []

    yes: list[tuple[str, str]] = []
    no: list[tuple[str, str]] = []
    for net in nets:
        members = data.net_members[net]
        for ref in sorted(members):
            yes.append((ref, net))
        for ref in refs:
            if ref not in members:
                no.append((ref, net))
    pool: list[Question] = []
    for ref, net in yes + no:
        ans, _ = answer_theory(ref, net, data)
        if ans is None:
            continue
        pool.append(Question(
            category="theory_layout",
            question=T_THEORY.format(ref=ref, net=net),
            answer=ans,
            slots={"ref": ref, "net": net},
            provenance="derived",
        ))
    return balanced_sample(pool, count, rng)


def build_spice(data: ProjectData, rng: random.Random, count: int) -> list[Question]:
    """``count`` voltage questions, balanced YES/NO, over simulated nets.

    Enumerates every (net, voltage) pair worth asking about before sampling, so
    a board with only a handful of simulated nets -- fan_controller has nine --
    still yields a full, duplicate-free set.
    """
    volt_keys = [k for k in data.series
                 if k.startswith("v(") and k.endswith(")") and data.series[k]]
    if not volt_keys:
        return []

    yes: list[Question] = []
    no: list[Question] = []
    for key in volt_keys:
        net = key[2:-1]
        vals = data.series[key]
        truth = vals[-1]
        # "maintain ... during" only holds if the trace never moves; otherwise
        # ask about the settled value with "steady state ... after".
        constant = all(abs(v - truth) <= VOLT_TOL for v in vals)
        # A trace that never moves satisfies both templates, which matters on a
        # board with few nets: fan_controller has nine, so every extra wording
        # counts towards a balanced set.
        modes = ("all", "final") if constant else ("final",)

        for mode in modes:
            tmpl = T_SPICE_MAINTAIN if mode == "all" else T_SPICE_STEADY
            for volts in [round(truth, 3)] + list(CANDIDATE_RAILS):
                text = tmpl.format(net=net, volts=fmt_volts(volts))
                ans, _ = answer_spice(net, volts, mode, data)
                if ans is None:
                    continue
                q = Question(category="spice_behaviour", question=text, answer=ans,
                             slots={"net": net, "volts": float(volts), "mode": mode},
                             provenance="derived")
                (yes if ans == "YES" else no).append(q)

    return balanced_sample(yes + no, count, rng)


def build_new(data: ProjectData, seed: int) -> tuple[list[Question], list[str]]:
    """A fresh 60-question set. Order is seeded, so it is reproducible."""
    rng = random.Random(seed)
    warnings: list[str] = []

    theory = build_theory(data, rng, PER_CATEGORY)
    spice = build_spice(data, rng, PER_CATEGORY)
    sheets = propose_datasheet(data, rng, PER_CATEGORY)

    for label, got in (("theory_layout", theory), ("spice_behaviour", spice),
                       ("component_datasheet", sheets)):
        if len(got) < PER_CATEGORY:
            warnings.append(f"only {len(got)}/{PER_CATEGORY} {label} questions available")

    merged = theory + spice + sheets
    rng.shuffle(merged)
    for i, q in enumerate(merged):
        q.index = i
    return merged, warnings


# --------------------------------------------------------------------------- #
# Balancing: give every question a counterpart with the opposite answer
# --------------------------------------------------------------------------- #

#: Plausible alternatives for a numeric spec, per unit, so a flipped question
#: stays answerable only by reading the datasheet. Picking an absurd value
#: (237°C) would let a model answer NO from implausibility alone.
NUMERIC_LADDERS: dict[str, tuple[float, ...]] = {
    "C": (-55, -40, -30, -25, 70, 85, 105, 125, 150),
    "V": (1.8, 2.5, 3.0, 3.3, 3.6, 5.0, 5.5, 6.0, 12.0, 15.0, 24.0, 36.0, 50.0),
}

#: A number inside a ``{feature}`` phrase, with the unit that follows it.
FEATURE_NUM_RX = re.compile(r"(-?\d+(?:\.\d+)?)\s*(°\s*C|°|V\b|C\b)")


def flip_numeric_feature(feature: str, rng: random.Random,
                         text: str = "") -> str | None:
    """Rewrite a numeric ``{feature}`` to a different, still-plausible value.

    ``a maximum operating temperature of 125°C`` becomes ``... of 85°C``: wrong
    for this part, but a real temperature grade, so the question still has to be
    answered from the datasheet rather than dismissed as absurd.

    When ``text`` is given, values the datasheet actually states are rejected.
    That matters for datasheets covering a family: the BC856/857/858 sheet lists
    collector-base voltages of -80V, -50V *and* -30V, so "flipping" -80V to -50V
    would produce a question whose answer is YES, not NO.
    """
    m = FEATURE_NUM_RX.search(feature)
    if not m:
        return None
    value, unit_raw = float(m.group(1)), m.group(2)
    unit = "C" if "C" in unit_raw or "°" in unit_raw else "V"
    ladder = [x for x in NUMERIC_LADDERS[unit] if abs(x - value) > 0.01]
    # Keep the sign: a "minimum operating temperature" should stay negative.
    same_sign = [x for x in ladder if (x < 0) == (value < 0)]
    pool = same_sign or ladder
    rng.shuffle(pool)

    stated = _stated_numbers(text) if text else set()
    for pick in pool:
        if any(abs(pick - s) <= 0.01 for s in stated):
            continue  # the datasheet states this value somewhere
        shown = fmt_volts(pick) if unit == "V" else (
            f"{int(pick)}" if float(pick).is_integer() else f"{pick}")
        return feature[:m.start(1)] + shown + feature[m.end(1):]
    return None


def _stated_numbers(text: str) -> set[float]:
    """Every number the datasheet's spec tables state, for flip-safety checks."""
    norm = text.translate(UNICODE_FIXES)
    out: set[float] = set()
    for lo, hi in spec_regions(norm):
        for m in ANY_NUMBER_RX.finditer(norm[lo:hi]):
            try:
                out.add(float(m.group(0)))
            except ValueError:
                pass
    return out


def _counterpart_theory(q: Question, data: ProjectData,
                        rng: random.Random) -> tuple[list[Question], str]:
    """Same component, a net that flips the answer. All candidates, shuffled."""
    ref = q.slots["ref"]
    want = "YES" if q.answer == "NO" else "NO"
    on = sorted(n for n, members in data.net_members.items() if ref in members)
    off = sorted(n for n, members in data.net_members.items()
                 if members and ref not in members)
    pool = on if want == "YES" else off
    if not pool:
        return [], f"{ref} is on no net that would answer {want}"
    rng.shuffle(pool)
    out = []
    for net in pool:
        ans, _ = answer_theory(ref, net, data)
        if ans != want:
            continue
        out.append(Question(
            category="theory_layout",
            question=T_THEORY.format(ref=ref, net=net),
            answer=ans, slots={"ref": ref, "net": net}, provenance="derived",
            note=f"counterpart of Q{q.index + 1} ({q.answer} -> {ans}), same component",
        ))
    return out, "" if out else f"{ref}: no net yields {want}"


def _counterpart_spice(q: Question, data: ProjectData,
                       rng: random.Random) -> tuple[list[Question], str]:
    """Same net, a voltage (and template) that flips the answer."""
    net = q.slots["net"]
    key = spice_key(net, data)
    if key is None:
        return [], f"net {net!r} is not in the rawfile"
    vals = data.series[key]
    settled = vals[-1]
    constant = all(abs(v - settled) <= VOLT_TOL for v in vals)
    want = "YES" if q.answer == "NO" else "NO"

    if want == "YES":
        # Only the value the trace actually holds can answer YES. A trace that
        # moves cannot "maintain" anything, so it takes the steady-state form --
        # but a trace that never moves satisfies *both* templates, which gives a
        # second distinct wording when the first one is already in the file.
        volts = round(settled, 3)
        candidates = [("all", volts), ("final", volts)] if constant else [("final", volts)]
    else:
        # Any plausible rail other than the true one, in either template.
        alts = [r for r in CANDIDATE_RAILS if abs(r - settled) > VOLT_TOL]
        rng.shuffle(alts)
        modes = ["all", "final"] if constant else ["final", "all"]
        candidates = [(m, v) for v in alts for m in modes]

    out = []
    for mode, volts in candidates:
        tmpl = T_SPICE_MAINTAIN if mode == "all" else T_SPICE_STEADY
        ans, _ = answer_spice(net, volts, mode, data)
        if ans != want:
            continue
        out.append(Question(
            category="spice_behaviour",
            question=tmpl.format(net=net, volts=fmt_volts(volts)),
            answer=ans, slots={"net": net, "volts": float(volts), "mode": mode},
            provenance="derived",
            note=f"counterpart of Q{q.index + 1} ({q.answer} -> {ans}), same net",
        ))
    return out, "" if out else f"net {net!r}: no voltage yields {want}"


#: Characters datasheets use that look like ASCII but are not. "-55℃ to 125℃"
#: and "−55°C to +125°C" are the same range written three different ways, and a
#: pattern built on ASCII "-" and "°C" matches neither.
UNICODE_FIXES = str.maketrans({
    "℃": "°C",   # ℃ single-character degree Celsius
    "℉": "°F",
    "−": "-",    # − minus sign
    "–": "-",    # – en dash
    "—": "-",    # — em dash
    " ": " ",    # non-breaking space
    "…": " ",
})

#: Temperature specs, as (keyword, feature template). The keyword only has to
#: appear *near* the range, because datasheets put the label before it
#: ("Operating Temperature ... -55C to 125C") or after it
#: ("-55 to +150 °C Junction and Storage Temperature Range").
#: Datasheets also share one range between two labels -- "TJ, TSTG Junction and
#: Storage Temperature Range -55 to +150 °C" states both at once -- so the
#: compound spellings are listed as well.
TEMP_SPECS: tuple[tuple[str, str], ...] = (
    ("operating temperature", "a {kind} operating temperature of {value}°C"),
    ("junction temperature", "a {kind} junction temperature of {value}°C"),
    ("ambient temperature", "a {kind} ambient temperature of {value}°C"),
    ("storage temperature", "a {kind} storage temperature of {value}°C"),
    ("junction and storage temperature",
     "a {kind} junction temperature of {value}°C"),
    ("storage and junction temperature",
     "a {kind} junction temperature of {value}°C"),
    ("operating and storage temperature",
     "a {kind} operating temperature of {value}°C"),
)

#: A temperature range, after normalisation. The unit may sit on either number
#: or only at the end, and the upper bound is often written "+125".
TEMP_RANGE_RX = re.compile(
    r"(-?\d{1,3})\s*(?:°\s*C)?\s*(?:to|~)\s*\+?\s*(-?\d{1,3})\s*°?\s*C", re.I)

#: A range only belongs to a label if it sits right next to it, separated by
#: nothing but dotted leaders, punctuation and filler words such as "range" or
#: "rating". A plain distance window is far too loose: it will happily attach an
#: input-voltage range to the words "storage temperature" 80 characters away.
SPEC_GAP_AFTER = re.compile(r"^[\s.:=()\[\]]*(?:range|rating|ranges)?[\s.:=()\[\]]*", re.I)
SPEC_GAP_BEFORE = re.compile(r"[\s.:=()\[\]]*(?:range|rating|ranges)?[\s.:=()\[\]]*$", re.I)

#: How far to look for the range on either side of its label.
SPEC_WINDOW = 70


#: Scalar parameters stated as "<label> ... <number><unit>", mostly in Absolute
#: Maximum Ratings and Electrical Characteristics tables. The vocabulary is
#: taken from what the curated files already ask about ("a collector base
#: voltage of 50V", "a quiescent Current of 22µA"), so generated questions read
#: like the hand-written ones.
#:
#: Without these, a board of discretes has almost nothing to ask: stack-chan's
#: BC856 states five of them (collector-base, collector-emitter and emitter-base
#: voltages, collector current, power dissipation) and not one digital feature.
SCALAR_SPECS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("collector-base voltage", "a collector base voltage of {v}", ("V",)),
    ("collector-emitter voltage", "a collector emitter voltage of {v}", ("V",)),
    ("emitter-base voltage", "an emitter base voltage of {v}", ("V",)),
    ("collector current", "a collector current of {v}", ("A", "mA")),
    ("collector power dissipation", "a collector power dissipation of {v}",
     ("W", "mW")),
    ("power dissipation", "a power dissipation of {v}", ("W", "mW")),
    ("drain-source voltage", "a drain source voltage of {v}", ("V",)),
    ("gate-source voltage", "a gate source voltage of {v}", ("V",)),
    ("continuous drain current", "a continuous drain current of {v}", ("A", "mA")),
    ("supply voltage", "a maximum supply voltage of {v}", ("V",)),
    ("output voltage", "an output voltage of {v}", ("V",)),
    ("dropout voltage", "a dropout voltage of {v}", ("V", "mV")),
    ("quiescent current", "a quiescent current of {v}", ("A", "mA", "uA", "µA")),
    ("shutdown current", "a shutdown current of {v}", ("A", "mA", "uA", "µA", "nA")),
    ("output current", "an output current of {v}", ("A", "mA")),
    ("reverse voltage", "a maximum reverse voltage of {v}", ("V",)),
    ("forward voltage", "a forward voltage of {v}", ("V", "mV")),
    ("forward current", "a forward current of {v}", ("A", "mA")),
    ("on-resistance", "an on-resistance of {v}", ("Ohm", "mOhm")),
    ("data rate", "a data rate of {v}", ("bps", "kbps", "Mbps")),
    ("clock frequency", "a clock frequency of {v}", ("Hz", "kHz", "MHz")),
    ("input capacitance", "an input capacitance of {v}", ("pF", "nF", "uF", "µF")),
    ("output capacitance", "a maximum output capacitance of {v}",
     ("pF", "nF", "uF", "µF")),
)

#: Units as they appear after a number, longest first so "mA" wins over "A".
_UNIT_ALTS = "|".join(sorted(
    {u for _, _, units in SCALAR_SPECS for u in units} | {"Ohm", "mOhm"},
    key=len, reverse=True))
#: Where a number may start. Three things must not precede it:
#:   - a digit, so a match cannot begin halfway through one;
#:   - a letter, so part numbers ("BC856", "MAX3486") are not read as values;
#:   - a digit-then-dot, which is a decimal point -- PDF extraction runs
#:     adjacent table cells together, and "0.0500.065" must not yield "0500.065".
#: A dot *not* preceded by a digit is a dotted leader, which is how datasheets
#: write "Supply Voltage (VCC) .........7V", so that one has to be allowed.
_NUM_START = r"(?<![\dA-Za-z])(?<!\d\.)"
SCALAR_VALUE_RX = re.compile(
    rf"{_NUM_START}(-?\d+(?:\.\d+)?)\s*({_UNIT_ALTS})\b", re.I)

#: Any number at all, used to check that nothing was skipped over.
ANY_NUMBER_RX = re.compile(rf"{_NUM_START}-?\d+(?:\.\d+)?")

#: Headings that open a region where specifications are actually tabulated.
#: Searching the whole document instead picks up graph axis labels (often with
#: the characters reversed by the PDF extractor) and marketing prose about
#: other parts in the same family.
SPEC_SECTIONS: tuple[str, ...] = (
    "absolute maximum rating", "electrical characteristic",
    "recommended operating", "operating rating", "thermal characteristic",
    "dc characteristic", "ac characteristic", "specifications",
)

#: How much text after a section heading counts as being inside that section.
SPEC_SECTION_SPAN = 4000


def spec_regions(norm: str) -> list[tuple[int, int]]:
    """Spans of the datasheet where parameters are tabulated."""
    low = norm.lower()
    spans: list[tuple[int, int]] = []
    for heading in SPEC_SECTIONS:
        start = 0
        while True:
            at = low.find(heading, start)
            if at < 0:
                break
            spans.append((at, min(len(norm), at + SPEC_SECTION_SPAN)))
            start = at + len(heading)
    if not spans:
        return [(0, len(norm))]  # no recognisable sections; fall back to all
    spans.sort()
    merged = [spans[0]]
    for lo, hi in spans[1:]:
        if lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged

#: How far past a label to look for its value. Datasheets interpose dotted
#: leaders, a symbol column and sometimes a part number
#: ("V Collector-Base Voltage CBO : BC856 -80 V"). The leaders are the long
#: case: the MAX3483's "Supply Voltage (VCC) .....7V" runs 68 characters.
#: Widening is safe because the value still has to be the first number found.
SCALAR_WINDOW = 95


def scalar_specs(text: str) -> list[tuple[str, str]]:
    """``(feature phrase, evidence)`` for single-valued parameters.

    Only the first value after each label is taken. Parts with graded variants
    list several ("BC856 -80V : BC857/860 -50V"), and picking the first keeps
    the question answerable rather than ambiguous -- but it is also why these
    want a human's eye, which is what the review sidecar is for.
    """
    norm = text.translate(UNICODE_FIXES).replace("Ω", "Ohm").replace("Ω", "Ohm")
    low = norm.lower()
    out: list[tuple[str, str]] = []
    seen: set[str] = set()

    claimed: set[tuple[str, str]] = set()  # (value, unit) already described
    regions = spec_regions(norm)

    def in_spec_table(pos: int) -> bool:
        return any(lo <= pos < hi for lo, hi in regions)

    for label, template, units in SCALAR_SPECS:
        want_units = {u.lower() for u in units}
        start = 0
        while True:
            at = low.find(label, start)
            if at < 0:
                break
            start = at + len(label)
            if not in_spec_table(at):
                continue  # a mention in prose or a figure caption, not a spec
            after = norm[start:start + SCALAR_WINDOW]
            m = SCALAR_VALUE_RX.search(after)
            if not m:
                continue  # this mention has no value; try the next one
            # The value must be the *first* number after the label. Otherwise a
            # match can jump past the real figure to an unrelated one -- "Power
            # Dissipation 0.8 ... Linear Derating Factor 0.01 W/C" would
            # otherwise be read as a 0.01W part.
            first = ANY_NUMBER_RX.search(after)
            if not first or first.start() != m.start(1):
                continue
            unit = m.group(2)
            if unit.lower() not in want_units:
                continue  # right label, wrong kind of quantity
            # A value followed by "to"/"~" opens a range, and a range's first
            # number is its minimum, not the scalar this label promises.
            tail = after[m.end():m.end() + 8].strip().lower()
            if tail.startswith(("to", "~", "-")) and not tail.startswith("---"):
                continue
            value = m.group(1)
            if (value, unit.lower()) in claimed:
                break  # a more specific label already described this number
            feat = template.format(v=f"{value}{unit}")
            if feat in seen:
                break
            seen.add(feat)
            claimed.add((value, unit.lower()))
            quote = " ".join(
                norm[max(0, at - 20):start + SCALAR_WINDOW].split())
            out.append((feat, f"datasheet states: ...{quote}..."))
            break
    return out


def spec_facts(text: str) -> list[tuple[str, str]]:
    """``(feature phrase, evidence)`` for specs the datasheet states literally.

    Reading a value *out of* the text and asking about that value is much more
    dependable than judging whether a value someone else proposed is right: the
    question is YES by construction and the matched line travels with it as
    evidence. This is the only YES route for parts with no digital capabilities
    to point at -- resistors, capacitors, diodes, transistors, connectors.
    """
    norm = text.translate(UNICODE_FIXES)
    low = norm.lower()
    out: list[tuple[str, str]] = []
    seen: set[str] = set()

    for keyword, template in TEMP_SPECS:
        start = 0
        while True:
            at = low.find(keyword, start)
            if at < 0:
                break
            start = end = at + len(keyword)

            # The range must butt up against the label, on one side or the other.
            after = norm[end:end + SPEC_WINDOW]
            gap = SPEC_GAP_AFTER.match(after)
            m = TEMP_RANGE_RX.match(after, gap.end() if gap else 0)
            if not m:
                before = norm[max(0, at - SPEC_WINDOW):at]
                gap_b = SPEC_GAP_BEFORE.search(before)
                head = before[:gap_b.start()] if gap_b else before
                m = None
                for cand in TEMP_RANGE_RX.finditer(head):
                    m = cand  # keep the last, i.e. the one nearest the label
                if not m or m.end() != len(head):
                    continue
                window = before + keyword
            else:
                window = keyword + after

            try:
                lo, hi = float(m.group(1)), float(m.group(2))
            except ValueError:
                continue
            if not (-100 <= lo < hi <= 250):
                continue
            quote = " ".join(window.split())
            for kind, value in (("minimum", lo), ("maximum", hi)):
                shown = f"{int(value)}" if float(value).is_integer() else f"{value}"
                feat = template.format(kind=kind, value=shown)
                if feat in seen:
                    continue
                seen.add(feat)
                out.append((feat, f"datasheet states: ...{quote}..."))
            break  # first stated range for this keyword is enough

    out.extend(scalar_specs(text))
    return out


def _counterpart_datasheet(q: Question, data: ProjectData,
                           rng: random.Random) -> tuple[list[Question], str]:
    ref = q.slots["ref"]
    feature = q.slots["feature"]
    text = data.datasheet_text.get(ref, "")
    want = "YES" if q.answer == "NO" else "NO"
    out: list[Question] = []

    def add(feat: str, answer: str, provenance: str, why: str) -> None:
        out.append(Question(
            category="component_datasheet",
            question=T_DATASHEET.format(ref=ref, feature=feat),
            answer=answer, slots={"ref": ref, "feature": feat},
            provenance=provenance,
            note=f"counterpart of Q{q.index + 1} ({q.answer} -> {answer}), "
                 f"same component. {why}",
        ))

    # A numeric spec answered YES flips cleanly by changing the value: if the
    # part's maximum really is 125C, asking about 85C is a sound NO.
    if feature not in CAPABILITIES and q.answer == "YES":
        for _ in range(6):
            flipped = flip_numeric_feature(feature, rng, text)
            if flipped and flipped != feature:
                add(flipped, "NO", "derived-numeric",
                    "same spec, changed to a value the datasheet does not state")

    if not text or len(text) < MIN_DATASHEET_CHARS:
        if out:
            return out, ""
        return [], f"{ref} datasheet text is too thin to flip against"

    # Values the datasheet states outright -- the dependable YES for a part with
    # no digital capabilities to point at.
    if want == "YES":
        for feat, evidence in spec_facts(text):
            if feat != feature:
                add(feat, "YES", "derived-spec", evidence)

    # Capabilities, scored at 98% on usable datasheets.
    options = []
    for cand in GENERATED_FEATURES:
        if cand == feature:
            continue
        ans, evidence = detect_capability(text, cand)
        if ans == want:
            options.append((cand, ans, evidence))
    rng.shuffle(options)
    kind = "capability" if feature in CAPABILITIES else "numeric->capability"
    for cand, ans, evidence in options:
        add(cand, ans, "detected", f"[{kind}] {evidence}")

    if not out:
        return [], f"{ref} has nothing that answers {want}"
    return out, ""


def counterpart(q: Question, data: ProjectData,
                rng: random.Random) -> tuple[list[Question], str]:
    """Candidate questions on the same subject that answer the opposite of ``q``.

    Returns every usable candidate, best-first, so the caller can skip ones that
    collide with questions already in the file instead of retrying blindly.
    """
    if not q.slots:
        return [], "original question's phrasing was not recognised"
    if q.category == "theory_layout":
        return _counterpart_theory(q, data, rng)
    if q.category == "spice_behaviour":
        return _counterpart_spice(q, data, rng)
    if q.category == "component_datasheet":
        return _counterpart_datasheet(q, data, rng)
    return [], f"unknown category {q.category!r}"


def balance(data: ProjectData, existing: list[Question],
            seed: int) -> tuple[list[Question], list[str]]:
    """Build one opposite-answer counterpart per existing question.

    Returns the new questions, already shuffled, and any failures. The existing
    list is not touched: callers append.
    """
    rng = random.Random(seed)
    taken = {q.question for q in existing}
    made: list[Question] = []
    failures: list[str] = []

    # Last resort, built once: questions in each category about *other* subjects.
    # Used only when a question's own component or net is exhausted, so that the
    # file still reaches 120 with 40 per category.
    spare: dict[str, list[Question]] = {
        "theory_layout": build_theory(data, rng, 400),
        "spice_behaviour": build_spice(data, rng, 400),
        "component_datasheet": propose_datasheet(data, rng, 400),
    }

    def take(pool: list[Question], want: str) -> Question | None:
        """The first unused question in ``pool`` answering ``want``."""
        for cand in pool:
            if cand.answer == want and cand.question not in taken:
                taken.add(cand.question)
                return cand
        return None

    for q in existing:
        want = "YES" if q.answer == "NO" else "NO"
        candidates, why = counterpart(q, data, rng)

        # 1. Preferred: same component or net, opposite answer.
        chosen = take(candidates, want)

        # 2. Same category, a different subject.
        if chosen is None:
            chosen = take(spare.get(q.category, []), want)
            if chosen is not None:
                chosen.note = (f"counterpart of Q{q.index + 1} ({q.answer} -> "
                               f"{want}). Different subject: "
                               f"{why or 'the original subject was exhausted'}")

        # 3. Last resort: another category. The real case is stack-chan, whose
        #    three parts -- two MOSFETs and an RS485 transceiver -- state one
        #    temperature range each and no digital capability between them, so
        #    only a handful of YES datasheet questions exist at all. This keeps
        #    the file at 120 but breaks the 40/40/40 split, so it is reported.
        if chosen is None:
            for other in CATEGORIES:
                if other == q.category:
                    continue
                chosen = take(spare.get(other, []), want)
                if chosen is not None:
                    chosen.note = (f"counterpart of Q{q.index + 1} ({q.answer} -> "
                                   f"{want}). BORROWED from {other}: "
                                   f"{q.category} has no {want} question left "
                                   f"for this board")
                    failures.append(
                        f"Q{q.index + 1} [{q.category}]: no {want} question left "
                        f"in this category; used a {other} question instead")
                    break

        if chosen is None:
            failures.append(
                f"Q{q.index + 1} [{q.category}]: {why or 'subject exhausted'}; "
                f"no {want} question available in any category")
            continue
        made.append(chosen)

    # The user's constraint: new questions may be shuffled among themselves,
    # but only before being appended. Existing indices never move.
    rng.shuffle(made)
    return made, failures


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #

def validate(questions: list[Question], packs: int = 1,
             strict_categories: bool = True) -> list[str]:
    """Structural checks: ``packs`` x 60 questions, evenly split by category.

    ``packs=2`` is a balanced file: 120 questions, 40 per category, because each
    counterpart keeps its original's category.

    ``strict_categories=False`` downgrades an uneven split to a note. Balancing
    uses that: a board whose parts cannot supply 40 answerable datasheet
    questions is better served by 120 sound questions with a skewed split than
    by 113 and a hard failure. The skew is always reported either way.
    """
    problems: list[str] = []
    expect_total = TOTAL * packs
    expect_each = PER_CATEGORY * packs
    if len(questions) != expect_total:
        problems.append(f"{len(questions)} questions, expected {expect_total}")
    counts = Counter(q.category for q in questions)
    for cat in CATEGORIES:
        got = counts.get(cat, 0)
        if got != expect_each:
            msg = f"{got} {cat}, expected {expect_each}"
            if strict_categories:
                problems.append(msg)
            else:
                problems.append("NOTE: " + msg + " (category borrowing; see above)")
    for extra in set(counts) - set(CATEGORIES):
        problems.append(f"unexpected category {extra!r}")
    for q in questions:
        if q.answer not in ("YES", "NO"):
            problems.append(f"Q{q.index + 1}: answer {q.answer!r} is not YES/NO")
    return problems


#: The hand-made files are inconsistent (six use 2-space indent, two use 4;
#: trailing newlines vary). JSON layout has no bearing on the benchmark, so
#: writing normalises to the majority style.
INDENT = 2


#: Provenances whose answers a machine decided, so a human should confirm them.
#: ``derived`` is excluded: those come from the circuit JSON or the rawfile and
#: are checkable by re-running, not by reading a datasheet.
REVIEWABLE = ("proposed", "detected", "derived-spec", "derived-numeric")


def write_review(path: str, project: str, questions: list[Question]) -> str | None:
    """Write a checklist of the questions a human still has to confirm.

    The on-disk questions file carries only ``category``/``question``/``answer``,
    so once written a machine-decided datasheet answer is indistinguishable from
    a curated one. This sidecar is the only record of which is which, so it has
    to cover every route that read a datasheet -- keyword capability detection,
    literal spec extraction, and numeric flips alike.
    """
    proposed = [q for q in questions if q.provenance in REVIEWABLE]
    if not proposed:
        return None
    out = f"{os.path.splitext(path)[0]}_REVIEW.md"
    with open(out, "w") as fh:
        fh.write(f"# Datasheet questions needing review -- {project}\n\n")
        fh.write(f"{len(proposed)} of {len(questions)} questions had their answer "
                 f"decided by reading `embeddings/*_chunks.json`, not by a human. "
                 f"Confirm each one against the real datasheet and correct the "
                 f"questions file **in place** -- never reorder it, because every "
                 f"results CSV addresses questions by position.\n\n")
        fh.write("How each answer was reached, and what can go wrong:\n\n")
        fh.write("| Source | Method | Measured | Main risk |\n|---|---|---|---|\n")
        fh.write("| `detected` / `proposed` | capability keywords, strong and weak "
                 "signals | 98% vs the curated answers | an incidental mention: a "
                 "part whose sheet says \"regulator\" in passing |\n")
        fh.write("| `derived-spec` | a value read out of a spec table | 81% vs the "
                 "curated answers | a family datasheet stating several values, one "
                 "per variant |\n")
        fh.write("| `derived-numeric` | a stated value replaced by a plausible "
                 "wrong one | n/a | the substitute is checked against every number "
                 "the sheet states, but only within its spec tables |\n\n")
        fh.write("| Q# | Component | Feature | Answer | Source | Evidence | Correct? |\n")
        fh.write("|---|---|---|---|---|---|---|\n")
        for q in proposed:
            ev = (q.note or "").replace("|", "\\|")
            if len(ev) > 200:
                ev = ev[:197] + "..."
            fh.write(f"| Q{q.index + 1} | {q.slots.get('ref', '?')} "
                     f"| {q.slots.get('feature', '?')} | {q.answer} "
                     f"| `{q.provenance}` | {ev} | |\n")
    return out


def write_questions(path: str, questions: list[Question]) -> None:
    """Write the file: a flat list of ``{category, question, answer}`` records."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as fh:
        json.dump([q.as_record() for q in questions], fh,
                  indent=INDENT, ensure_ascii=False)
        fh.write("\n")


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def load_config(path: str) -> dict[str, dict]:
    with open(path) as fh:
        return json.load(fh)


def select(cfg: dict[str, dict], only: str | None) -> list[tuple[str, dict]]:
    if not only:
        return sorted(cfg.items())
    wanted = [p.strip() for p in only.split(",") if p.strip()]
    missing = [w for w in wanted if w not in cfg]
    if missing:
        raise SystemExit(f"error: unknown project(s): {', '.join(missing)}\n"
                         f"known: {', '.join(sorted(cfg))}")
    return [(w, cfg[w]) for w in wanted]


def read_existing(path: str) -> list[Question]:
    with open(path) as fh:
        raw = json.load(fh)
    return [parse_question(rec, i) for i, rec in enumerate(raw)]


def cmd_check(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    worst = 0
    for name, paths in select(cfg, args.project):
        qpath = paths["questions_json_file"]
        print(f"\n=== {name} ===")
        if not os.path.exists(qpath):
            print(f"  no questions file at {qpath}  (use: new --project {name})")
            worst = max(worst, 1)
            continue
        data = load_project(name, paths)
        existing = read_existing(qpath)
        # A balanced set is two packs of 60; check it against that shape.
        packs = max(1, round(len(existing) / TOTAL)) if existing else 1
        problems = validate(existing, packs=packs, strict_categories=False)
        for p in problems:
            print(f"  STRUCTURE  {p.removeprefix('NOTE: ')}")
        _, drift = regenerate(data, existing)
        by_kind = Counter(d.kind for d in drift)
        counts = Counter(q.category for q in existing)
        print(f"  {len(existing)} questions "
              f"({', '.join(f'{c}={counts.get(c, 0)}' for c in CATEGORIES)})")
        print(f"  drift: {dict(by_kind) or 'none'}")
        for d in drift:
            if d.kind in ("answer", "unparsed") or args.verbose:
                print(f"    Q{d.index + 1:<3} [{d.category}] {d.kind}: {d.detail}")
        if problems or by_kind.get("answer") or by_kind.get("unparsed"):
            worst = max(worst, 1)
    print()
    return worst


def cmd_regenerate(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    status = 0
    for name, paths in select(cfg, args.project):
        qpath = paths["questions_json_file"]
        print(f"\n=== {name} ===")
        if not os.path.exists(qpath):
            print(f"  skipped: no questions file (use: new --project {name})")
            continue
        data = load_project(name, paths)
        existing = read_existing(qpath)
        rebuilt, drift = regenerate(data, existing)

        # Order is the contract: assert it, do not merely intend it.
        assert len(rebuilt) == len(existing), "regeneration changed the question count"
        for before, after in zip(existing, rebuilt):
            assert before.category == after.category, "regeneration reordered categories"

        for d in drift:
            print(f"    Q{d.index + 1:<3} [{d.category}] {d.kind}: {d.detail}")
        problems = validate(rebuilt)
        for p in problems:
            print(f"  STRUCTURE  {p}")
            status = 1
        changed = sum(1 for b, a in zip(existing, rebuilt)
                      if (b.question, b.answer) != (a.question, a.answer))
        if args.write:
            if problems:
                print("  NOT written: fix the structural problems above first")
            else:
                write_questions(qpath, rebuilt)
                print(f"  wrote {qpath}  ({changed} of {len(rebuilt)} records changed, order intact)")
        else:
            print(f"  dry run: {changed} of {len(rebuilt)} records would change "
                  f"(pass --write to apply)")
    print()
    return status


def cmd_new(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    status = 0
    for name, paths in select(cfg, args.project):
        qpath = paths["questions_json_file"]
        print(f"\n=== {name} ===")
        if os.path.exists(qpath) and not args.force:
            print(f"  refusing to overwrite {qpath} -- regenerating would change the "
                  f"question order and misalign every results CSV.\n"
                  f"  Use `regenerate` to refresh it in place, or --force if you "
                  f"really mean to replace it.")
            status = 1
            continue
        data = load_project(name, paths, strict=True)
        questions, warnings = build_new(data, args.seed)
        for w in warnings:
            print(f"  warning: {w}")
        problems = validate(questions)
        for p in problems:
            print(f"  STRUCTURE  {p}")
        needs = sum(1 for q in questions if q.provenance == "proposed")
        print(f"  built {len(questions)} questions; {needs} datasheet questions "
              f"need human review")
        if args.write:
            if problems:
                print("  NOT written: fix the structural problems above first")
                status = 1
            else:
                write_questions(qpath, questions)
                print(f"  wrote {qpath}")
                review = write_review(qpath, name, questions)
                if review:
                    print(f"  wrote {review}  <- confirm these before using the file")
        else:
            print("  dry run (pass --write to apply)")
    print()
    return status


#: Question sets and their review sidecars live here, under the board
#: directory, so they do not sit amongst the netlists and SPICE decks.
QUESTIONS_SUBDIR = "questions"


def balanced_path(qpath: str) -> str:
    """Where the 120-question set for ``qpath`` lives.

    ``..._60_questions.json`` -> ``..._120_questions.json``, inside the board's
    ``questions/`` directory. The 60-question file is an input and is never
    written, so the two sets sit side by side and existing results stay matched
    to the file they were scored against.
    """
    directory, base = os.path.split(qpath)
    stem, ext = os.path.splitext(base)
    if "_60_questions" in stem:
        stem = stem.replace("_60_questions", "_120_questions")
    else:
        stem = f"{stem}_120_questions"
    # Keep the subdirectory even when the source is still beside the netlists.
    if os.path.basename(directory) != QUESTIONS_SUBDIR:
        directory = os.path.join(directory, QUESTIONS_SUBDIR)
    return os.path.join(directory, stem + ext)


def cmd_balance(args: argparse.Namespace) -> int:
    """Write a 120-question set beside the 60-question one.

    Reads ``*_60_questions.json`` and writes ``*_120_questions.json``: Q1..Q60
    copied across unchanged, then one opposite-answer counterpart per question,
    shuffled among themselves, at Q61..Q120. The input file is never modified,
    so results scored against it stay valid, and re-running is safe.
    """
    cfg = load_config(args.config)
    status = 0
    for name, paths in select(cfg, args.project):
        qpath = paths["questions_json_file"]
        outpath = balanced_path(qpath)
        print(f"\n=== {name} ===")
        if not os.path.exists(qpath):
            print(f"  skipped: no questions file (use: new --project {name})")
            continue

        existing = read_existing(qpath)
        if len(existing) != TOTAL:
            print(f"  skipped: {os.path.basename(qpath)} holds "
                  f"{len(existing)} questions, not {TOTAL}")
            status = 1
            continue

        data = load_project(name, paths)
        made, failures = balance(data, existing, args.seed)

        for f in failures:
            print(f"  COULD NOT PAIR  {f}")

        combined = existing + made
        for i, q in enumerate(combined):
            q.index = i

        problems = validate(combined, packs=2, strict_categories=False)
        blocking = [p for p in problems if not p.startswith("NOTE:")]
        for p in problems:
            print(f"  {'NOTE      ' if p.startswith('NOTE:') else 'STRUCTURE '} "
                  f"{p.removeprefix('NOTE: ')}")

        answers = Counter(q.answer for q in combined)
        print(f"  {len(existing)} existing + {len(made)} new = {len(combined)}")
        print(f"  balance: {answers['YES']} YES / {answers['NO']} NO "
              f"(was {Counter(q.answer for q in existing)['YES']} YES / "
              f"{Counter(q.answer for q in existing)['NO']} NO)")

        # The contract: Q1..Q60 of the output must equal the input exactly.
        before = json.load(open(qpath))
        for i, (old, new) in enumerate(zip(before, combined)):
            if (old["category"], old["question"], old["answer"]) != (
                    new.category, new.question, new.answer):
                print(f"  ABORT: Q{i + 1} differs from the source file; "
                      f"refusing to write")
                return 1

        if blocking:
            print("  NOT written: fix the structural problems above first")
            status = 1
        elif args.write:
            write_questions(outpath, combined)
            print(f"  wrote {outpath}")
            print(f"  source {os.path.basename(qpath)} left untouched")
            review = write_review(outpath, name, combined)
            if review:
                print(f"  wrote {review}")
        else:
            print(f"  dry run: would write {outpath} "
                  f"(pass --write to apply); "
                  f"{os.path.basename(qpath)} is never modified")
    print()
    return status


def cmd_score(args: argparse.Namespace) -> int:
    """Score the capability detector against the hand-curated datasheet answers.

    The curated files are the only ground truth available for this category, so
    this is how you tell whether :func:`detect_capability` is trustworthy before
    letting ``new`` propose anything.
    """
    cfg = load_config(args.config)
    agree = disagree = skipped = 0
    agree_usable = disagree_usable = 0
    rows: list[str] = []
    thin: list[str] = []

    for name, paths in select(cfg, args.project):
        qpath = paths["questions_json_file"]
        if not os.path.exists(qpath):
            continue
        data = load_project(name, paths)
        for ref, n in thin_datasheets(data):
            thin.append(f"  {name:22} {ref:5} {n:>7} chars")
        for q in read_existing(qpath):
            if q.category != "component_datasheet":
                continue
            if not q.slots:
                skipped += 1
                continue
            ref, feature = q.slots["ref"], q.slots["feature"]
            if feature not in CAPABILITIES:
                skipped += 1  # a numeric spec: deliberately not modelled
                continue
            text = data.datasheet_text.get(ref)
            if not text:
                skipped += 1
                continue
            usable = len(text) >= MIN_DATASHEET_CHARS
            pred, evidence = detect_capability(text, feature)
            if pred == q.answer:
                agree += 1
                agree_usable += usable
            else:
                disagree += 1
                disagree_usable += usable
                rows.append(f"  {name:22} {ref:5} {feature:34} "
                            f"human={q.answer:4} detected={pred:4} "
                            f"{'' if usable else '[thin datasheet] '}{evidence[:60]}")

    scored = agree + disagree
    scored_usable = agree_usable + disagree_usable
    print("=== capability detector vs the hand-curated answers ===\n")
    print(f"  scored          {scored}")
    print(f"  agreed          {agree}")
    print(f"  disagreed       {disagree}")
    if scored:
        print(f"  accuracy        {agree / scored:.0%}")
    if scored_usable:
        print(f"  accuracy on usable datasheets  "
              f"{agree_usable}/{scored_usable} = {agree_usable / scored_usable:.0%}"
              f"   <- the figure that matters; `new` skips the thin ones")
    print(f"  not scored      {skipped}  (numeric specs and unmatched phrasings)")
    if rows:
        print("\n=== disagreements ===")
        for r in rows:
            print(r)
    if thin:
        print(f"\n=== datasheet text too thin to answer from "
              f"(< {MIN_DATASHEET_CHARS} chars; not used by `new`) ===")
        for t in thin:
            print(t)
    print()
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=os.path.join("configs", "projects.json"),
                    help="project registry (default: configs/projects.json)")
    ap.add_argument("--project", help="comma-separated project names (default: all)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="report drift; never writes")
    p.add_argument("--verbose", action="store_true", help="also list phrasing drift")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("regenerate", help="recompute answers/phrasing in place, order kept")
    p.add_argument("--write", action="store_true", help="apply (default: dry run)")
    p.set_defaults(func=cmd_regenerate)

    p = sub.add_parser("balance",
                       help="append an opposite-answer counterpart per question (60 -> 120)")
    p.add_argument("--write", action="store_true", help="apply (default: dry run)")
    p.add_argument("--seed", type=int, default=20261203, help="ordering seed")
    p.set_defaults(func=cmd_balance)

    p = sub.add_parser("score", help="score the datasheet capability detector")
    p.set_defaults(func=cmd_score)

    p = sub.add_parser("new", help="build a fresh 60-question file")
    p.add_argument("--write", action="store_true", help="apply (default: dry run)")
    p.add_argument("--force", action="store_true", help="overwrite an existing file")
    p.add_argument("--seed", type=int, default=20261203, help="ordering seed")
    p.set_defaults(func=cmd_new)

    args = ap.parse_args(argv)
    if not os.path.exists(args.config):
        raise SystemExit(f"error: {args.config} not found -- run from the repo root "
                         f"or pass --config")
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
