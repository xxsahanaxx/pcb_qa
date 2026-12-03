# Datasheet questions needing review -- fan_controller

20 of 120 questions had their answer decided by reading `embeddings/*_chunks.json`, not by a human. Confirm each one against the real datasheet and correct the questions file **in place** -- never reorder it, because every results CSV addresses questions by position.

How each answer was reached, and what can go wrong:

| Source | Method | Measured | Main risk |
|---|---|---|---|
| `detected` / `proposed` | capability keywords, strong and weak signals | 98% vs the curated answers | an incidental mention: a part whose sheet says "regulator" in passing |
| `derived-spec` | a value read out of a spec table | 81% vs the curated answers | a family datasheet stating several values, one per variant |
| `derived-numeric` | a stated value replaced by a plausible wrong one | n/a | the substitute is checked against every number the sheet states, but only within its spec tables |

| Q# | Component | Feature | Answer | Source | Evidence | Correct? |
|---|---|---|---|---|---|---|
| Q61 | C2 | a maximum operating temperature of 125°C | YES | `derived-spec` | counterpart of Q24 (NO -> YES), same component. datasheet states: ...plications or for frequency discriminating Benefits • -55°C to +125°C operating temperature... | |
| Q62 | U3 | a minimum voltage of 36V | NO | `derived-numeric` | counterpart of Q14 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q64 | U1 | a maximum operating temperature of 105°C | NO | `derived-numeric` | counterpart of Q17 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q70 | U2 | a minimum storage temperature of -65°C | YES | `derived-spec` | counterpart of Q34 (NO -> YES), same component. datasheet states: ...storage temperature.....................................-65°C to +150°C age to the device... | |
| Q72 | U3 | a maximum voltage of 3.6V | NO | `derived-numeric` | counterpart of Q6 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q73 | C1 | a maximum operating temperature of 85°C | NO | `derived-numeric` | counterpart of Q40 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q74 | R2 | a minimum operating temperature of -25°C | NO | `derived-numeric` | counterpart of Q21 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q75 | R4 | a maximum operating temperature of 105°C | NO | `derived-numeric` | counterpart of Q13 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q76 | U2 | DAC channels | YES | `proposed` | counterpart of Q4 (NO -> YES). Different subject: R3 has nothing that answers YES | |
| Q78 | U2 | a maximum voltage of 3.6V | NO | `derived-numeric` | counterpart of Q25 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q81 | U1 | a minimum junction temperature of 0°C | YES | `derived-spec` | counterpart of Q19 (NO -> YES), same component. datasheet states: ...junction temperature range 0°C to 125°C 120 TJ = 25°C 0.2 A ch d a ju n s g t e pin curren... | |
| Q91 | U2 | USB capabilities | NO | `detected` | counterpart of Q1 (YES -> NO), same component. [capability] no signal for this feature | |
| Q92 | U1 | a maximum junction temperature of 125°C | YES | `derived-spec` | counterpart of Q37 (NO -> YES), same component. datasheet states: ...junction temperature range 0°C to 125°C 120 TJ = 25°C 0.2 A ch d a ju n s g t e pin curren... | |
| Q96 | U2 | a PWM module | YES | `proposed` | counterpart of Q43 (NO -> YES). Different subject: R4 has nothing that answers YES | |
| Q97 | U2 | a minimum voltage of 3.6V | NO | `derived-numeric` | counterpart of Q9 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q110 | U3 | an internal CAN clock | NO | `detected` | counterpart of Q35 (YES -> NO), same component. [capability] no signal for this feature | |
| Q111 | U3 | a minimum storage temperature of -65°C | YES | `derived-spec` | counterpart of Q28 (NO -> YES). Different subject: R2 has nothing that answers YES | |
| Q113 | U3 | a UART port | NO | `detected` | counterpart of Q57 (YES -> NO), same component. [capability] no signal for this feature | |
| Q115 | C2 | a minimum operating temperature of -30°C | NO | `derived-numeric` | counterpart of Q29 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q120 | U1 | a maximum input voltage of 24V | NO | `derived-numeric` | counterpart of Q31 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
