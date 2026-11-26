# Constant-power control model and conditional worst-case analysis

Status: first aggregate-model study complete; schematic-placement gate remains HOLD. Requirements revision 0.7. Read alongside [power-stage optimization](power_stage_optimization.md). The model identifies implementable performance targets and failures; it is not an LTC3855 or LM5143A-Q1 simulation.

## Decision and results

The eight-phase, 300 kHz/phase, 1.3 µH study uses a **100 mF nominal effective output bank** (80–120 mF envelope), PI compensation, feedback lead and compensator roll-off. This capacitance is a proposed performance envelope, not a selected bank. The power-stage loss screen still fails efficiency. The present ±1.2% static-error allocation also fails settling at some corners.

| Check | Result | Interpretation |
|---|---|---|
| Linear CPL grid | 729/729 closed-loop pole sets stable | Conditional on the assumed actuator and component envelopes |
| Minimum descending phase margin | 46.08° | Pole checks are also required because the plant has an open-loop RHP pole |
| Nominal crossover / margin at 1800 W | 6.856 kHz / 86.23° | Assumed aggregate loop, not a measured controller loop |
| Highest crossover | 26.577 kHz | Below 27 kHz = minimum assumed switching frequency / 10; this is a screening rule |
| Nonlinear transient grid | 128/128 within ±3%, including reserved voltage error | Both directions, ideal and slew-limited CPL models |
| Settling with ±1.2% static allocation | **11/128 fail 100 µs** | Maximum sampled 125.97 µs; refined worst case 125.87 µs |
| Largest absolute voltage error, reserve included | 163.13 mV | 24.37 mV remaining inside ±187.5 mV |
| Continuous one-second-spaced profile | Three ramps over 2.002 s, both load models | Nominal state recovers between ramps; no thermal or supply dynamics |
| Conditional ±1.0% static allocation | 64/64 ideal-CPL corners pass; slow limited-CPL checks also pass | Requires a newly qualified accuracy budget; the original failures remain failures |
| Independent SPICE result | **Nominal averaged transients verified** | LTspice and Python extrema agree within 1 µV; device/controller verification remains open |

Nominal ideal-CPL ramp results are 6.191434 V minimum on ramp-up and 6.307956 V maximum on ramp-down. The 15 mV reserve is additional to these averaged voltages. Both are already inside the reserved ±2% band after their ramps, so their reported post-ramp settling time is zero; this does not mean zero voltage deviation or instantaneous recovery to 6.25 V.

![Averaged-model transient results](plots/control_transients.png)

## Visual LTspice schematics

Open [aggregate_up.asc](spice/aggregate_up.asc) or [aggregate_down.asc](spice/aggregate_down.asc) for the connected graphical testbenches. Both have 23 components, annotated model sections and the same equations as the validated decks. LTspice GUI-generated exports reproduce the original deck measurements exactly at reported precision. See the [schematic guide](spice/README.md).

## Equations, assumptions and compensation

For a constant power P at operating voltage V, incremental load conductance is negative: `δIload = −g δV`, where `g=P/V²`. Its incremental resistance at 2 kW and 6.25 V is **−19.531 mΩ**. With an ideal capacitor C and series ESR R, the current-to-output-voltage transfer function is

`Z(s) = (1 + s R C) / [C s (1 − R g) − g]`.

The denominator has one right-half-plane pole for the studied positive-power load. Therefore a conventional phase-margin number alone is insufficient evidence of closed-loop stability. The code also evaluates all closed-loop state-matrix eigenvalues and scans nominal gain stability boundaries.

The assumed normalized aggregate current actuator is

`Hi(s) = ωi / [(s + ωi)(1 + s τ)]`.

Nominal inner bandwidth is 25 kHz, varied from 15 to 40 kHz. Nominal lag is 2 µs, varied from 0.5 to 4 µs. The lag is a **first-order approximation**, not an exact transport delay, PWM sampling model or bench-supply shutdown delay. These ranges are engineering hypotheses to qualify in the controller-specific design.

The aggregate voltage controller is

`K(s) = (Kp + Ki/s) (1+s/ωz) / [(1+s/ωp)(1+s/ωh)]`,

with Kp = 2500 A/V, Ki = 30×10⁶ A/(V·s), feedback zero 2 kHz, lead pole 20.833 kHz and compensator pole 2.5 kHz. Gains refer to **total commanded inductor current per output-voltage error**. They are not COMP resistor/capacitor values. Conversion requires each controller's transconductance, sense gain, reference scaling, slope compensation, current-loop dynamics and multiphase sharing topology. A 0.6 V feedback divider motivates the 6.25/0.6 lead ratio; it does not establish a completed analog circuit.

