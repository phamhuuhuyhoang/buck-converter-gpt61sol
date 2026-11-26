# Bench-supply input interface — revision 0.6

## Specified assumptions

- Shared input bus powered by a bench supply with a **3,000 W power limit** and **150 A current limit**.
- Supply fault policy: **10 us shutdown delay, three automatic retries at 60 s intervals, then latch off** if faults persist. Reset requires **power cycling the bench supply**.
- **12 in (304.8 mm)** source-to-converter cable. Provisionally interpret this as 12 in per positive/return lead (24 in total copper path). Gauge, insulation, routing, contact resistance and inductance remain unspecified.
- Existing 20.925–24.075 V steady input requirement is retained. Measuring that range at the board input terminals remains the proposed acceptance definition.
- The bench supply is external test infrastructure and is excluded from converter density volume. Excluding external cable volume remains a proposed definition in requirements.md.

## Steady power and current budget

At 2,000 W output and the 91% full-load efficiency target, converter input power is **2197.802 W**. Required current is **97.680 A** at 22.5 V and **105.032 A** at 20.925 V.

This leaves **44.968 A below the assumed 150 A setting** at the largest calculated normal input current, and **802.198 W below the 3 kW power limit** before external cable loss, inrush and other shared loads. The current-setting margin is not an inrush allowance, an OCP tolerance budget or a bound on fast fault pulses.

Both source constraints apply. The continuous algebraic envelope is:

`Iavailable <= min(150 A, 3000 W / Vsupply)`

| Supply terminal voltage | Power-only ceiling | Continuous envelope upper bound | Tighter constraint |
|---|---:|---:|---|
| 20.925 V | 143.369 A | 143.369 A | 3 kW power limit |
| 22.500 V | 133.333 A | 133.333 A | 3 kW power limit |
| 24.075 V | 124.611 A | 124.611 A | 3 kW power limit |

The two limits intersect at **20 V = 3,000 W / 150 A**, below the specified steady operating range. Thus 150 A is not a continuous deliverable current at 22.5 V while respecting the 3 kW limit. This is constraint arithmetic, not an assumed constant-power control characteristic. Behavior when the power limit is reached still needs to be defined; it is not inferred from the overcurrent fault policy.

## Supply fault state sequence

Interpret three retries as three re-energization attempts after the initial fault: up to four faulted energizations per latch cycle. For the first-pass model, interpret 10 us as the total delay from fault onset to active source disable, and 60 s as off-time from each shutdown to the next retry. Stored-charge discharge is a separate path. Verify these timing reference points when qualifying the actual source.

1. An initial fault commands shutdown after **10 us**.
2. Wait **60 s**, then retry 1. If the fault persists, shut down after 10 us.
3. Repeat the 60 s wait and fault response for retries 2 and 3.
4. If retry 3 also faults, remain **latched off until the bench supply is power cycled**.

For a fault present immediately on each re-energization, neglecting additional startup ramps:

| Attempt | Fault onset / re-energization relative to initial fault | Active source disabled | State afterward |
|---|---:|---:|---|
| Initial | 0 s | 0.000010 s | Wait 60 s |
| Retry 1 | 60.000010 s | 60.000020 s | Wait 60 s |
| Retry 2 | 120.000020 s | 120.000030 s | Wait 60 s |
| Retry 3 | 180.000030 s | 180.000040 s | Latched off |

This is a functional timing model, not a measured source waveform. Minimum power-cycle off-time, successful-retry counter-reset behavior, restart ramp and healthy-output qualification time are still unspecified. The 60 s interval does not prove complete thermal recovery or capacitor discharge.

Disabling active source drive does not necessarily disconnect the supply output capacitor. A disabled regulator can leave stored charge connected to the fault; current decay and terminal-voltage decay therefore require their own model.

### Conditional source pulse calculations

A flat 150 A pulse for 10 us gives:

