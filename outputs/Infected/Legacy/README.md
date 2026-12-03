# Legacy trojans (recovered)

These are the four hand-made bus trojans from the retired
`OSHP_files/Infected/<bus>/<repo>` full-repo copies (969 MB), captured here
before those copies were deleted on 2026-12-02. Nothing references them in the
current `netlist_modifications` pipeline — they predate it.

## What is here

```
<Bus>/<Board>/
  spec.json         advisory only -- see the caveat below
  *.patch           AUTHORITATIVE: unified diff, clean -> infected
  clean_baseline/   the exact clean file each patch applies to
```

This directory is **self-contained**: `clean_baseline/` holds the precise clean
file every patch was cut against, so recovery does not depend on reproducing the
KiCad migration (see below). 1.6 MB in total, replacing 969 MB of repo copies.

Each trojan splices a new net (`TROJ_IN` / `TROJ_OUT`) onto a bus line, in both
the netlist and the schematic.

| Bus | Board | Upstream pin | Patched files |
|---|---|---|---|
| SDA | PortalHardware | `ffba3ba` portal-hardware | `PCB.net`, `nfc_ic.kicad_sch` |
| I2C_SDA | OPNhydro-r2 | `d56ab0f` OPNhydro | `OPNhydro_r2.net`, `OPNhydro_r2.kicad_sch` |
| SPI | Meshinger | `af0d263` Meshinger | `Meshinger.net`, `SkylabModule.kicad_sch` |
| UART | Meshinger | — | **not recovered**: the source directory held only empty subdirs |

## Reproducing an infected board

Use the bundled baseline — no KiCad run needed:

```bash
cd outputs/Infected/Legacy/<Bus>/<Board>
cp clean_baseline/<file> /tmp/work/<file>
patch -p0 /tmp/work/<file> < <file>.patch
```

Both sides of every diff are KiCad format `20250114`, i.e. the pinned upstream
sheet after the in-place KiCad 9 migration. Starting instead from a freshly
checked-out submodule (format `20230121`) requires re-running that migration
first, and the patches will only apply if it reproduces byte-for-byte.

Verified 2026-12-02: all 6 patches reproduce their infected file byte-for-byte
from the originals, and all 6 apply cleanly to the bundled baselines.

## Caveat on `spec.json`

**Do not feed these to `insert apply` as-is.** Each trojan inserts a net, which
shifts every later KiCad net *code* by one. `extract_spec` joins clean-to-infected
by code, so it reports that one-net insertion as a cascade of 27–46 bogus
`rename` ops (`TSC_G2_IO2 -> TROJ_OUT`, `TSC_G2_IO4 -> TSC_G2_IO2`, …) plus one
unrelated `add_net`. The specs are kept only as a record of what the engine saw.
Use the patches.
