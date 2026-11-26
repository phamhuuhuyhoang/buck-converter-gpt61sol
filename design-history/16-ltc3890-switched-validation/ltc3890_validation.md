# LTC3890 six-phase implementation — time-domain validation

Date 2026-11-25 (Pacific). Fabrication status is **HOLD**.

Seven LTspice runs completed. Regulation and interleaving pass the tested
cases. The adverse phase-tolerance pairing fails the sharing screen, and
the modeled cold-start source draw exceeds the bench-supply limits.

The subsequent KiCad revision implements the controller topology, the 33 nF
soft-start proposal, and fixture interfaces for precharge and bias sequencing.
[LTC3890 schematic and layout review](../kicad/ltc3890_review/README.md)

## Scope and circuit changes

The testbench uses three actual Analog Devices LTC3890 controller macros from
the official installed LTspice library, not an averaged or authored controller.
`design-history/16-ltc3890-switched-validation/results/provenance.json` pins the model hash and32-port order.
The existing TI KiCad schematic and PCB are unchanged.

All three PHASMD pins are grounded. One ideal125kHz clock drives controller1;
its CLKOUT drives controller2 and controller2 CLKOUT drives controller3. The
expected physical phase sequence is0°,180°,60°,240°,120°,300°. No independent
ideal phase clocks replace the controller-generated CLKOUT signals. Feedback,
ITH compensation and TRACK/SS are common to all six channels. The low-side
MOSFETs can conduct negative current, as required by synchronized forced
continuous operation. That behavior has not been approved for the bench source.

Controller-specific feedback is6.8125kΩ/1kΩ for a0.8V reference and6.25V target.
Shared compensation starts at15kΩ/4.7nF with100pF shunt. Shared15nF soft start
has six nominal1uA charging sources, giving approximately2ms. These are
simulation values, with resistor/capacitor procurement and routing still open.

The six1.2uH inductors,0.6mΩ sense networks and129.6mF output bank are retained
at nominal. Lumped output ESR is100uΩ. High-/low-side ideal-switch resistances
are3.3mΩ/1.6mΩ. Each phase has6.24nF high-side and36nF combined low-side gate
capacitance,1Ω/.5Ω gate resistance,100kΩ/50kΩ pull-downs,4.7uF bootstrap and
a10Ω/1nF sense filter. Generic diodes and linear gate capacitance are analysis
approximations: no loss, Miller, reverse recovery, avalanche or SOA claim follows.

## Gate-bias proposal

The conservative charge budget is58.08mA per dual controller, before internal
operating current, versus the50mA capability of each internal LDO. Merely
supplying EXTVCC does not remove this limit. The datasheet explicitly permits
an external Schottky diode from EXTVCC to INTVCC for additional current, with
EXTVCC no greater than6V and no greater than VIN.

These benches add an independent5.5V auxiliary rail,±2% corner values, with
one generic Schottky bypass per IC. The supply model has100mΩ source resistance
and100uF bulk capacitance. The physical supply target is at least0.5A; no exact
regulator/diode is selected. Local INTVCC bypass is10uF+1uF. Rail voltage,
bootstrap drive and external-diode current must be measured in the completed
simulations. Source shutdown sequencing must prevent AUX>VIN. The model does
not qualify backfeed protection, rail startup/overshoot, guaranteed diode drop,
or the regulator's physical thermal/current capability.

## Cases and acceptance

The sequence benches cover nominal22.5V and two bundled sensitivity cases:
20.925V/C−20%/L−20%/Rsense+3%/ESR150uΩ/AUX5.39V, and
24.075V/C+20%/L+20%/Rsense−3%/ESR50uΩ/AUX5.61V. Both sensitivity cases add20%
gate capacitance,4mΩ total cable-loop resistance and400nH loop inductance.
Cable parameters are assumptions because conductor gauge/routing and supply
output impedance remain unknown. These are selected corners, not an exhaustive
worst-case search. Initial runs use identical sense/L values across phases;
nominal current sharing does not establish mismatch tolerance.

The two mismatch cases use 24.075 V input, minimum bulk capacitance, and
per-phase inductance offsets of −20%, +20%, −10%, +10%, −5%, and +5%.
The existing case pairs lower inductance with lower sense resistance, which
partially offsets the difference in average current in peak-current control.
The added case reverses the sense offsets while keeping the same six inductors.
Both cases use a ±5% engineering screen on each phase mean relative to the
six-phase mean.

The low-line, maximum-storage startup case uses 22.39 nF in the macro to
emulate the earliest expected charge time of a proposed 33 nF, ±5% shared
soft-start capacitor with six fast-end TRACK/SS current sources. CPL enables
at 3.6 ms in that case, followed by the 200→2000 W ramp at 5.6 ms. The
analytical charge-current tolerance for the physical value gives a 2.99–6.60 ms
soft-start span. The fast-end emulation covers output charging demand. The
timed load enable does not cover the slow end of that span.

