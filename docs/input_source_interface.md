# Bench-supply input interface — revision 0.4

## Specified assumptions

- Shared input bus powered by a bench power supply with a **3,000 W power limit**.
- **12 in (304.8 mm)** source-to-converter cable.
- Provisionally interpret the cable length as 12 in per positive/return lead: 24 in total copper path. Gauge, insulation, arrangement, terminal resistance and lead inductance remain unspecified.
- Existing 20.925–24.075 V steady input requirement is retained. Measuring that range at the board input terminals remains the proposed acceptance definition.
- The bench supply is external test infrastructure and is excluded from converter power-density volume. External cable exclusion remains a proposed definition in requirements.md.

## Steady power and current budget

At 2,000 W output and the 91% full-load efficiency target, converter input power is **2197.802 W**. This requires **97.680 A** at 22.5 V and **105.032 A** at 20.925 V, before adding any current associated with inrush or other bus loads.

The 3 kW power limit leaves **802.198 W** before external wiring loss and other shared loads. This is a conditional power-budget result, not confirmation of the supply current rating at the operating voltage.

For example, a supply whose actual voltage-current envelope limits output to less than approximately 105 A at the required source voltage could be insufficient at the low-input corner despite its 3 kW nameplate rating. The model or voltage-current envelope must be obtained before claiming source adequacy.

For scale, 3,000 W / V gives 143.369 A at 20.925 V, 133.333 A at 22.5 V, and 124.611 A at 24.075 V. **These are theoretical power-only current ceilings, not the actual current-limit setting, pulse-current bound, or short-circuit rating.**

## Cable resistance sensitivity

The following is a parameter study of **total positive-plus-return loop resistance, including contacts**. It is not a wire-gauge selection or a thermal/ampacity approval. Board input voltage is held at 20.925 V; the required source voltage includes the calculated drop.

| Assumed total loop R | Drop at 105.03 A | Loop loss | Required supply voltage | Supply power headroom* |
|---|---:|---:|---:|---:|
| 0 mΩ | 0.000 V | 0.00 W | 20.925 V | 802.20 W |
| 1 mΩ | 0.105 V | 11.03 W | 21.030 V | 791.17 W |
| 2 mΩ | 0.210 V | 22.06 W | 21.135 V | 780.13 W |
| 5 mΩ | 0.525 V | 55.16 W | 21.450 V | 747.04 W |

*Before any other loads on the shared bus. Currents and losses are conditional on 91% conversion efficiency and the board receiving 20.925 V.

At fixed bench-supply terminal voltage, cable drop instead reduces converter input voltage. Do not simultaneously assume minimum supply-terminal voltage and minimum board-terminal voltage without accounting for that drop. Bench remote sensing could compensate DC drop only if the supply supports it and its sensing limits/stability are qualified.

## What is still unbounded

- Actual bench-supply current limit, CV/CC/constant-power transition and recovery behavior.
- Supply output capacitance and its discharge path. Stored charge can produce fault pulses above the steady power-limited current.
- Cable and connector resistance, thermal rise and loop inductance. A 12 in distance does not determine them.
- Other shared-bus load allocation and disturbances.
- Input hot-plug overshoot, maximum surge and minimum undershoot versus time.
- Whether the bench supply can absorb returned energy or has reverse-current protection.

## Proposed first-pass bench procedure

For initial prototype qualification, connect the converter with the bench output disabled, energize the input with the converter disabled, then enable the converter after input stabilization. Do not hot-plug at power until a bounded hot-plug requirement and suitable protection have been designed. This is a proposed test sequence, not evidence of source stability, surge compliance or fault isolation.

No input-fuse, TVS, disconnect, inrush or MOSFET voltage rating is released solely from the 3 kW and 12 in assumptions. Continue first-pass loss/topology studies with the documented source assumptions; close the relevant stress limits before freezing protection components.

## Reproducibility

Run `python3 analysis/input_source_budget.py`. Results are in `analysis/input_source_budget.json`. The script performs only steady power arithmetic and resistance sensitivity; it does not simulate a bench-supply feedback loop, switching ripple, fault clearing, inductive hot-plug, or thermal cable rating.