The first PI-only reference model had about 69.6° nominal margin but only 28.7° at a low-ESR, slow-actuator corner. A subsequent lead-only trial looked stable and fast, but its maximum crossover reached approximately **134 kHz** at high ESR. That trial exceeds a credible averaged-model bandwidth for the switching study and is superseded. Its results remain in `results/iteration_unbounded_lead.json`. Compensator roll-off fixes that bandwidth problem; a 40 mF roll-off trial then missed nominal settling (about 228 µs). The final 100 mF study reduces the remaining issue to accuracy-dependent corner settling. The unconstrained and final models are not interchangeable.

![Analytic-model loop response](plots/control_bode.png)

## Nonlinear circuit model and load definition

States are total inductor current, ideal capacitor voltage, PI integral, actuator lag, feedback lead filter and compensator filter. The rate-limited load adds its own current state. For ideal CPL, the high-voltage algebraic solution is evaluated exactly:

`Vout = [Vc + R I + sqrt((Vc+R I)² − 4 R P)] / 2`.

No hidden voltage floor regularizes the CPL. Collapse or leaving the operating band raises an error. The model therefore does not cover startup, UVLO, short circuit or recovery from collapse.

The actuator includes a provisional 0–420 A total command limit, conditional integrator anti-windup, a nonnegative aggregate current constraint, and the physical average-inductor slew bounds associated with duty 0–0.95 and L/N. Phase conduction resistance is assumed 4 mΩ. Current sharing, reverse phase currents, minimum pulses and individual cycle-by-cycle protection are not modeled. Thirty-two transient cases reach a command saturation boundary; none reaches the modeled duty-slew boundary. Saturated cases are evaluated nonlinearly, not certified by linear margin figures.

The commanded power ramp is 21.875 W/µs from 200 to 1800 W, lasting 73.143 µs. This reproduces 3.5 A/µs only at an unchanged 6.25 V. For a CPL,

`dI/dt = (1/V)dP/dt − (P/V²)dV/dt`.

Consequently the ideal-CPL nominal ramp-up reaches about **3.565 A/µs**, exceeding the original limit. It is a separate stress case, not a compliant definition of the specified current slew. The second model tracks P/V with an assumed 0.25 µs time constant and clips actual current derivative to ±3.5 A/µs. Its power departs from the ideal PWL command while limiting. Nominal finite-difference slew is 3.500000 A/µs; refinement changes this only at numerical precision. Neither model establishes the bandwidth or startup behavior of the real electronic load.

For ideal CPL, settling is measured from command-ramp completion. For the rate-limited model, the proposed measurement reference is the later of command completion and reaching within 0.1% of the 1600 W commanded span. That finite-bandwidth endpoint definition is explicitly provisional. The clock definition must be matched by the bench test. The requirement itself remains 100 µs.

## Worst-case envelope and failures

The 729-point linear grid combines C = 80/100/120 mF; ESR = 100/250/600 µΩ; inner bandwidth = 15/25/40 kHz; lag = 0.5/2/4 µs; static setpoint = 6.175/6.25/6.325 V; and power = 200/1800/2000 W. It includes the 2 kW operating point even though specified ramps end at 1800 W.

The 128 transient cases use the endpoints of C, ESR, actuator bandwidth, lag and setpoint, both ramp directions and both load models. Input is held at 20.925 V, with L = 1.56 µH per phase for the conservative positive-slew bound. For this aggregate model the most restrictive positive duty slew occurs at minimum input; the negative slew bound is independent of input voltage. Frequency ripple is excluded and allocated to the reserve. No hot/cold capacitor data has yet established these parameter envelopes over −10 to +40°C.

A **15 mV peak reserve** is added to absolute averaged error for switching ripple, ESL and measurement allowance. This is an allocation to prove with the bank and layout, not a simulated property. ±3% acceptance is `max|Vout−6.25| + 15 mV ≤187.5 mV`. Settling requires the same reserved signal to enter and remain within 125 mV through the rest of the simulated window.

The largest voltage-error corner is ramp-up, 80 mF, 100 µΩ, 15 kHz actuator, 4 µs lag and 6.175 V setpoint: Vmin = 6.101872 V. Adding the reserve gives 163.128 mV absolute error. This is not the slowest-settling corner.

The slowest-settling corner is ramp-down, 120 mF, 100 µΩ, 15 kHz actuator, 4 µs lag and 6.325 V setpoint. It peaks at about 6.387158 V; with the reserve its absolute error is 152.158 mV. It settles in approximately **125.9 µs**, so fails the 100 µs requirement. The failure remains after time-step refinement.

