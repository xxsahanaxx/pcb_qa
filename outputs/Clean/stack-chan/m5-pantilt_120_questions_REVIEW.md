# Datasheet questions needing review -- stack-chan

20 of 120 questions had their answer decided by reading `embeddings/*_chunks.json`, not by a human. Confirm each one against the real datasheet and correct the questions file **in place** -- never reorder it, because every results CSV addresses questions by position.

How each answer was reached, and what can go wrong:

| Source | Method | Measured | Main risk |
|---|---|---|---|
| `detected` / `proposed` | capability keywords, strong and weak signals | 98% vs the curated answers | an incidental mention: a part whose sheet says "regulator" in passing |
| `derived-spec` | a value read out of a spec table | 81% vs the curated answers | a family datasheet stating several values, one per variant |
| `derived-numeric` | a stated value replaced by a plausible wrong one | n/a | the substitute is checked against every number the sheet states, but only within its spec tables |

| Q# | Component | Feature | Answer | Source | Evidence | Correct? |
|---|---|---|---|---|---|---|
| Q62 | Q2 | a minimum storage temperature of -65°C | YES | `derived-spec` | counterpart of Q4 (NO -> YES), same component. datasheet states: ...storage temperature -65 ~ 150 °C STG * These ratings are limiting values above which the... | |
| Q63 | Q1 | a minimum junction temperature of -30°C | NO | `derived-numeric` | counterpart of Q46 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q74 | Q1 | a maximum drain voltage of 2.5V | NO | `derived-numeric` | counterpart of Q23 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q77 | Q1 | a forward voltage of -1.2V | YES | `derived-spec` | counterpart of Q51 (NO -> YES), same component. datasheet states: ...diode. S VSD Diode Forward Voltage --- --- -1.2 V TJ = 25°C, IS = -1.0A, VGS = 0V(cid:6)(cid:7) trr Reverse Recovery Time --- 29... | |
| Q81 | Q1 | a maximum storage temperature of 150°C | YES | `derived-spec` | counterpart of Q18 (NO -> YES), same component. datasheet states: ...storage temperature Range -55 to + 150 °C Thermal Resistance Parameter Typ. Max. Units Rθ... | |
| Q84 | Q2 | a USB connection | NO | `detected` | counterpart of Q12 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q86 | Q2 | a collector power dissipation of 310mW | YES | `derived-spec` | counterpart of Q59 (NO -> YES). Different subject: the original subject was exhausted | |
| Q89 | Q2 | a collector base voltage of -80V | YES | `derived-spec` | counterpart of Q37 (NO -> YES), same component. datasheet states: ...meter Value Units V Collector-Base Voltage CBO : BC856 -80 V : BC857/860 -50 V : BC858/859 -30 V V Collector-Emitter Voltage CEO... | |
| Q91 | Q1 | a maximum junction temperature of 150°C | YES | `derived-spec` | counterpart of Q32 (NO -> YES), same component. datasheet states: ...junction and storage temperature Range -55 to + 150 °C Thermal Resistance Parameter Typ. Max. Units Rθ... | |
| Q93 | Q2 | an emitter base voltage of -5V | YES | `derived-spec` | counterpart of Q57 (NO -> YES). Different subject: the original subject was exhausted | |
| Q97 | U1 | a minimum storage temperature of -65°C | YES | `derived-spec` | counterpart of Q7 (NO -> YES), same component. datasheet states: ...storage temperature Range .............................-65°C to +160°C 8-Pin Plastic DIP... | |
| Q101 | Q2 | a maximum storage temperature of 150°C | YES | `derived-spec` | counterpart of Q29 (NO -> YES), same component. datasheet states: ...storage temperature -65 ~ 150 °C STG * These ratings are limiting values above which the... | |
| Q103 | U1 | ADC channels | NO | `detected` | counterpart of Q50 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q104 | Q2 | a junction temperature of 70°C | NO | `derived-numeric` | counterpart of Q43 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q105 | U1 | a maximum storage temperature of 160°C | YES | `derived-spec` | counterpart of Q15 (NO -> YES), same component. datasheet states: ...storage temperature Range .............................-65°C to +160°C 8-Pin Plastic DIP... | |
| Q111 | Q2 | a collector base voltage of 2.5V | NO | `derived-numeric` | counterpart of Q21 (YES -> NO), same component. same spec, changed to a value the datasheet does not state | |
| Q113 | U1 | a maximum supply voltage of 7V | YES | `derived-spec` | counterpart of Q39 (NO -> YES), same component. datasheet states: ...ute Maximum Ratings Supply Voltage (VCC) .............................................................7V 14-Pin Plastic DIP (der... | |
| Q116 | Q1 | a minimum storage temperature of -55°C | YES | `derived-spec` | counterpart of Q9 (NO -> YES), same component. datasheet states: ...storage temperature Range -55 to + 150 °C Thermal Resistance Parameter Typ. Max. Units Rθ... | |
| Q118 | U1 | motion sensor capabilities | NO | `detected` | counterpart of Q26 (YES -> NO), same component. [numeric->capability] no signal for this feature | |
| Q120 | Q2 | a collector emitter voltage of -65V | YES | `derived-spec` | counterpart of Q54 (NO -> YES), same component. datasheet states: ...: BC858/859 -30 V V Collector-Emitter Voltage CEO : BC856 -65 V : BC857/860 -45 V : BC858/859 -30 V V Emitter-Base Voltage -5 V ... | |
