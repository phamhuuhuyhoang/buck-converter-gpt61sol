# Constant-power load transient profile — revision 0.7

## Confirmed and derived requirements

- Constant-power load, with 10–90% transitions of the 2 kW rating: **200 W to 1,800 W**.
- Output measured at converter board terminals.
- Transient band: **6.0625–6.4375 V (±3%)**, including pre-ramp DC error and ripple under the proposed measurement definition.
- Return to and remain within **6.125–6.375 V (±2%)** within **100 us after a ramp ends**, until the next commanded ramp.
- Ramps occur **every second**.
- Preserve the original **3.5 A/us actual load-current slew limit**. Conversion to a nominal-equivalent power ramp below is a proposed waveform construction, not a change to this requirement.

## Proposed repeatable command waveform

Use alternating upward and downward power ramps, with one ramp start each second. The full up/down cycle is two seconds. Start the test with 200 W established before the first upward ramp.

At exactly 6.25 V, the endpoints are 32 A and 288 A. A nominal-equivalent power slew is:

`dPcmd/dt = 6.25 V × 3.5 A/us = 21.875 W/us`

The corresponding linear-power ramp duration is:

`Tramp = (1800 - 200) W / 21.875 W/us = 73.142857 us`

| Event | Ramp start | Nominal-equivalent ramp end | Deadline to settle within ±2% |
|---|---:|---:|---:|
| 200 → 1800 W | 0 s | 0.000073143 s | 0.000173143 s |
| 1800 → 200 W | 1 s | 1.000073143 s | 1.000173143 s |
| Next upward ramp | 2 s | Repeat profile | Repeat profile |

Each plateau lasts approximately **0.999926857 s** after its preceding ramp. Do not interpret one ramp per second as a complete upward/downward cycle every second. The alternating start-to-start interpretation is explicit so the test can be reproduced; revise it if a different event definition is intended.

Voltage must stay within ±3% through the ramp and recovery interval, enter the ±2% band by the deadline, and stay within that band through the remainder of the dwell. A single crossing of the ±2% boundary does not establish settling. Scope bandwidth, probe arrangement and measurement uncertainty remain qualification inputs.

The symmetric profile averages **1,000 W**, but this does not reduce the separately confirmed **2 kW continuous at 40°C** thermal rating. Use a separate continuous-full-power thermal test.

## Constant power is not constant current

Within the operating band:

`Iload(t) = Pcmd(t) / Vout(t)`

At the 1800 W endpoint, current is **288 A at 6.25 V**, but **296.907 A at the 6.0625 V transient floor**. Do not replace the load by a prescribed 32–288 A current source and call it a CPL simulation.

At a fixed operating point, the differential load resistance is:

`r_incremental = dV/dI = -Vout² / Pload`

At 6.25 V this is **-21.701 mΩ at 1800 W** and **-19.531 mΩ at 2000 W**. A voltage drop therefore increases current demand. This load feedback changes damping and must be included in converter stability analysis. These algebraic resistance values alone do not determine whether a compensated converter is stable.

The negative incremental impedance and associated stability concern are described in the primary research paper [Controlling the Input Impedance of Constant Power Loads](https://emsg.mit.edu/wp-content/uploads/2018/11/papera.pdf), Gutierrez, Lindahl, Banerjee and Leeb, 2018. The numerical values here are derived for this converter's requirements. A real load's constant-power behavior has finite bandwidth; ideal CPL over the relevant loop bandwidth is a first-pass model, not a measured load impedance.

### Reconcile the current-slew limit with the power command

Actual current slew follows:

`dI/dt = (1/Vout) dPcmd/dt - (Pcmd/Vout²) dVout/dt`

Even at fixed 6.0625 V, a 21.875 W/us ramp produces **3.608 A/us**, exceeding the original 3.5 A/us limit. Output-voltage movement contributes the second term as well. Thus 73.143 us is a **nominal equivalent**, not a guaranteed actual ramp time for a CPL.

For Step 2:

1. Simulate the ideal CPL with the nominal-equivalent power command as a defined stress case, logging actual dI/dt.
2. Simulate a load implementation with a 3.5 A/us current-slew limit and the same 200/1800 W target endpoints. While the limiter is active, realized power need not equal a linear Pcmd/V command, so record the realized ramp end and apply the settling clock to the declared test definition.
3. Resolve the final test-waveform/current-slew interpretation before acceptance testing. Do not silently waive 3.5 A/us or claim the ideal stress case is exactly the specified slew-limited load.

No startup/fault CPL behavior is specified. An ideal P/V source becomes singular at zero voltage; model the real load's UVLO, current ceiling and enabling behavior explicitly rather than adding a hidden clamp that improves apparent stability.

## Existing calculations: acceptance status changed

The earlier 80/120 mF delayed-current-ramp envelopes remain useful historical capacitor-budget estimates. They do **not** model P/V feedback, voltage restoration, CPL bandwidth or the new 100 us settling requirement. Their numerical voltage-allocation margins are not present product-compliance passes.

`design-history/01-requirements-and-feasibility/calculate.py` now marks those transient results as inapplicable to the CPL requirement and leaves CPL compliance unassessed. Its steady-state sizing and loss estimates remain illustrative and unchanged.

## Step 2 model and evidence required

- Include voltage feedback, per-phase current behavior, output capacitance/ESR, source impedance, modulation limits and load P/V dynamics.
- Compare loop stability across voltage, power, phase count, C/L/ESR and load-bandwidth corners; check phase-shedding exit explicitly.
- Simulate both ramp directions, retain the ±3% excursion constraint, and evaluate sustained ±2% settling by the 100 us deadline.
- Check actual current slew, current-limit encounters and realized endpoint powers.
- Use parameter-bounded analytical and simulated results for design selection, then confirm with a suitable CP electronic-load fixture and prototype measurements.

## Reproducibility

Run `python3 design-history/01-requirements-and-feasibility/load_profile.py`. Outputs:

- `design-history/01-requirements-and-feasibility/load_profile.json`: requirements, command timings, nominal references and CPL algebraic corners.
- `design-history/01-requirements-and-feasibility/power_profile_nominal_reference.csv`: commanded power and current **if voltage were exactly 6.25 V**. No measured/simulated converter waveform is included.

This script does not demonstrate converter settling, stability or transient compliance.
