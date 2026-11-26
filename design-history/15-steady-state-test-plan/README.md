# Requested 10 ms steady-state phase-current capture

**Run attempted; failed before time integration. No waveforms or plots exist.**
The available simulator is LTspice. TI's downloaded LM5143 family-reference
model is Cadence/PSpice encrypted; LTspice rejects its encrypted body. Exact-part
coverage for the fitted LM5143A-Q1 is also unconfirmed. This is not a convergence
failure and a longer run or ideal MOSFETs cannot remove the encryption limitation.

The prepared `spice/ti_family_steady_10ms.cir` uses three actual TI macro instances
and the existing ideal-switch MOSFET stage. Defaults are nominal22.5 V input and
constant2 kW output load. The first100 ms warm up the circuit with the vendor
startup parameterMODE=0;100–110 ms is the requested10 ms saved window. A warmup
interval is not proof of steady state: output and first/last100-cycle inductor
current averages must be checked and warmup extended if needed.

Requested traces are `I(L1)`, `I(L2)`, `I(VISH1)` and `I(VISH2)`. A switch node
does not have one unique current. Here switch current means the high-side device
branch feeding SW, positive from the input into its drain, including modeled
channel and body-diode current. Zero-volt current-sense sources instrument phases
1/2 without changing their electrical connection. Their low-side paths and the
other four phases remain in the circuit.

Plot plans: full10 ms overview plus a40 µs /five-cycle detail at the end of the
window. Neither plot is fabricated from forced PWM or an authored controller.
See `results/capture_request.json` for measurements/assumptions and
`results/run_status.json` for the actual failure record.

Rebuild from the repository root with
`python3 design-history/15-steady-state-test-plan/prepare_steady_capture.py`. If the local vendor file is
missing, first use `design-history/14-load-ovp-and-ti-models/fetch_ti_reference.py`. Absolute include paths
are generated for the current checkout; regenerate after moving the project.
Vendor libraries remain ignored and are not redistributed.

Execution requires a compatible PSpice environment plus TI-confirmed family-model
coverage for the fitted controller, or a manufacturer-provided exact-part model
supported by the available simulator. No PCB/schematic change or release occurs.
