# Power-stage optimization: first component-anchored screen

Status: preliminary, placement HOLD. Requirements revision 0.7. This is a loss and current-stress screen, not a qualified worst-case circuit design. Reproduce with `python3 design-history/02-power-stage-and-control-screen/optimize.py`; inputs and manufacturer links are in `design-history/02-power-stage-and-control-screen/inputs.json`.

## Scope and decision

The sweep enumerates 5,760 combinations: 6/8/10/12 phases; 150/200/250/300/400 kHz per phase; six 0.4–2 µH inductors; two 60 V high-side and four 40/60 V low-side MOSFET candidates; one/two parallel high-side and one/two/three low-side devices. Of these, 3,600 survive the **typical 25°C** inductor current screen. Seventy pass all four efficiency targets under the nominal assumptions. **Zero pass all four under the conservative assumptions.** These counts do not include mechanical, hot saturation, controller sharing or sourcing qualification.

No circuit is selected for placement. Retain two study branches: a lower-frequency TI controller implementation and a common-frequency TI/ADI implementation. The latter is a circuit-variant strategy, not pin compatibility. No phase shedding is credited.

| Candidate | Phases × frequency | L/phase | FETs/phase, HS / LS | 50% nominal η | 50% conservative η | Full-load conservative heat |
|---|---|---|---|---:|---:|---:|
| Best ranking | 10 × 150 kHz | 1.8 µH | CSD18540Q5B / CSD18510Q5B | 96.324% | 94.752% | 136.68 W |
| Highest nominal half-load η | 12 × 150 kHz | 1.8 µH | same | 96.376% | 94.729% | 127.42 W |
| Best common-frequency ranking | 8 × 300 kHz | 1.3 µH | same | 95.380% | 92.809% | 178.31 W |
| Best common-frequency, all 60 V | 8 × 300 kHz | 1.3 µH | CSD18540Q5B / CSD18540Q5B | 94.135% | 90.831% | 226.17 W |

The common-frequency check includes ±10% frequency allowance. A nominal 250 kHz fails the LTC3855 250 kHz lower bound because its assumed minimum would be 225 kHz. The first common grid point is 300 kHz. This correction supersedes the earlier 250 kHz common-frequency screen. Other controller families or tighter guaranteed frequency limits may change that result.

## Calculations and conditional worst cases

At 2 kW and 6.125 V, total current is 326.531 A. Phase ripple is

`ΔIpp = Vo(1 − Vo/Vin)/(L fs)`.

Use Lmin = 0.56 Lnom (−20% tolerance followed by an assumed 30% bias reduction), fs ±10%, and +10% current in the most heavily loaded phase. Peak/RMS screening enumerates input/output endpoints. The 10-phase candidate reaches 53.140 A peak and 37.269 A RMS per phase; the eight-phase candidate reaches 56.820 A peak and 45.423 A RMS. The XAL1580-182 and -132 datasheet saturation figures are typical at 25°C and permit 30% inductance reduction. These screens do not establish hot saturation margin or a safe overcurrent threshold.

Each loss calculation includes MOSFET conduction, transition overlap, gate bias conversion, reverse recovery, approximate Coss energy, inductor copper and assumed core loss, shunts, input/output distribution, auxiliary circuits and capacitor loss. Efficiency is `Pout/(Pout + ΣPloss)`. Both assumption sets use maximum 25°C RDS(on) and DCR; hot multipliers and dynamic losses are assumptions. “Nominal” means the nominal assumption set, not guaranteed or measured typical performance. Losses use minimum output voltage and derated inductance, including the nominal set. Conservative results maximize over three input voltages.

