# Datasheet questions needing review -- AcornRobotElectronics

20 of 120 questions had their answer decided by reading `embeddings/*_chunks.json`, not by a human. Confirm each one against the real datasheet and correct the questions file **in place** -- never reorder it, because every results CSV addresses questions by position.

How each answer was reached, and what can go wrong:

| Source | Method | Measured | Main risk |
|---|---|---|---|
| `detected` / `proposed` | capability keywords, strong and weak signals | 98% vs the curated answers | an incidental mention: a part whose sheet says "regulator" in passing |
| `derived-spec` | a value read out of a spec table | 81% vs the curated answers | a family datasheet stating several values, one per variant |
| `derived-numeric` | a stated value replaced by a plausible wrong one | n/a | the substitute is checked against every number the sheet states, but only within its spec tables |

| Q# | Component | Feature | Answer | Source | Evidence | Correct? |
|---|---|---|---|---|---|---|
| Q65 | U32 | a PWM module | NO | `detected` | counterpart of Q54 (YES -> NO), same component. [capability] no signal for this feature | |
| Q67 | U32 | voltage regulation capabilities | NO | `detected` | counterpart of Q41 (YES -> NO), same component. [capability] no signal for this feature | |
| Q68 | U33 | a maximum operating temperature of 70°C | NO | `derived-numeric` | counterpart of Q1 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q70 | U33 | I2C capabilities | YES | `detected` | counterpart of Q45 (NO -> YES), same component. [capability] strong: ...and space-constrained, sensor measurement • I2C interface: four pin-selectable addresses applications.... | |
| Q73 | U12 | a quiescent current of 0mA | YES | `derived-spec` | counterpart of Q27 (NO -> YES), same component. datasheet states: ...6 V IN I Operating quiescent current I = 0 mA, not switching, V = 1.3 V 28 50 μA Q OUT FB Q OUT FB I Shutdown current EN = GND 0... | |
| Q74 | U6 | a minimum storage temperature of -65°C | YES | `derived-spec` | counterpart of Q23 (NO -> YES), same component. datasheet states: ...storage temperature Range ...................-65°C to 150°C Lead Temperature (Soldering,... | |
| Q77 | U6 | a maximum operating junction temperature of 70° | NO | `derived-numeric` | counterpart of Q32 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q86 | U32 | a minimum operating temperature of -40°C | YES | `derived-spec` | counterpart of Q12 (NO -> YES), same component. datasheet states: ...operating temperature range -40 to +85 °C TSTG Storage temperature range -40 to +125 °C Not... | |
| Q88 | U33 | a maximum supply voltage of 3.3V | YES | `derived-spec` | counterpart of Q9 (NO -> YES), same component. datasheet states: ...5 0 0.5 1.0 1.5 2.0 Supply Voltage (V) Input Signal (V) VDD = 3.3V, FSR = ±2.048V, DR = 8SPS, best fit Figure 5-8. INL vs Supply... | |
| Q91 | U25 | a minimum junction temperature of -40°C | YES | `derived-spec` | counterpart of Q50 (NO -> YES). Different subject: the original subject was exhausted | |
| Q99 | U12 | an output voltage of 28V | YES | `derived-spec` | counterpart of Q22 (NO -> YES), same component. datasheet states: ...range 1.8 6 V IN V Output voltage range 28 V OUT L Inductor(1) 2.2 10 μH f Switching frequency(1) 1 MHz C Input capacitor (1) 4.... | |
| Q103 | U6 | a maximum storage temperature of 150°C | YES | `derived-spec` | counterpart of Q26 (NO -> YES), same component. datasheet states: ...storage temperature Range ...................-65°C to 150°C Lead Temperature (Soldering,... | |
| Q105 | U12 | a maximum ambient temperature of 105°C | NO | `derived-numeric` | counterpart of Q6 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q107 | C18 | a minimum operating temperature of -25° | NO | `derived-numeric` | counterpart of Q46 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q111 | U25 | a maximum operating junction temperature of 85° | NO | `derived-numeric` | counterpart of Q39 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q112 | C18 | a maximum operating temperature of 125°C | YES | `derived-spec` | counterpart of Q34 (NO -> YES). Different subject: the original subject was exhausted | |
| Q113 | U25 | a minimum operating junction temperature of -55° | NO | `derived-numeric` | counterpart of Q43 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q115 | U3 | a maximum supply voltage of 36V | NO | `derived-numeric` | counterpart of Q60 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q117 | U12 | a PWM module | YES | `detected` | counterpart of Q37 (NO -> YES), same component. [capability] weak ('pwm' x3): ...tional) C1 FB 4.7μF C2 L1:Murata LQH4C100K04 PWM EN GND 1μF RS D1:Motorola MBR0530 PWM EN GND... | |
| Q118 | U3 | an output voltage of -1V | YES | `derived-spec` | counterpart of Q47 (NO -> YES), same component. datasheet states: ...-0.3V ≤ V ≤ +V V IN Output voltage to ground (Steady-state) -1 V Power dissipation Internally Limited Maximum junction temperatu... | |
