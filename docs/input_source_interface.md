# Bench-supply input interface — revision 0.5

## Specified assumptions

- Shared input bus powered by a bench supply with a **3,000 W power limit** and **150 A current limit**.
- Supply fault policy: **immediate shutdown, three automatic retries, then latch off** if faults persist.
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

Interpret the user's three retries as **three re-energization attempts after the initial fault**: up to four faulted energizations per latch cycle.

1. A supply-declared fault causes immediate commanded shutdown.
2. After an unspecified retry delay, the supply makes retry 1.
3. If the fault persists, the supply shuts down and similarly makes retries 2 and 3.
4. If retry 3 faults, the supply remains latched off until reset.

The latch-reset mechanism and successful-retry counter-reset policy are unspecified. If a retry succeeds, subsequent operation and treatment of later faults depend on that policy; do not assume four pulses over the entire product lifetime.

**Immediate** is the specified functional response, not a demonstrated zero-second interruption time. Detection, switch turn-off, cable-current decay and output-capacitor discharge are physical processes. A disabled regulator may leave its output capacitor connected to the fault; shutdown is not presumed to be an isolating output disconnect.

### Consequences for converter protection

- The converter still needs its own per-phase cycle-by-cycle current limit and defined output fault response. Supply-side 150 A protection cannot directly protect individual ~40 A output phases, and the converter can deliver >300 A output during normal operation.
- Starting the converter and charging its capacitors must avoid nuisance supply trips or failed retry loops. Coordinate converter soft-start/UVLO with the supply's unspecified retry on/off times.
- A high-side short still requires an input isolation strategy; stopping PWM does not interrupt a shorted semiconductor. The upstream policy helps coordinate isolation but is not a substitute for local protection design.
- Inductive interruption can create overvoltage. Input clamp/snubber needs a bounded loop inductance, shutdown waveform and stored energy.
- Supply and converter input capacitors can discharge into a fault independently of the regulated 150 A setting. Input and output capacitor energy, wiring inductance and local current paths remain in the worst-case fault analysis.
- Repeated-start stress must consider the initial attempt plus three retries, including capacitor recharge, inrush, MOSFET SOA, fuse I²t and junction/inductor thermal accumulation.

For a purely illustrative flat 150 A pulse lasting `ttrip`, one pulse has `I²t = 22,500 × ttrip` A²s and four identical pulses have `90,000 × ttrip` A²s (ttrip in seconds). These expressions exclude overshoot and stored-charge discharge and provide **no finite numerical stress bound** until pulse duration and waveforms are specified. They are not fuse-selection criteria.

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

- Current-limit tolerance, transient overshoot and maximum trip-to-current-interruption delay.
- Retry off-time, retry on-time/qualification window, restart ramp, latch reset and successful-retry counter reset.
- Power-limit regulation/trip behavior and response to other shared loads.
- Supply output capacitance, its discharge path and whether shutdown opens an output disconnect.
- Cable/contact R/L, thermal rating and routing.
- Highest/lowest input voltage versus time, including cold-start and hot-plug.
- Reverse-energy absorption or blocking policy.

These do not prevent first-pass topology/loss studies with the specified assumptions. They must be bounded before assigning verified fault-energy, fuse, TVS, disconnect or semiconductor stress ratings.

## Proposed first-pass bench procedure

Connect with the supply output disabled, energize the input with the converter disabled, and enable the converter after input stabilization. Characterize supply trip/retry behavior with suitable instrumentation before deliberate fault testing. Keep hot-plug outside the initial qualification sequence until its envelope and protection are defined. This is a proposed procedure, not evidence of fault or surge compliance.

## Reproducibility

Run `python3 analysis/input_source_budget.py`. Results are in `analysis/input_source_budget.json`. This is a steady budget and resistance-sensitivity calculation; no source control-loop, timed fault, inrush, inductive hot-plug or cable thermal model is claimed.