Startup load is a200W resistive equivalent until2.7ms; subsequent load is CPL
with100ns tracking and an actual-current slew limit of3.5A/us. The low-voltage
division floor is2V. This is an assumed load startup law, not a user-qualified
load model. Normal load OVP is not invoked or validated by these benches.
Ramps are compressed to millisecond spacing for convergence screening;
the specified1s spacing, supply fault retries and restart behavior are untested.

Acceptance screens: settled6.125–6.375V, transient6.0625–6.4375V, and return to
the settled band within100us of actual current-ramp completion. Additional
1%,1.5%,1.8% static-error reservations are reported separately. A nominal
simulation is not permitted to consume the entire±2% product budget silently.
The conservative analytical static screen is1.68164% before unmodeled routing
and other offsets; a1.8% reservation leaves only12.5mV dynamic headroom inside
the settled band. Full details are in `calculation_screen.json`.

At2kW and6.25V, expected mean phase current is53.333A. At nominal22.5V/1.2uH,
ideal ripple is30.093App and peak68.380A. The CPL incremental resistance is
−19.531mΩ. These calculations provide independent sanity checks on the traces.

## Iteration1 findings and model correction

The first completed nominal sequence regulated at6.248264V/2kW and showed the
intended six-phase clock chain. A10ms recording was also completed, but its
returned time axis was0–10ms for the requested6–16ms window. Consequently,
15–16ms scalar measurements failed. Those failures are preserved in
`results/iteration1/steady_10ms_run.json`; they are not silently treated as passes.

More importantly, an actual recorded high-side branch-current peak reached
4113.72A while inductor current was38.14A. Inspection at that exact event found
HS Vgs2.600006V and LS Vgs2.201444V: the abrupt ideal switch transition and
femtosecond displacement current are implicated, rather than concurrent
commanded low-side conduction. These peaks cannot be interpreted as physical
MOSFET currents. A single-cycle captured-gate replay did not reproduce the worst
event, so the full circuit must be rerun to validate the correction.

Iteration2 changes only the power-switch conductance transition from hysteretic
Vh=+0.1V to smooth, nonhysteretic Vh=−0.1V. This is documented LTspice switch
behavior; no mutual-exclusion logic or artificial deadtime is inserted. The
manufacturer controller remains unchanged. The14ms steady bench now saves the
entire trajectory, includes an explicit V(simtime)=time trace, and requests the
final10ms window at4–14ms. Convergence to steady state must be checked from the
first and last100-cycle means. Baseline decks/results are retained under
`spice/iteration1` and `results/iteration1` for review.

## Results

The completed nominal run used LTspice 26.0.2 and the ADI LTC3890 model.
The staged simulation deck matched the current deck by SHA-256, and LTspice
reached the requested 7 ms endpoint with all scalar measurements present.

All six transient cases pass the output-voltage and slew screens. Across
their load ramps, output voltage spans 6.2319–6.2641 V. The slowest return
to the narrower voltage band with the 1.8% static reserve takes 32.8 µs
from the end of the measured current ramp. All six cases pass the phase
timing screen.

| Nominal check | Measured result |
|---|---:|
| Output at 2 kW | 6.248264 V average, 0.569 mV peak-to-peak |
| Phase timing | 125.000 kHz, 0.92° maximum error from the intended phase angles |
| Average phase current at 2 kW | 53.293–53.414 A, 0.122% maximum deviation from the six-phase mean |
| Output during load ramps | 6.2330–6.2635 V |
| Settling after the 200→1800 W, 1800→200 W, and 200→2000 W ramps with a 1.8% static reserve | 23.1, 3.8, and 29.7 µs |
| Output peak during soft start | 6.27184 V |
| Minimum full-load gate plateau across the six phases | 5.509 V high-side, 5.239 V low-side |

Both plots use the completed nominal run. [Load-ramp waveform](results/plots/nominal_sequence/sim_1795595686_8eed1445_transient_20261125T080944_372520.html) [Six switch-node waveforms](results/plots/six_phase_timing/sim_1795595686_8eed1445_transient_20261125T080947_754024.html)

At 2 kW the modeled INTVCC rails span 5.235–5.253 V and the external
bias supply delivers 166 mA on average. The six inductor peaks reach 68.67 A
at full load and 88.06 A across the full sequence. High-side branch peaks
also track the inductor peaks in the corrected nominal run, reaching 88.08 A
over the full sequence. The initial numerical current spike is absent in these
nominal traces with the smooth switch transition.

### Ten-millisecond full-load capture

The nominal steady bench captures 10 ms, from 4 to 14 ms absolute simulation
time. The explicit simulation-time trace matches this window. Over the full
capture, the output averages 6.248264 V, spans 6.247978–6.248561 V, and supplies
320.089 A average to the 2 kW load. Phase means span 53.338–53.355 A. The
largest inductor peak is 68.682 A and the largest high-side branch peak is
68.713 A. The first and last 100-cycle windows differ by less than 0.1 µV
in mean output voltage and by less than 1 mA in every mean phase current.
[Full-window statistics](results/steady_10ms_full_window_stats.json)

