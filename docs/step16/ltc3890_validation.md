# LTC3890 six-phase implementation — time-domain validation

Date:2026-11-25 (Pacific). Status: simulation in progress; fabrication HOLD.

## Scope and circuit changes

The testbench uses three actual Analog Devices LTC3890 controller macros from
the official installed LTspice library, not an averaged or authored controller.
`analysis/step16/results/provenance.json` pins the model hash and32-port order.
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

## Results

Pending completed runs and exported-waveform measurements. Incomplete runs
and canceled parallel attempts must not be counted as passing simulations.

## Remaining qualification boundaries

Even successful functional tests do not release this controller substitution.
Manufacturer model process/temperature coverage, control-loop gain/phase margin,
unbalanced phase components/sense offsets, full parameter combinations, actual
MOSFET drive/loss/voltage stress, fault response, source interruption/backfeed,
load OVP/restart, thermal/density, exact dual-source BOM, schematic and layout
integration remain separate gates. Ambient−10…40°C is not equivalent to a
guaranteed controller junction-temperature or magnetic saturation corner.

Primary sources: [LTC3890 datasheet Rev D](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf),
pp13(clock/phase table),19(feedback),20(soft start),21(external Schottky bypass),
22(bootstrap); [ADI model/demo listing](https://www.analog.com/en/products/ltc3890.html).