The ±1.0% static-accuracy sensitivity uses 6.1875–6.3125 V with the same component and actuator envelope. All 64 ideal-CPL endpoint cases pass the voltage and settling tests; worst sampled settling is **78.98 µs**. The slow rate-limited upward/downward checks also pass (65.48/78.48 µs). This is a **conditional improvement target**, not permission to reduce the existing ±1.2% corner envelope silently. It requires full-temperature reference accuracy, divider errors, sensing offsets, ground gradients and line/load regulation to fit inside ±62.5 mV. Retuning or a stronger controller implementation remains another option.

Maximum modeled aggregate inductor current is 355.193 A. Combining it conservatively with +10% phase imbalance and worst transient-voltage ripple gives approximately **60.836 A phase peak**, exceeding the steady-load screen's 56.820 A. This combination is a bound across model corners, not a simulated individual phase. The candidate 1.3 µH inductor's 65 A typical 25°C saturation figure is insufficient hot/OCP evidence. With a hypothetical 0.5 mΩ shunt, the LTC3855's lowest 25–35 mV threshold range corresponds to 50–70 A before other effects: it can trip below the computed peak at one end and exceed the typical saturation figure at the other. A safe current-limit and saturation window is not established. The provisional 420 A aggregate command ceiling is not a hardware protection design.

## Input bus interaction

Output-loop tests assume a stiff input. A separate, deliberately simple sensitivity screen uses an ideal source, series cable R/L, ideal input C and a constant-input-power sink. For input conductance magnitude `g = Pin/Vin²`, its characteristic equation is

`L C s² + (R C − L g)s + (1 − R g) = 0`.

Positive damping requires `R C > L g`, and the constant term requires `R g < 1`. At 20.925 V and Pin = 2000/0.91 W the incremental input resistance is approximately −0.199 Ω.

Hypothetical loop R = 0.2/1/5 mΩ, L = 0.25/1/2 µH, Cin = 2/10/20 mF and three input voltages produce **28 unstable cases out of 81**. These are sensitivity ranges, **not inferred properties of the 12-inch cable**. ESR, PSU control impedance and the converter's frequency-dependent input behavior are omitted. The calculation demonstrates why the actual source/cable/input-bank damping must be established; it does not predict that this bench supply will oscillate. Neither 150 A current limit nor 3 kW power rating proves dynamic stability. Shutdown after 10 µs, retries, precharge and capacitor discharge still require separate models.

## Verification and reproducibility

- Closed-loop state matrices agree with finite differences of the nonlinear unsaturated equations to approximately 1.5×10⁻⁷ scaled error. All eigenvalues are checked, rather than inferring CPL stability from phase margin alone.
- Peak-error and worst-settling time-step refinements retain the same pass/fail conclusions. Settling timestamps have sampling resolution; sub-microsecond numerical precision is not hardware timing accuracy.
- Continuous-state Radau simulations span three ramps starting one second apart. Comparing the initial ramp to independently integrated RK45 gives less than 6 µV maximum difference, including the rate-limited model. This cross-check is within the same mathematical model.
- Twenty-four selected loss-accounting cases sum consistently with nonnegative terms. This verifies bookkeeping, not the validity of assumed losses.
- After correcting the connector allowed paths and restarting ChatGPT, the RC smoke test and both nominal averaged-model transient decks passed with no reported warnings or observations. The independent check exposed unintended loading between the testbench actuator RC stages; a unity buffer corrected it. LTspice voltage extrema agree with Python within 1 µV. Results and job identifiers are in `design-history/02-power-stage-and-control-screen/results/spice_crosscheck.json`. The initial direct batch launch had failed during application startup; this does not recur through the restarted connector. **Vendor-controller, corner-SPICE and transistor switching verification remain open.**

From the repository root, install `design-history/02-power-stage-and-control-screen/requirements-model.txt` in a Python environment, then run:

```sh
python3 design-history/02-power-stage-and-control-screen/optimize.py
python3 design-history/02-power-stage-and-control-screen/tune.py
python3 design-history/02-power-stage-and-control-screen/verify.py
python3 design-history/02-power-stage-and-control-screen/cycle.py
python3 design-history/02-power-stage-and-control-screen/sensitivity.py
python3 design-history/02-power-stage-and-control-screen/diagnostics.py
```

Machine-readable outputs, corner CSVs and nominal waveforms are under `design-history/02-power-stage-and-control-screen/results/`; analytic-model figures are under `design-history/02-power-stage-and-control-screen/plots/`. Numeric pass flags apply only to their stated model envelopes. A dense grid is not a mathematical proof over every continuous parameter combination.

## Placement gate

HOLD remains appropriate. Close the efficiency gap and hot current-limit window; qualify the tighter accuracy target or retune; map and verify each real controller; establish actual input impedance and damping; select a dual-manufacturer capacitor/magnetic bank; then check loss, volume, natural-convection thermal limits and device switching. KiCad electrical placement and fabrication release remain downstream of these checks.
