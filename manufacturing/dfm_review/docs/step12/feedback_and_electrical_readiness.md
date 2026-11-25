# Feedback correction and electrical integration checkpoint

November 24, 2026. The next electrical audit found that the existing feedback
divider was outside TI's adjustable-output impedance guidance. This checkpoint
corrects that value pair, cross-checks its static error, establishes separate
ground-error budgets, and screens bias shortcuts before additional placement.
It does not close the bias, grounding or transient-performance gates.

## Value-only feedback ECO

TI's LM5143A-Q1 guidance requires divider Thévenin impedance above 5 kΩ for
adjustable-output recognition. The old 9.417 kΩ / 1 kΩ pair gives only 904 Ω.
This is outside the stated guidance; the exact power-up behavior of that pair in
primary interleaved mode has not been demonstrated. The electrical-table
recognition row lists normal/low-IQ mode test conditions, while the accompanying
adjustable-divider guidance is general. We do not claim the old hardware was
proven to select a particular fixed-output mode.

| Parameter | Previous | Corrected |
|---|---:|---:|
| RFBT1 | 9.417 kΩ | **94.2 kΩ** |
| RFBB1 | 1 kΩ | **10 kΩ** |
| Nominal divider Thévenin resistance | 904.003 Ω | **9,040.307 Ω** |
| Minimum under the resistor envelope below | 903.370 Ω | **9,033.979 Ω** |
| Calculated nominal setpoint | 6.2502 V | **6.2520 V** |

Both resistor values retain the existing 0.01% selection target. Exact parts,
temperature/lifetime limits and independent-manufacturer alternates are still
unqualified; this is not a procurement BOM. The 2 mV nominal offset is included
in the error calculation against the unchanged 6.25 V requirement.

The current five-sheet schematic, both PCBs, working inventory and review BOM
are updated. All other component values and every node/net assignment are
unchanged. Complete serialized copper, zone, via and board-outline blocks compare
unchanged before/after the PCB edit. No new component or footprint was placed.
The historical integration project remains unchanged; the current review
generator contains the value override.

- [Updated schematic PDF](../../kicad/layout_review/buck_integrated.pdf),
  [native controller sheet](../../kicad/layout_review/controllers.kicad_sch),
  [controller-sheet preview](../../analysis/step12/results/controllers_after.png).
- [Full PCB](../../kicad/layout_review/buck_integrated.kicad_pcb) and
  [cell PCB](../../kicad/controller_cell_review/controller_cell.kicad_pcb).
- [Value-only copper invariants](../../analysis/step12/results/full/value_eco.json),
  [schematic topology/value comparison](../../analysis/step12/results/schematic_eco_checks.json).

## Conditional static worst-case analysis

The resistor envelope is ±0.07% per resistor: 0.01% initial, 0.02% temperature,
and 0.04% aging contributions summed arithmetically. The temperature contribution
represents a **2 ppm/°C selection target over up to 100°C displacement from
25°C**. Temperature and aging contributions are not approved part guarantees.
Controller limits used are VFB = 0.594–0.606 V and a conservative signed ±30 nA
input-bias envelope. All independent corner signs are enumerated.

| Screen | Result |
|---|---:|
| Reference, resistor and FB-bias errors only | 6.178828–6.325346 V |
| Including the allocated ground/sense errors below | **6.153014–6.351212 V** |
| Required settled window | 6.125–6.375 V |
| Worst absolute error from 6.25 V | 101.212 mV, or 1.61939% |
| Remaining symmetric dynamic settling allowance | 23.788 mV |
| Remaining symmetric ramp allowance under the ±3% baseline | 86.288 mV |

These are conditional bounds, not measured regulation. Source/load regulation
outside the specified reference conditions, actual ground noise, resistor
lifecycle data and hardware startup still require qualification.

The next control-model iteration should reserve at least **1.7% static error**,
leaving 18.75 mV dynamic settling and 81.25 mV dynamic ramp allowance. The prior
1.5% allocation was too small for these combined assumptions. The 100 µs and CPL
requirements are unchanged; prior transient failures remain open.

## Ground and feedback-capacitance implications

Let A = 1 + Rtop/Rbottom, Gi be the IC's AGND potential, Gb the divider-bottom
potential, and G0 the selected output-negative terminal potential. With a
positive-sense lead error Vp, the static relation is:

\[
V_{OUT}=A V_{REF}+I_{FB}R_{top}+(G_b-G_0)+A(G_i-G_b)-V_p.
\]

A common IC/divider ground shift acts at unity gain. Their **differential** ground
error is amplified by about 10.42. The current allocation is ±3 mV for Gb−G0,
±2 mV for Gi−Gb and ±2 mV for positive-sense error. None has been extracted or
measured. After the 3 mV and 2 mV remote-sense allocations, the theoretical local
ground mismatch limit is about 4.285 mV; the 2 mV target retains margin.

