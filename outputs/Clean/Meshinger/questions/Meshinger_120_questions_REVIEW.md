# Datasheet questions needing review -- Meshinger

20 of 120 questions had their answer decided by reading `embeddings/*_chunks.json`, not by a human. Confirm each one against the real datasheet and correct the questions file **in place** -- never reorder it, because every results CSV addresses questions by position.

How each answer was reached, and what can go wrong:

| Source | Method | Measured | Main risk |
|---|---|---|---|
| `detected` / `proposed` | capability keywords, strong and weak signals | 98% vs the curated answers | an incidental mention: a part whose sheet says "regulator" in passing |
| `derived-spec` | a value read out of a spec table | 81% vs the curated answers | a family datasheet stating several values, one per variant |
| `derived-numeric` | a stated value replaced by a plausible wrong one | n/a | the substitute is checked against every number the sheet states, but only within its spec tables |

| Q# | Component | Feature | Answer | Source | Evidence | Correct? |
|---|---|---|---|---|---|---|
| Q64 | U6 | WiFi capabilities | NO | `proposed` | counterpart of Q35 (YES -> NO). Different subject: S1 datasheet text is too thin to flip against | |
| Q65 | U5 | voltage regulation capabilities | NO | `detected` | counterpart of Q1 (YES -> NO), same component. [capability] no signal for this feature | |
| Q67 | S1 | a maximum operating temperature of 150°C | NO | `derived-numeric` | counterpart of Q23 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q70 | U5 | a UART port | YES | `proposed` | counterpart of Q14 (NO -> YES). Different subject: J2 has nothing that answers YES | |
| Q71 | U5 | a Bluetooth module | NO | `detected` | counterpart of Q38 (YES -> NO), same component. [capability] no signal for this feature | |
| Q72 | U6 | Ethernet capabilities | YES | `proposed` | counterpart of Q40 (NO -> YES). Different subject: J2 has nothing that answers YES | |
| Q77 | U6 | a maximum operating temperature of 105°C | NO | `derived-numeric` | counterpart of Q34 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q80 | U5 | RFID capabilities | NO | `detected` | counterpart of Q27 (YES -> NO), same component. [capability] no signal for this feature | |
| Q82 | U6 | a USB connection | NO | `detected` | counterpart of Q41 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q86 | U5 | a USB connection | YES | `proposed` | counterpart of Q36 (NO -> YES). Different subject: J2 has nothing that answers YES | |
| Q90 | U5 | a maximum operating temperature of 150°C | NO | `derived-numeric` | counterpart of Q13 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q95 | S1 | a minimum operating temperature of -55°C | NO | `derived-numeric` | counterpart of Q16 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q97 | U5 | SPI capabilities | YES | `proposed` | counterpart of Q30 (NO -> YES). Different subject: S1 datasheet text is too thin to flip against | |
| Q109 | S1 | a maximum voltage of 3.3V | NO | `derived-numeric` | counterpart of Q48 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q110 | S1 | dielectric strength of 3V AC | NO | `derived-numeric` | counterpart of Q59 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q112 | U5 | an internal CAN clock | NO | `detected` | counterpart of Q5 (YES -> NO), same component. [capability] no signal for this feature | |
| Q113 | U6 | a minimum operating temperature of -30°C | NO | `derived-numeric` | counterpart of Q24 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q115 | U6 | a maximum reverse voltage of 3.3V | NO | `derived-numeric` | counterpart of Q53 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q117 | U5 | magnetic sensor capabilities | NO | `detected` | counterpart of Q45 (YES -> NO), same component. [capability] no signal for this feature | |
| Q118 | U5 | ADC channels | NO | `detected` | counterpart of Q10 (YES -> NO), same component. [capability] no signal for this feature | |
