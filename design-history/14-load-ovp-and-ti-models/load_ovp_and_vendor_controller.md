# Load OVP interface and manufacturer-controller transient requirement

November 24, 2026. Requirements revision 0.9. **Release HOLD.** The load interface
now has a defined nominal fault sequence and one withstand point. The requested
manufacturer-controller transient run is not yet satisfied.

## User-defined load behavior

| Item | Current definition | Remaining bound |
|---|---|---|
| OVP assertion | Rising voltage above 7 V | Threshold tolerance, temperature/lifetime drift |
| Trigger to interruption | Approximately 1 µs | Guaranteed maximum delay and interruption waveform |
| Post-trip service | Complete power interruption is allowed | Physical input isolation, input capacitance, off-state leakage |
| OVP-circuit withstand | 8 V for 1 second | Full voltage/time SOA; no rating above 8 V is inferred |
| Restart | Automatic when voltage falls below 6.25 V | Threshold tolerance, restart delay/ramp and inrush |

The analysis sets the commanded load current to zero after the trip. It does
not introduce a voltage clamp or assume that all load-side capacitance physically
disconnects. The supplied 8 V/1 s point applies to the load's OVP circuit, not
automatically to every connected device. The bench-supply retry/latch policy is
separate from the load's automatic OVP reset.

**Reset coordination matters:** the present nominal converter setpoint is
6.252 V, and its allowed settled range extends to 6.375 V. Returning to normal
regulation therefore does not guarantee a falling crossing below the load's
6.25 V reset threshold. Fault recovery must deliberately establish that crossing
with margin before re-enabling normal delivery. It must also avoid repeated
load reconnection into a persistent converter fault. No reset sequence is
established merely by the load being capable of automatic reset.

`design-history/14-load-ovp-and-ti-models/spice/load_ovp.inc` is an **authored load model**, not a controller
macro. It uses hysteretic state memory plus a matched transmission-line delay.
Numerical state transitions add roughly 1 ns; restart is immediate in the model.
The separate normal-load slew model limits commanded current to 3.5 A/µs, with
an explicitly assumed 100 ns tracker, while OVP interruption bypasses the normal
slew limit. Its restart ramp is an analysis assumption, not a load specification.

The isolated load smoke test completes in LTspice without warnings or observations:
trip-to-interruption is 1.001818 µs, current stays zero at 6.5 V after a trip,
and resumes below 6.25 V. Thus nominal hysteresis and delayed shutdown are
implemented; the test is not a guarantee of real hardware thresholds or delay.

The separate slew-limited load smoke test reaches 32 A / 288 A / 32 A for the
200 W / 1800 W / 200 W sequence at 6.25 V, turns off on OVP and resumes after
reset. Full-fidelity waveform samples give normal ramp slopes within about
0.000062 A/µs of the imposed ±3.5 A/µs limit on a 100 ns comparison grid. That
small discrepancy is within the declared single-precision/solver tolerance.
This verifies the nominal authored load module, not physical load or controller
performance. Saved measurements are tied to source-deck/module SHA-256 hashes.

## Updated local-energy fault screen

The earlier 54-case HS-short study left a 200 W CPL drawing power through the
fault. Updating that study to the new load OVP increases the largest peak from
7.3871 to **7.4224 V**: the load stops absorbing energy after its trip. Eleven
of the 54 cases activate OVP. All 54 remain below 8 V in this isolated screen.
The load current is verified zero at the end of every tripped case.

The study still disconnects the external source at fault inception, includes
only the local input bank and one 1.2 µH failed phase with zero initial current,
and omits other-phase energy. Capacitance, impedance and a generic diode remain
conditional assumptions. The time-domain window is 1 ms. This is **not** a
full-system 8 V/1 s demonstration, an input-isolator SOA result or a controller
transient validation. Ongoing source drive can invalidate its voltage bound.

A separate 54-case hypothesis adds a 22 Ω output bleed resistor: its largest
peak is 7.4216 V, essentially unchanged. A bleeder is therefore not a substitute
for stopping fault energy. Its purpose would be controlled discharge **after
complete source isolation**. With a 155.52 mF maximum output-bank assumption and
a +5% resistor corner, an ideal 22 Ω discharge takes 0.88685 s from 8 V to 6.25 V.
Worst initial dissipation is 3.062 W at the -5% corner; normal continuous loss
at 6.25 V can reach 1.869 W. A 5 W rating is only a selection target: no exact
part, installed thermal limit, additional load capacitance or tolerance/life
qualification has been approved. **No bleeder has been placed in KiCad.**

That discharge deadline is a conservative engineering target for review, not a
new user-imposed requirement to reach 6.25 V within one second. The supplied
withstand point is not extrapolated to indefinite survival at other voltages.
Existing feedback-divider loading alone is very weak: the same ideal RC estimate
using 104.2 kΩ is about 4000 s. It cannot be credited as a fast discharge circuit.

