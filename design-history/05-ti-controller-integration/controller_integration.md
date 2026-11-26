# Six-phase controller integration and conditional worst-case review

Revision 0.5 draft, 2026-11-24. Requirements remain revision 0.7. **Development checkpoint; not for fabrication, assembly or energizing.** The selected six-phase, 125 kHz stage is retained. Its control, auxiliary bias and clock circuits now exist as four connected KiCad sheets with 196 electrical components. Component values were screened analytically before creating this draft; unsuccessful screens remain explicit and the compensation values are provisional.

Open [the schematic PDF](../kicad/integrated_six_phase/buck_integrated.pdf) or [the native project](../kicad/integrated_six_phase/buck_integrated.kicad_pro). The earlier 90-component power-stage draft is preserved separately.

**Correction in step 6:** the 11 ms soft-start estimate below incorrectly summed six charging sources. Only primary SS1 charges the common capacitor in this configuration; the corrected nominal is 62.9 ms. See [the current layout review and WCA](../06-ti-board-layout/layout_review.md). Historical results below are retained for traceability.

## Implemented circuit

Three TI LM5143A-Q1 dual controllers form the preferred implementation (MPN LM5143QRHARQ1). The primary has MODE tied to VDDA, FB2 grounded, and FB1 connected to the output divider. Both secondaries have MODE, FB1 and FB2 tied to their own VDDA. The five secondary error amplifiers are disabled; all six COMP and SS pins share common networks. External clocks at 0/60/120 degrees provide intended phase pairs 0/180, 60/240 and 120/300 degrees. SYNCOUT pins are intentionally unused. Each RT resistor is provisionally 178 kohm; RT also affects slope compensation and needs corner verification with synchronization.

HO/HOL and LO/LOL now have separate turn-on/turn-off resistor paths: 1 ohm turn-on and 0.47 ohm turn-off per FET. These values require switching-waveform, shoot-through and ringing verification. Current feedback uses each series 0.6 milliohm shunt pair with a provisional 10 ohm/1 nF differential filter. Pin-to-pad/land-pattern audits are outstanding.

The auxiliary LMR36506RFRPER adjustable FPWM regulator supplies a nominal 5.15 V rail; TPS7A2033PDBVR supplies logic at 3.3 V. Do not connect the 6.25 V output to VCCX: recommended VCC/VCCX/VDDA maximum is 5.25 V. VIN_RAW and VIN_PROTECTED are separate external prototype power boundaries; the missing main isolator does not exist as an implicit connection between them. The LMR's VCC pin only supplies its own decoupler.

A 6 MHz oscillator, divide-by-eight HC393 counter and three-stage Johnson counter generate the clocks. A TPS3808 supervisor holds reset; two flip-flops synchronize reset release. A started flag and external RUN/FAULT permits gate ENABLE6. Both permits default low. **The started flag detects an initial clock edge, not subsequent clock loss.** No autonomous fault latch, continuous clock watchdog or system retry circuit is implemented. The bench supply's specified retries are external behavior, not a substitute for converter fault isolation.

## Conditional worst-case calculations

[Executable inputs and results](README.md) distinguish manufacturer limits from assumptions. These are incomplete worst-case calculations, not a qualification claim.

| Screen | Result | Consequence |
|---|---|---|
| Placed compensation, 15 kohm / 22 nF / 470 pF, no feedforward capacitor; 256 corners | Minimum phase margin 58.69 degrees; crossover 1.536–9.787 kHz | Stable in the assumed aggregate model; fails the 2.5 kHz minimum screening goal |
| First-order Pade delay closed-loop poles | Maximum real part −3456.6 /s | Conditional stability only; sampled-data and actual IC behavior remain unverified |
| 64 nonlinear CPL transient proxies, additional 1.5% static-error reserve | All 64 miss 100 us settling; approximately 483–664 us after the sampled actual-power endpoint | Compensation is not an accepted design |
| Raw sampled output extrema across those proxies | 6.06586–6.42913 V | Inside the raw ±3% band, but all cases fail the transient error budget when the additional 1.5% static reserve is included |
| Auxiliary DC rail with specified reference limits and conditional divider/leakage envelope | 5.06246–5.21194 V; upper value 5.23194 V with assumed +20 mV transient | Below 5.25 V only under those assumptions; startup/load-release overshoot remains unqualified |
| Auxiliary load / ripple / peak | 0.21324 A allowance versus 0.25 A design load; 0.31667 A ripple; 0.40834 A inductor peak | Select and qualify 47 uH, Isat >=1 A; no exact inductor selected |
| Bootstrap, 4.7 uF nominal / >=2 uF effective target | Assumed 50 nC charge gives 25 mV droop | Actual biased capacitance and charge must be bounded |
| Minimum HS gate bias with assumed diode Vf=0.30 V | 4.52746 V, only 27.46 mV above 4.5 V | Does not establish hot Rds or loss compliance |
| Same calculation with Vf=0.45 V | 4.37746 V | Fails 4.5 V gate-drive assumption; diode cold pulse behavior is a release blocker |
| Common SS=2.2 uF | 11 ms nominal; assumed current/cap corners 7.65–15.53 ms | Startup with CPL requires a defined load UVLO/handshake and actual-controller verification |
| Reset CT=10 nF | 57.64 ms typical | Not a guaranteed min/max delay; complete supervisor tolerance/timing analysis remains |
| ENABLE6 pulldown=4.7 kohm | 0.3948 V for assumed six times 14 uA source current | Complete thresholds, leakage, sequencing and back-power analysis remains |

