# Datasheet questions needing review -- HadesFCS

20 of 120 questions had their answer decided by reading `embeddings/*_chunks.json`, not by a human. Confirm each one against the real datasheet and correct the questions file **in place** -- never reorder it, because every results CSV addresses questions by position.

How each answer was reached, and what can go wrong:

| Source | Method | Measured | Main risk |
|---|---|---|---|
| `detected` / `proposed` | capability keywords, strong and weak signals | 98% vs the curated answers | an incidental mention: a part whose sheet says "regulator" in passing |
| `derived-spec` | a value read out of a spec table | 81% vs the curated answers | a family datasheet stating several values, one per variant |
| `derived-numeric` | a stated value replaced by a plausible wrong one | n/a | the substitute is checked against every number the sheet states, but only within its spec tables |

| Q# | Component | Feature | Answer | Source | Evidence | Correct? |
|---|---|---|---|---|---|---|
| Q62 | REG2 | a maximum junction temperature of 125°C | YES | `derived-spec` | counterpart of Q60 (NO -> YES), same component. datasheet states: ...junction temperature range: -40 °C to 125 °C • DFN6 (3 x 3 mm) and DFN8 (4 x 4 mm) package... | |
| Q65 | U4 | a memory chip | YES | `proposed` | counterpart of Q9 (NO -> YES). Different subject: SW3 datasheet text is too thin to flip against | |
| Q66 | U8 | a maximum operating temperature of 85°C | YES | `derived-spec` | counterpart of Q37 (NO -> YES), same component. datasheet states: ...operating temperature range -40 to +85 °C OP T Storage temperature range -40 to +125 °C STG... | |
| Q67 | U2 | a minimum voltage supply of 36V | NO | `derived-numeric` | counterpart of Q24 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q70 | U8 | a minimum operating temperature of -25°C | NO | `derived-numeric` | counterpart of Q22 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q72 | U2 | an output voltage of 1.8V | NO | `derived-numeric` | counterpart of Q44 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q76 | REG2 | a dropout voltage of 3.6V | NO | `derived-numeric` | counterpart of Q31 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q77 | SW3 | a minimum operating temperature of -55°C | NO | `derived-numeric` | counterpart of Q12 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q78 | U8 | voltage regulation capabilities | NO | `detected` | counterpart of Q55 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q79 | U3 | a maximum I105C frequency of 1MHz | NO | `derived-numeric` | counterpart of Q56 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q80 | SW2 | a minimum operating temperature of -25°C | NO | `derived-numeric` | counterpart of Q25 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q95 | U3 | voltage regulation capabilities | NO | `detected` | counterpart of Q1 (YES -> NO), same component. [capability] no signal for this feature | |
| Q102 | REG2 | a minimum junction temperature of -40°C | YES | `derived-spec` | counterpart of Q16 (NO -> YES), same component. datasheet states: ...junction temperature range: -40 °C to 125 °C • DFN6 (3 x 3 mm) and DFN8 (4 x 4 mm) package... | |
| Q103 | U4 | motion sensor capabilities | NO | `detected` | counterpart of Q51 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q108 | REG1 | a maximum junction temperature of 125°C | YES | `derived-spec` | counterpart of Q18 (NO -> YES), same component. datasheet states: ...tart to reduce the inrush current, foldback current • -40°C to +125°C junction temperature... | |
| Q111 | REG1 | a minimum junction temperature of -40°C | YES | `derived-spec` | counterpart of Q5 (NO -> YES), same component. datasheet states: ...tart to reduce the inrush current, foldback current • -40°C to +125°C junction temperature... | |
| Q113 | U9 | a Bluetooth module | NO | `detected` | counterpart of Q30 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q115 | U9 | a minimum ambient temperature of -65°C | YES | `derived-spec` | counterpart of Q7 (NO -> YES), same component. datasheet states: .........................................................-65°C to +150°C ambient temperature... | |
| Q118 | U2 | a PWM module | YES | `proposed` | counterpart of Q3 (NO -> YES). Different subject: SW2 datasheet text is too thin to flip against | |
| Q120 | U4 | a UART port | NO | `detected` | counterpart of Q42 (YES -> NO), same component. [capability] no signal for this feature | |
