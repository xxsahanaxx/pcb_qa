# Datasheet questions needing review -- CF-Chef

20 of 120 questions had their answer decided by reading `embeddings/*_chunks.json`, not by a human. Confirm each one against the real datasheet and correct the questions file **in place** -- never reorder it, because every results CSV addresses questions by position.

How each answer was reached, and what can go wrong:

| Source | Method | Measured | Main risk |
|---|---|---|---|
| `detected` / `proposed` | capability keywords, strong and weak signals | 98% vs the curated answers | an incidental mention: a part whose sheet says "regulator" in passing |
| `derived-spec` | a value read out of a spec table | 81% vs the curated answers | a family datasheet stating several values, one per variant |
| `derived-numeric` | a stated value replaced by a plausible wrong one | n/a | the substitute is checked against every number the sheet states, but only within its spec tables |

| Q# | Component | Feature | Answer | Source | Evidence | Correct? |
|---|---|---|---|---|---|---|
| Q62 | U8 | a maximum storage temperature of 150°C | YES | `derived-spec` | counterpart of Q55 (NO -> YES), same component. datasheet states: ...storage temperature -65 to +150 °C TJ Junction Temperature +160 °C TL Lead Temperature +2... | |
| Q64 | U1 | ADC channels | NO | `detected` | counterpart of Q14 (YES -> NO), same component. [capability] no signal for this feature | |
| Q70 | U2 | SPI capabilities | YES | `proposed` | counterpart of Q7 (NO -> YES). Different subject: D1 has nothing that answers YES | |
| Q72 | U3 | a maximum operating temperature of -25°C | NO | `derived-numeric` | counterpart of Q1 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q77 | U3 | a minimum operating temperature of -40°C | YES | `derived-spec` | counterpart of Q16 (NO -> YES), same component. datasheet states: ...operating temperature Range......................... -40°C to +125°C All Other Pins........... | |
| Q78 | U8 | a maximum input voltage of 36V | NO | `derived-numeric` | counterpart of Q58 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q80 | U8 | a UART port | NO | `detected` | counterpart of Q27 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q81 | U2 | a maximum supply voltage of 24V | NO | `derived-numeric` | counterpart of Q49 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q83 | U1 | DAC channels | NO | `detected` | counterpart of Q4 (YES -> NO), same component. [capability] no signal for this feature | |
| Q87 | U1 | a UART port | YES | `detected` | counterpart of Q31 (NO -> YES), same component. [numeric->capability] weak ('uart' x5): ...PIOs • 1T1Rmodewithdatarateupto150Mbps • SPI,UART,I2C,I2S,remotecontrolperipheral, LEDPWMcontr... | |
| Q92 | U2 | a memory chip | NO | `detected` | counterpart of Q11 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q94 | U3 | a maximum operating temperature of 125°C | YES | `derived-spec` | counterpart of Q23 (NO -> YES), same component. datasheet states: ...operating temperature Range......................... -40°C to +125°C All Other Pins........... | |
| Q100 | U1 | a USB connection | NO | `detected` | counterpart of Q22 (YES -> NO), same component. [capability] no signal for this feature | |
| Q102 | U2 | a minimum supply voltage of 36V | NO | `derived-numeric` | counterpart of Q5 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q103 | D1 | a maximum Vdd of 3.3V | NO | `derived-numeric` | counterpart of Q36 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q107 | U8 | a minimum storage temperature of -65°C | YES | `derived-spec` | counterpart of Q18 (NO -> YES), same component. datasheet states: ...storage temperature -65 to +150 °C TJ Junction Temperature +160 °C TL Lead Temperature +2... | |
| Q108 | D1 | a maximum operating temperature of 125°C | NO | `derived-numeric` | counterpart of Q52 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q116 | U8 | USB capabilities | NO | `detected` | counterpart of Q42 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q118 | U3 | a minimum storage temperature of -65°C | YES | `derived-spec` | counterpart of Q39 (NO -> YES), same component. datasheet states: ...storage temperature Range ........................... -65°C to +150°C SO (derate 5.9mW/°C... | |
| Q120 | D1 | a minimum operating temperature of -55°C | NO | `derived-numeric` | counterpart of Q45 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