This does not authorize copying the cell's local RAG tie three times onto the
shared AGND/COMP/SS network. Ground domains, control-reference offsets, output
Kelvin sensing and power-return voltage must be evaluated together.

The higher divider impedance also raises sensitivity to FB-node capacitance:
5 / 20 / 100 pF gives approximate poles at 3.521 MHz / 880.252 kHz / 176.050 kHz.
At 100 pF, the divider alone adds about 3.25° lag at 10 kHz and 6.48° at 20 kHz.
These are sensitivity values, not extracted capacitance or a new phase-margin
claim. The revised ratio and this pole must enter the next compensation model.

## LTspice cross-check and its limits

Both old and corrected dividers were run in LTspice: 64 combinations of resistor,
bias and ground/sense signs, each with two reference endpoints, giving **128
measurements per circuit**. The linear equilibrium servo deliberately represents
only the feedback equation. Results agree with the analytic finite-gain solution
within 0.42 µV. No simulation errors, failed measurements or tool observations
were returned.

**The old divider also produces numerically plausible voltages in this servo.**
That does not validate it: the servo has no pin-strapping/mode recognition. The
datasheet impedance check is therefore a separate required gate. This study is
not a TI controller model and does not validate startup, switching, bias
sequencing, current sharing, stability or the 100 µs CPL response.

- [Corrected LTspice deck](../../analysis/step12/spice/proposed_feedback.cir),
  [baseline deck](../../analysis/step12/spice/old_feedback.cir).
- [Calculation and assumptions](../../analysis/step12/results/feedback_analysis.json),
  [SPICE reconciliation](../../analysis/step12/results/feedback_verification.json),
  [corner register](../../analysis/step12/results/proposed_static_corners.csv).

## Bias decision: no shortcut applied

The actual netlist still feeds controller VIN from VIN_PROTECTED and VCCX from
the raw-powered AUX5 regulator. The external-bias sequencing defect remains.
Three conservative gate-bias screens were evaluated before any bias rewiring:

| Candidate | Screened high-side gate voltage | Disposition |
|---|---:|---|
| Existing external VCCX path | 4.327 V | Margin remains unqualified |
| Ground VCCX and use internal VCC | 4.085 V | Does not clear this screen |
| Feed bootstrap directly from existing AUX5 | 4.447 V | Does not clear this screen |

These combine the documented 4.7 V internal-regulator minimum where applicable
with **assumed** diode, switch, driver, ripple, charge and transient allowances.
They are not predictions of measured gate voltage. The 4.5 V criterion is the
selected high-side MOSFET's RDS(on) characterization voltage, not its turn-on
threshold. Falling below it means the existing resistance/loss bound cannot be
used unchanged; it does not prove that the MOSFET will not switch.

Raising AUX5 while it still feeds VCCX is also constrained by the recommended
external-bias limit. A higher absolute-maximum rating is not an operating target.
No bias circuit or ground-domain connection was changed. The next subsystem
should separate housekeeping availability from tracked gate-bias shutdown and
evaluate hardware bus-UV inhibit, VCCX discharge and controller VIN holdup
together. See [readiness register](../../analysis/step12/results/electrical_readiness.json).

## Verification and next gate

Run the current complete gate from the repository root on the Mac:

```sh
/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node analysis/step12/verify.mjs
```

The functional checker now checks the actual exported divider values, its four
pin/net connections, the Thévenin condition and nominal output target. This also
protects the older layout-verifier entry point from reintroducing the old
divider. Full-board and cell checks now verify component **values** against the
exported schematic, in addition to footprint/pad/net checks.

Final verification records zero ERC findings, zero native DRC/open/parity
findings, zero off-45° segments or small-gap findings, 283 / 55 component-value
checks, and unchanged copper geometry. All 38 full-board and 10 cell direct
power-pour tests pass. The 361 functional pin/net checks and six shunt-series
tests pass. The [functional record](../../analysis/step6/results/functional_connectivity.json) contains the actual exported-value divider guard. See [verification manifest](../../analysis/step12/results/verification.json).

Next: design the tracked bias/interlock subsystem against explicit timing and
energy bounds, resolve local/shared control grounds within the new budget, then
extract drive loops and revise the controller/CPL model. Input protection,
thermal/current/density and independent-source qualification remain open.
**Fabrication, assembly and energizing release remain HOLD.**

Primary references: [TI LM5143A-Q1 datasheet, sections 8.5, 9.3.2 and 9.3.9](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf),
[TI CSD18540Q5B electrical characteristics](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf),
[TI's LM5143QRHARQ1 ordering-page mapping](https://www.ti.com/product/LM5143A-Q1/part-details/LM5143QRHARQ1).