| Conservative loss at 1 kW output | 10 × 150 kHz | 8 × 300 kHz |
|---|---:|---:|
| FET conduction | 12.823 W | 13.926 W |
| HS transition overlap | 12.971 W | 25.942 W |
| Gate bias conversion | 1.136 W | 1.818 W |
| Reverse recovery | 2.217 W | 3.547 W |
| Approximate Coss loss | 4.971 W | 7.953 W |
| Inductor copper | 8.927 W | 6.932 W |
| Assumed core loss | 3.411 W | 8.439 W |
| Sense shunts | 1.660 W | 1.803 W |
| Output distribution | 3.199 W | 3.199 W |
| Input distribution | 0.576 W | 0.600 W |
| Controller/supervision | 1.500 W | 1.320 W |
| Assumed capacitor loss | 2.000 W | 2.000 W |
| **Total** | **55.390 W** | **77.479 W** |

The 96% target permits **41.667 W** at 1 kW. Required reduction is 13.724 W for the lower-frequency branch and 35.812 W for the common-frequency branch. Eliminating recovery loss alone cannot close either gap. The lower-frequency branch still needs combined switching, conduction and magnetic improvements. Gate overlap, Qrr and Coss estimates must be replaced with vendor models and commutation measurements; capacitor/core allowances must be replaced with actual banks and magnetic loss data. Overlap, recovery and Coss terms are screening allocations and may overlap physically; their sum is not a calibrated switching-loss model.

The best-ranking branch gives nominal / conservative efficiencies of 93.378 / 89.617%, 95.742 / 93.350%, 96.324 / 94.752%, and 95.053 / 93.603% at 10/20/50/100% load respectively. The conservative branch misses 10%, 20% and 50% targets.

## Voltage, thermal and sourcing gates

CSD18510Q5B is **40 V**, not 60 V. Every 40 V result is conditional on establishing switch-node ringing, source interruption and clamp behavior. A provisional 80% screen allows at most 32 V VDS, leaving only 7.925 V above maximum steady input. This is a screening policy, not a manufacturer limit or proof. An all-60 V alternative is retained, with a significant loss penalty.

If a provisional maximum sink temperature of 90°C is used, 40°C ambient leaves 50°C rise. Optimistic whole-assembly sink-to-air requirements are at most 0.366°C/W (10-phase branch) and 0.280°C/W (eight-phase branch), before junction/interface gradients. These values do not prove natural convection. The 47.337 in³ / 775.719 cm³ total envelope must include heatsink, capacitors and terminals; physical packing and thermal validation remain open.

Infineon candidate MOSFETs are included, but missing charge maxima are explicit estimates rather than Infineon facts. The Coilcraft inductors have no qualified second manufacturer yet. Controller variants require independent compensation, clocks, sharing, current limits and sensing. The register is not a dual-source BOM. Bench-cable impedance, input filter stability, supply turn-off and restart coordination are outside this stiff-input screen.

## Next electrical decisions

1. Obtain lower-DCR magnetic candidates from a second manufacturer and hot L(I,T)/loss data. Compare custom magnetics if standard parts cannot meet losses and volume.
2. Compare lower-charge MOSFET families with switching models; establish a 40 V clamp/ringing envelope or retain 60 V devices. Qualify both manufacturers against the same limits.
3. Evaluate phase shedding with controller-specific wake behavior and the one-second CPL profile. Preserve full transient availability; no assumed efficiency credit is taken here.
4. Map the aggregate control targets into each controller's actual gm, current-sense gain, slope compensation and sharing network, then close electrical/thermal/sourcing gates before KiCad placement.

## Primary component references

Datasheet-linked parameters and missing fields are recorded individually in inputs.json. TI: [CSD18540Q5B](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf), [CSD18510Q5B](https://www.ti.com/lit/ds/symlink/csd18510q5b.pdf), [LM5143A-Q1](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf). Infineon: [BSC027N06LS5](https://www.infineon.com/part/BSC027N06LS5), [BSC010N04LS6](https://www.infineon.com/part/BSC010N04LS6). [Coilcraft XAL1580](https://www.coilcraft.com/getmedia/7fdfd306-5217-4ddc-b6b7-a2659ceeb6e3/xal1580.pdf). [ADI LTC3855](https://www.analog.com/media/en/technical-documentation/data-sheets/3855f.pdf). Saturation and dynamic parameters must retain their datasheet test conditions; none of the assumed hot multipliers is a guaranteed maximum.
