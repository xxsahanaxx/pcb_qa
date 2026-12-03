# Datasheet questions needing review -- PortalHardware

20 of 120 questions had their answer decided by reading `embeddings/*_chunks.json`, not by a human. Confirm each one against the real datasheet and correct the questions file **in place** -- never reorder it, because every results CSV addresses questions by position.

How each answer was reached, and what can go wrong:

| Source | Method | Measured | Main risk |
|---|---|---|---|
| `detected` / `proposed` | capability keywords, strong and weak signals | 98% vs the curated answers | an incidental mention: a part whose sheet says "regulator" in passing |
| `derived-spec` | a value read out of a spec table | 81% vs the curated answers | a family datasheet stating several values, one per variant |
| `derived-numeric` | a stated value replaced by a plausible wrong one | n/a | the substitute is checked against every number the sheet states, but only within its spec tables |

| Q# | Component | Feature | Answer | Source | Evidence | Correct? |
|---|---|---|---|---|---|---|
| Q63 | C2 | a maximum operating temperature of 85°C | NO | `derived-numeric` | counterpart of Q37 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q65 | U2 | a Bluetooth module | NO | `detected` | counterpart of Q28 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q74 | U4 | SPI capabilities | YES | `detected` | counterpart of Q13 (NO -> YES), same component. [capability] weak ('spi' x6): ...ial Interface Timing Characteristics (4-wire SPI).......................................11 3.... | |
| Q80 | U2 | WiFi capabilities | NO | `detected` | counterpart of Q59 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q82 | U2 | magnetic sensor capabilities | NO | `detected` | counterpart of Q4 (YES -> NO), same component. [capability] no signal for this feature | |
| Q85 | U2 | Bluetooth capabilities | NO | `detected` | counterpart of Q49 (YES -> NO), same component. [capability] no signal for this feature | |
| Q86 | U2 | motion sensor capabilities | NO | `detected` | counterpart of Q11 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q87 | U3 | a maximum I85C frequency of 400kHz | NO | `derived-numeric` | counterpart of Q34 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q89 | U2 | a minimum storage temperature of -65°C | YES | `derived-spec` | counterpart of Q9 (NO -> YES). Different subject: J1 datasheet text is too thin to flip against | |
| Q92 | U3 | a maximum input voltage of 5.5V | NO | `derived-numeric` | counterpart of Q51 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q96 | U2 | a maximum junction temperature of 105°C | YES | `derived-spec` | counterpart of Q42 (NO -> YES). Different subject: J1 datasheet text is too thin to flip against | |
| Q97 | U3 | a maximum operating temperature of 85°C | NO | `derived-numeric` | counterpart of Q19 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q99 | U2 | Ethernet capabilities | NO | `detected` | counterpart of Q45 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q102 | U2 | a minimum operating temperature of -25°C | NO | `derived-numeric` | counterpart of Q22 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q103 | R5 | ADC channels | NO | `detected` | counterpart of Q1 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q114 | U3 | Bluetooth capabilities | NO | `detected` | counterpart of Q3 (YES -> NO), same component. [capability] no signal for this feature | |
| Q115 | U3 | I2C capabilities | YES | `detected` | counterpart of Q55 (NO -> YES), same component. [capability] strong: .........................................42 2.4 I2C interface ............................................... | |
| Q117 | U4 | I2C capabilities | YES | `detected` | counterpart of Q8 (NO -> YES), same component. [capability] strong: .......................................12 3.3.5 I2C Interface Timing Characteristics......................... | |
| Q119 | U4 | a maximum Vcc of 1.8V | NO | `derived-numeric` | counterpart of Q16 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q120 | U2 | RFID capabilities | NO | `detected` | counterpart of Q10 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