### Current sharing with phase tolerances

Both combinations maintain the 6.25 V output and six-phase timing. The
reversed sense pairing exceeds the ±5% current-sharing screen even though
the output ripple remains about 3 mV peak-to-peak.

| 2 kW mismatch case | Phase means (A, in order) | Maximum deviation from mean |
|---|---|---:|
| Lower inductance paired with lower sense resistance | 52.77, 53.30, 53.26, 53.63, 52.75, 54.38 | 1.94% |
| Lower inductance paired with higher sense resistance | 48.69, 57.34, 50.61, 56.30, 51.39, 55.76 | **8.74%** |

[Adverse-pairing phase currents](results/plots/adverse_phase_sharing/sim_1795624229_a9c47bab_transient_20261125T083800_790243.html)

### Source and startup

The nominal output enters and stays in the 6.125–6.375 V band at 2.062 ms,
before the modeled CPL enables at 2.7 ms. After RUN, the input peaks at
144.9 A and the longest excursion above the 3 kW source threshold lasts
0.42 µs. The source also sees 3.72 A peak reverse current in this interval.
At initial rail energization, the ideal source drives the uncharged input bank
above 150 A continuously for 26.24 µs, exceeding the 10 µs fault delay used in
the requirements. The auxiliary source has a 23.0 A modeled initial inrush
and a 361 mA peak after RUN. A source with precharge or controlled rail ramps,
reverse-current behavior and fault shutdown needs its own startup validation.
The reported initial current follows the assumed source and capacitor impedances.

The 20.925 V, minimum-storage case passes output regulation, interleaving,
current sharing, and all three load ramps. Its assumed cable and input bank
ring at energization. The modeled source current peaks at 313 A after RUN
and remains above 150 A for 54.61 µs. The after-RUN forward and reverse
current peaks occur at 205 µs and 125 µs from time zero, when the output is
still below 0.32 V. From 0.3 ms through CPL enable, the forward peak is
112 A. This locates the large excursion in the input-bank charging interval.
[Low-line input current waveform](results/plots/low_line_startup/sim_1795622956_00ea9f99_transient_20261125T081753_240469.html)

The 24.075 V, maximum-storage case also passes its output checks. It has an
additional source-power failure after the charging ring has decayed. Output
soft start draws more than 3 kW continuously from about 1.852 to 2.118 ms,
with a 3.45 kW peak. That 265.6 µs excursion exceeds the 10 µs fault delay
even though the current remains below 150 A during this interval. The 15 nF
soft-start configuration therefore fails the source-power screen even if the
input-bank energization is handled separately.
[High-line output charging current](results/plots/high_line_output_charging/sim_1795624007_131967d5_transient_20261125T083152_810708.html)

In that same high-line case, the 200→2000 W ramp also draws over 3 kW for
27.15 µs and peaks at 3.13 kW. The specified 200↔1800 W transitions stay
below the 3 kW limit. During the 1800→200 W ramp the cable sensitivity
cases also return current to the modeled source, reaching 21.4 A at high line.

The slower-start case with maximum capacitance at 20.925 V reaches and stays
in the settled voltage band at 3.029 ms, before the 3.6 ms CPL enable. From
0.5 ms through CPL enable, source draw peaks at 112.45 A, or 2.353 kW. The
200→2000 W ramp in that case peaks at 2.939 kW. The initial input-bank ring
still exceeds the source limits. The completed run covers one timing emulation
and line condition for the proposed soft-start value.

The source screen measures contiguous excursions in the simulated branch
current, using 150 A and 3 kW at the programmed source voltage as thresholds.
The bench source stays enabled throughout these excursions. The load enables
at a scheduled time in the deck. Hardware load enable must account for the
full soft-start tolerance and verify that the output has reached the valid
load-enable voltage. LTC3890 PGOOD alone has a substantially wider voltage
window than the ±2% output band. [LTC3890 datasheet Rev D](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf)

## Remaining qualification boundaries

Even successful functional tests do not release this controller substitution.
Manufacturer model process/temperature coverage, control-loop gain/phase margin,
broader phase component distributions and controller sense offsets, actual
MOSFET drive/loss/voltage stress, fault response, source interruption/backfeed,
load OVP/restart, thermal/density, exact dual-source BOM, schematic and layout
integration remain separate gates. Ambient−10…40°C is not equivalent to a
guaranteed controller junction-temperature or magnetic saturation corner.

Primary sources: [LTC3890 datasheet Rev D](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf),
pp13(clock/phase table),19(feedback),20(soft start),21(external Schottky bypass),
22(bootstrap); [ADI model/demo listing](https://www.analog.com/en/products/ltc3890.html);
[ADI switch transition guidance](https://www.analog.com/en/resources/analog-dialogue/articles/how-to-add-a-voltage-controlled-switch.html).
