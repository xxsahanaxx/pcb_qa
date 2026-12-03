# Datasheet questions needing review -- OPNhydro-r2

20 of 120 questions had their answer decided by reading `embeddings/*_chunks.json`, not by a human. Confirm each one against the real datasheet and correct the questions file **in place** -- never reorder it, because every results CSV addresses questions by position.

How each answer was reached, and what can go wrong:

| Source | Method | Measured | Main risk |
|---|---|---|---|
| `detected` / `proposed` | capability keywords, strong and weak signals | 98% vs the curated answers | an incidental mention: a part whose sheet says "regulator" in passing |
| `derived-spec` | a value read out of a spec table | 81% vs the curated answers | a family datasheet stating several values, one per variant |
| `derived-numeric` | a stated value replaced by a plausible wrong one | n/a | the substitute is checked against every number the sheet states, but only within its spec tables |

| Q# | Component | Feature | Answer | Source | Evidence | Correct? |
|---|---|---|---|---|---|---|
| Q64 | M2 | flash capabilities | NO | `detected` | counterpart of Q21 (YES -> NO), same component. [capability] no signal for this feature | |
| Q65 | M2 | a maximum operating temperature of 105°C | NO | `derived-numeric` | counterpart of Q40 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q68 | U5 | voltage regulation capabilities | YES | `proposed` | counterpart of Q55 (NO -> YES). Different subject: M1 datasheet text is too thin to flip against | |
| Q71 | U5 | a maximum input voltage of 1.8V | NO | `derived-numeric` | counterpart of Q19 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q72 | M3 | a maximum operating voltage of 3.6V | NO | `derived-numeric` | counterpart of Q3 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q73 | M2 | an output voltage of 3.9V | YES | `derived-spec` | counterpart of Q33 (NO -> YES), same component. datasheet states: ...2, R3, and R4). The output voltage is set using a voltage divider (R6 and R7). This produces a voltage of 3.9V regardless of you... | |
| Q74 | M4 | a memory chip | YES | `detected` | counterpart of Q28 (NO -> YES), same component. [numeric->capability] strong: ...Added protocol lock feature “Plock” V1.03 – EEPROM (April 26, 2016) • Fixed bug where EEPROM wo... | |
| Q75 | M4 | WiFi capabilities | NO | `proposed` | counterpart of Q9 (YES -> NO). Different subject: M1 datasheet text is too thin to flip against | |
| Q81 | M3 | Bluetooth capabilities | NO | `detected` | counterpart of Q24 (YES -> NO), same component. [capability] no signal for this feature | |
| Q86 | M4 | a minimum operating temperature of -55°C | NO | `derived-numeric` | counterpart of Q37 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q88 | M4 | flash capabilities | NO | `proposed` | counterpart of Q27 (YES -> NO). Different subject: M1 datasheet text is too thin to flip against | |
| Q93 | M2 | a memory chip | YES | `detected` | counterpart of Q50 (NO -> YES), same component. [numeric->capability] strong: ...Added protocol lock feature “Plock” V1.96 – EEPROM (April 26, 2016) • Fixed bug where EEPROM wo... | |
| Q95 | M2 | SPI capabilities | NO | `proposed` | counterpart of Q59 (YES -> NO). Different subject: M1 datasheet text is too thin to flip against | |
| Q99 | M4 | DAC channels | NO | `detected` | counterpart of Q47 (YES -> NO), same component. [capability] no signal for this feature | |
| Q101 | M3 | an output voltage of 3.9V | YES | `derived-spec` | counterpart of Q31 (NO -> YES), same component. datasheet states: ...2, R3, and R4). The output voltage is set using a voltage divider (R6 and R7). This produces a voltage of 3.9V regardless of you... | |
| Q103 | M4 | ADC channels | NO | `detected` | counterpart of Q13 (YES -> NO), same component. [capability] no signal for this feature | |
| Q104 | M3 | Ethernet capabilities | NO | `detected` | counterpart of Q16 (YES -> NO), same component. [capability] no signal for this feature | |
| Q111 | M2 | WiFi capabilities | NO | `proposed` | counterpart of Q46 (YES -> NO). Different subject: M1 datasheet text is too thin to flip against | |
| Q115 | M3 | a memory chip | YES | `detected` | counterpart of Q57 (NO -> YES), same component. [numeric->capability] strong: ...l places • Don’t save temperature changes to EEPROM V1.2 – (Aug 1, 2014) • Baud rate change is n... | |
| Q116 | M3 | WiFi capabilities | NO | `detected` | counterpart of Q42 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