- Charge: `I t = 1.5 mC` per pulse.
- `I²t = 0.225 A²s` per pulse; **0.900 A²s** for four identical pulses.
- At the steady upper voltage of 24.075 V, `V I t = 36.1125 mJ` per pulse, or **144.45 mJ** for four pulses, without crediting instantaneous 3 kW power clamping.
- If the 3 kW power limit is also enforced throughout each 10 us pulse, the corresponding active-source energy is at most **30 mJ per pulse / 120 mJ for four**. Dynamic enforcement of this power limit is not yet established.

The flat-150-A scenario is a conservative current-setting calculation, not simultaneous proof of the 3 kW dynamic envelope. These figures exclude pre-detection current history, overshoot, supply/converter capacitor discharge and wiring-inductance effects. They do not bound total fault energy, rate a fuse, demonstrate MOSFET SOA, or guarantee survival of a shorted phase. I²t summed over four widely separated pulses is an accounting quantity, not an adiabatic fuse/thermal model.

### Consequences for converter protection

- Keep independent per-phase cycle-by-cycle current limiting and defined converter output-fault protection. A 150 A source limit does not directly protect individual output phases.
- Coordinate converter UVLO/soft-start with supply re-energization. The retry wait is now specified; the restart voltage ramp and charge/inrush behavior are not.
- A high-side short still needs an input isolation strategy: stopping PWM cannot interrupt a shorted semiconductor.
- Evaluate inductive interruption using bounded cable R/L and an actual current-decay waveform before selecting a clamp or snubber.
- Include supply/input/output capacitor discharge paths and repeated-restart stresses in protection analysis. The active-source pulse estimates do not replace these calculations.

## Cable resistance sensitivity

This parameter study uses total positive-plus-return resistance including contacts. It does not select wire gauge or approve ampacity. Board input is held at 20.925 V, so required supply voltage includes cable drop.

| Assumed loop R | Drop at 105.03 A | Loop loss | Required supply voltage | Power headroom before other loads |
|---|---:|---:|---:|---:|
| 0 mΩ | 0.000 V | 0.00 W | 20.925 V | 802.20 W |
| 1 mΩ | 0.105 V | 11.03 W | 21.030 V | 791.17 W |
| 2 mΩ | 0.210 V | 22.06 W | 21.135 V | 780.13 W |
| 5 mΩ | 0.525 V | 55.16 W | 21.450 V | 747.04 W |

At fixed supply terminal voltage, wiring drop instead reduces board input voltage. Do not assume minimum source-terminal voltage and minimum board-terminal voltage simultaneously without accounting for this drop. Bench remote sensing could compensate DC drop if supported and qualified; it is not presumed.

## Remaining quantitative source requirements

- Current-limit tolerance, transient overshoot and the physical active-output interruption waveform associated with the assumed 10 us shutdown.
- Restart ramp, healthy-output qualification window, minimum bench power-cycle off-time and successful-retry counter-reset policy. Retry off-time is assumed 60 s and latch reset is bench power cycling.
- Power-limit regulation/trip behavior and response to other shared loads.
- Supply output capacitance, its discharge path and whether shutdown opens an output disconnect.
- Cable/contact R/L, thermal rating and routing.
- Highest/lowest input voltage versus time, including cold-start and hot-plug.
- Reverse-energy absorption or blocking policy.

These do not prevent first-pass topology/loss studies with the specified assumptions. They must be bounded before assigning verified fault-energy, fuse, TVS, disconnect or semiconductor stress ratings.

## Proposed first-pass bench procedure

Connect with the supply output disabled, energize the input with the converter disabled, and enable the converter after input stabilization. Characterize supply trip/retry behavior with suitable instrumentation before deliberate fault testing. Keep hot-plug outside the initial qualification sequence until its envelope and protection are defined. This is a proposed procedure, not evidence of fault or surge compliance.

## Reproducibility

Run `python3 design-history/01-requirements-and-feasibility/input_source_budget.py`. Results are in `design-history/01-requirements-and-feasibility/input_source_budget.json`. This is a steady budget and resistance-sensitivity calculation; it also calculates the conditional active-source pulse quantities and idealized retry timeline. No source control-loop, switched fault-current waveform, inrush, inductive hot-plug or cable thermal simulation is claimed.