## Manufacturer-model investigation

The fitted controller remains **LM5143A-Q1**, ordering code LM5143QRHARQ1.
The public exact-part page inspected lists no downloadable transient model.
That does not establish that TI cannot supply one privately.

TI's public **LM5143** archive SNVMCA3 contains `LM5143_TRANS`, version Final 1.00
dated March 2, 2022, declared for PSpice 17.4. It is encrypted with Cadence markers.
It is a family reference, **not an approved exact-part LM5143A-Q1 model**. The
older LM5143-Q1 archive investigated previously is also encrypted.

The new fetch helper downloads the unmodified vendor archive, verifies pinned
archive/model hashes and keeps the library/signature locally outside Git. It
does not decrypt or translate the model. The recorded library SHA-256 is
`8ad6f77144e37653273995eec9abaef30c5a37ff2dd61b34611b2f9c98a63acf`.

A real LTspice compatibility attempt using that library failed on the encrypted
body and `$CDNENCFINISH`; it generated no raw/controller waveform. The authored
netlist passed static lint, illustrating that lint alone is not model/simulator
compatibility. This is a parser/encryption failure, not a numerical convergence
failure, and increasing runtime or replacing MOSFETs cannot solve it.

Important limitations stated in the model header:

- Operating/shutdown currents and temperature dependence are not modeled.
- Internal ground pins are tied to 0 V, preventing physical ground-offset validation.
- External-clock synchronization appears in the modeled list, while a separate
  note lists Sync as unmodeled. Coverage requires TI clarification and actual
  six-phase edge checks; do not assume correct interleaving.
- Model parameter `MODE` controls startup versus accelerated initialization.
  It is distinct from the physical MODE strap pin.

Even a successful vendor simulation therefore would not close the VIN/VCCX
sequencing, shutdown-current holdup, physical ground or hot worst-case gates.
Those still need independent datasheet calculations and hardware qualification.

## Prepared transient testbenches

Eight `family_reference_*.cir` decks invoke **three actual TI macro instances**;
there is no authored replacement for the controller. The 123 macro-port mappings
are traced to the actual exported schematic pins. The benches retain 124 actual
passives including compensation, current filters, sense straps, gate resistors,
soft start and decoupling. MOSFETs become finite-Ron ideal switches with generic
body diodes and lumped gate capacitance; bulk banks are lumped for speed.

The cases cover nominal startup; rising/falling CPL ramps at minimum, nominal
and maximum input; and an optional longer 1-second-spaced alternating sequence.
They use nominal OVP hysteresis and a current-slew-limited load. Bias, clocks and
enable are ideal study sources. Load startup after 80 ms and its engagement ramp
are explicit assumptions; they are not startup qualification of the physical load.

These are **unexecuted PSpice family-reference benches**, not validated PSpice
projects or completed controller results. No simulator syntax/electrical behavior
inside the encrypted macro has been translated or replaced. The LTspice load/fault
runs above cannot be used as results for these controller decks.

To complete the user's manufacturer-controller requirement, obtain an exact-part
model or TI-approved equivalence/coverage confirmation, and execute it in a
compatible simulator. Begin with TI's own reference example, then check startup,
all six phase clocks/currents, model initialization and the actual load slew.
Finally measure the voltage envelope and settling after the **actual** ramp end
with the 1.7% static-error reserve, across relevant component/source/load corners.
Do not use accelerated initial conditions as evidence of a successful startup.

## Files and reproduction

- `design-history/14-load-ovp-and-ti-models/fetch_ti_reference.py`: local vendor fetch/hash/provenance.
- `design-history/14-load-ovp-and-ti-models/build_vendor_bench.py`: generated decks and 123-pin register.
- `design-history/14-load-ovp-and-ti-models/results/ti_model_compatibility.json`: actual parser failure.
- `design-history/14-load-ovp-and-ti-models/results/load_ovp_smoke.json`: executed nominal load test.
- `design-history/14-load-ovp-and-ti-models/results/load_fault_cases.csv`: 108 measured local-energy cases.
- `design-history/14-load-ovp-and-ti-models/results/verification.json`: limits and explicit unsatisfied
  manufacturer-controller requirement.

Run `record_load_interface.py`, fetch the vendor reference, and run
`build_vendor_bench.py` from the repository root. PSpice reference decks must be
launched with `design-history/14-load-ovp-and-ti-models/spice` as the working directory so their relative
library/module paths resolve. `check_results.py` reconciles saved load/fault
measurements and verifies that the PCB hash is unchanged. The full manufacturing
release gate stays HOLD.

Primary sources: [TI LM5143A-Q1 product page](https://www.ti.com/product/LM5143A-Q1),
[TI LM5143 product/model page](https://www.ti.com/product/LM5143),
[TI SNVMCA3 download](https://www.ti.com/lit/zip/snvmca3),
[TI LM5143-Q1 product/model page](https://www.ti.com/product/LM5143-Q1).