The auxiliary divider envelope includes 0.01% initial tolerance, an assumed 0.02% thermal contribution and 0.04% aging allowance per resistor. Aging is not a guaranteed bound for an approved resistor; resistor selections remain open. Gate-bias calculations assume 120 mV VCC switch drop, 20 mV bias transient, 20 mV VCC ripple and 50 mV driver drop. These are explicit screening assumptions requiring evidence.

The linear model uses output C=80/120 mF, ESR=100/600 microohm, load=200/2000 W, gm=1.02/1.38 mS, current-sense gain=11.25/12.6, sense resistance ±3%, inner pole=12.5/25 kHz and delay=2/6 us. The gm upper bound, inner pole and delay are assumptions. Compensation R/C tolerances, switching ripple, bias dynamics and parasitics are absent. The CPL output impedance is `(1+s*C*ESR)/(s*C*(1−P*ESR/V²)−P/V²)`, including negative incremental load resistance. Exploratory compensation grids found no all-criteria pass; their feedforward networks were not placed.

The nonlinear proxy uses a current-programming gain anchored to nominal sense gain/resistance, two assumed actuator lags, a 100 ns CPL tracking model, actual-current slew limiting at 3.5 A/us and an assumed −60 to 720 A aggregate current clamp. It runs isolated 1.2 ms events with 1 us sampling, not repeated 1 s ramps or real startup. The sampled actual-power endpoint is defined as power remaining within 0.1% of the final target after the commanded ramp. Both commanded-end and actual-end settling are saved. No between-sample extrema guarantee is made. The additional static reserve leaves 31.25 mV dynamic settling allowance and 93.75 mV dynamic ramp allowance.

Previous conditional half-load efficiency remains 95.487%, below 96%; that earlier power-stage loss baseline is not an updated complete loss estimate for this new bias/gate circuit. Previous current-limit and hot-inductor assumptions also remain open. See [step 4](../04-six-phase-selection/selected_design.md).

## Verification and model limits

KiCad 10.0.3 exports all four native sheets, the PDF and actual XML netlist. Current ERC reports zero errors and zero warnings. Five PWR_FLAG symbols declare intended source/return availability (VIN_RAW, VIN_PROTECTED, post-inductor AUX5, PGND and AGND). They are not physical parts and do not prove supply qualification or the missing isolator. AGND joins PGND through one zero-ohm Kelvin-star placeholder; the physical return layout is not designed.

The exported-netlist checker passes 357 functional pin/net assertions, six shunt-series checks, the Johnson-counter period/50% duty/phase sequence, reset behavior and enable truth table. Logic simulation follows actual exported flip-flop pin nets. It does not cover propagation delay, metastability, startup rail ramps, oscillator tolerance, HC393 ripple-counter edge behavior or clock fanout loading. All four PDF pages were visually inspected for readable pins, labels and page boundaries. Every footprint remains unassigned.

The official model archive SNVMBN0 contains an encrypted PSpice model for the older LM5143-Q1. It is not a validated LM5143A-Q1 LTspice model. Its metadata and SHA-256 hashes are recorded in `design-history/05-ti-controller-integration/results/ti_model_availability.json`; the vendor model is not redistributed. No TI controller-model run is claimed. Previous LTC3890 vendor-macro runs remain functional studies of a different controller and cannot validate this implementation.

## Next engineering work

1. Establish an executable TI controller model or independently identify/validate its inner current loop, COMP gain/limits and sampled-data behavior. Rework compensation against the actual plant, including R/C tolerances and the static-error allocation; repeat CPL up/down, startup and source-coupled corners.
2. Resolve the bias/bootstrap margin with guaranteed cold-pulse diode, effective capacitance and driver-drop bounds; validate auxiliary overshoot and load steps. Recalculate complete hot losses.
3. Implement autonomous clock-loss/fault shutdown, input isolation/clamping, input/output bulk banks and terminal interfaces. Bound bench/cable stored energy and verify high-side-short protection independently of the bench delay.
4. Select exact parts and independent-manufacturer variants for every BOM line, then audit symbols against physical pads. The working CSV and sourcing register are not procurement BOMs.
5. Close thermal, current-path, density and efficiency gates before PCB placement/routing and manufacturing exports. No routed board, Gerbers, drill files or assembler package is released by this iteration.

## Primary references

- [TI LM5143A-Q1 data sheet](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf): multiphase configuration, physical pins, bias ranges, feedback/current-sense and driver behavior.
- [TI LMR36506 data sheet](https://www.ti.com/lit/ds/symlink/lmr36506.pdf): adjustable FPWM ordering, pin map, feedback limits and frequency bounds.
- [TI TPS7A20 data sheet](https://www.ti.com/lit/ds/symlink/tps7a20.pdf): logic regulator pin map, capacitance and regulation.
- [TI TPS3808 data sheet](https://www.ti.com/lit/ds/symlink/tps3808.pdf): supervisor pin map, threshold and CT delay equation.
- [TI SN74HC393](https://www.ti.com/lit/ds/symlink/sn74hc393.pdf), [SN74LVC74A](https://www.ti.com/lit/ds/symlink/sn74lvc74a.pdf), [SN74LVC1G04](https://www.ti.com/lit/ds/symlink/sn74lvc1g04.pdf), [SN74HC11](https://www.ti.com/lit/ds/symlink/sn74hc11.pdf): logic pins and functions. Hardware timing qualification remains open.
- [TI older LM5143-Q1 model archive](https://www.ti.com/lit/zip/snvmbn0): availability/format investigation only.
