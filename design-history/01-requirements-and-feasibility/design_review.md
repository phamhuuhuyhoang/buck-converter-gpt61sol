# Pre-placement design review and worst-case circuit analysis

**Revision 0.7 — requirements rebaseline; design gate HOLD — preliminary, not production approved**

Current requirements and unresolved interfaces are in [requirements.md](../../docs/requirements.md). User clarification: ±2% applies to steady state only; the specified load ramps use an absolute ±3% band measured at board terminals. The source is a shared DC bus powered by a 3 kW / 150 A-limited bench supply through 12 in of cable, 2 kW is continuous at 40°C, and assembly shape is free to optimize. The load is now specified as constant power (200–1800 W), ramps every second, with settling to ±2% within 100 us after the ramp ends. The current-ramp calculations below are historical surrogate results and do not establish CPL stability or settling compliance. See load_transient_profile.md. The circuit assumptions below remain unverified.

## Current first-pass optimization and control results

The component-anchored sweep and aggregate CPL model are now documented in [power-stage optimization](../02-power-stage-and-control-screen/power_stage_optimization.md) and [control modeling](../02-power-stage-and-control-screen/control_modeling.md). These supersede the historical surrogate calculations below for current design decisions. No conservative loss case passes every efficiency target. With bounded compensator bandwidth, the 100 mF aggregate model passes all 128 transient-voltage cases but fails settling in 11 cases; the slowest is about 126 µs. A separate tighter-accuracy sensitivity is promising but unqualified. Nominal averaged transient SPICE cross-checks now agree with Python within 1 µV; actual controller and device-level verification remain incomplete. Placement stays HOLD.

## 1. Engineering decision

An interleaved, non-isolated synchronous buck is an appropriate architecture. An eight-phase, nominal 300 kHz/phase, 1.0 uH/phase power stage is the initial study. It is NOT yet a confirmed solution. All eight phases must be available during either load-slew direction. The initial loss envelope misses three of the four selected efficiency targets; a revised component-performance envelope still misses the light-load and half-load targets. Neither iteration is approved for electrical placement.

Both historical prescribed-current-ramp envelopes fit the clarified ±3% error allocation. The revised surrogate has about 77 mV numerical margin, but neither surrogate establishes compliance for the newly specified constant-power load or 100 us settling. Its effective capacitance, ESR, ESL, response time and DC error are **requirements to establish**, not properties demonstrated by a selected circuit. No claim of controller stability, natural-convection thermal compliance, or alternate-part compatibility follows from that result.

No physical impossibility has been established. A lower-loss optimized design with controlled phase shedding may work. The present evidence is insufficient to release it or populate an apparently finished schematic.

## 2. Requirements interpretation

The user's explicit selections are natural convection, independent manufacturers for all components, and a Titanium-like 90/94/96/91% curve at 10/20/50/100% load. The chosen curve corresponds to a published 230 V internal redundant Titanium table, used only as DC converter design targets. This is not certification of a 22.5 V DC-input product. Power factor requirements are not applied to the DC stage.

Confirmed clarifications: 2 kW continuous at 40°C; output measured at board terminals; ±2% steady-state band and ±3% transient band; shared input DC bus supplied by a 3 kW / 150 A-limited bench supply through 12 in of cable; assembly shape free to optimize. Proposed acceptance definitions still include both ramp directions, 40°C local ambient without neighboring heat sources, and full steady output tolerance in current-path sizing. See requirements.md for open items.

Installation selected by the user: open, unobstructed room air with vertical heatsink fins. Known source assumptions: bench supply, 3 kW power limit, 150 A current limit, 12 in source-to-board cable; 10 us fault shutdown with three retries at 60 s intervals, then latch until bench-supply power cycle. These define first-pass settings and a fault sequence, but not current overshoot, the physical interruption waveform or stored-energy fault pulses. Unknowns: actual bounding dimensions, altitude, allowed case and touch temperatures, load cable inductance, sense-point distance, input impedance and cable inductance, upstream current-limit tolerance and physical interruption waveform, operating lifetime, physical CPL dynamics and low-voltage behavior, ambient ramp/condensation, shock/vibration, applicable EMC standard, and whether a load-down event may return energy upstream. Nominal DC input range alone does not bound surge voltage.

## 3. Plan and evidence gates

| Gate | Required evidence | Current status |
|---|---|---|
| G0 | Requirements and interpretation recorded | Recorded; boundary details open |
| G1 | Electrical, efficiency, transient, thermal and volume feasibility with bounded inputs | HOLD: loss targets fail; thermal and response bounds unverified |
| G2 | Detailed A/B controller designs, exact parts, two manufacturers for every BOM line | Not complete |
| G3 | Switching models, loop stability, tolerances, startup, faults and thermal calculations | Not complete |
| G4 | Readable hierarchical KiCad schematic, pin/footprint audit and clean reviewed ERC | Not started electrically |
| G5 | Current paths, busbars, routed layout, extraction and clean reviewed DRC | Mechanical study only |
| G6 | Prototype load-step, efficiency, fault, environmental and EMC qualification | Not performed |
| G7 | Audited fabrication and assembly release | Held |

Sequence: close G1 -> qualify G2 manufacturer variants -> simulate and review -> draw the circuit -> route and extract -> revise calculations using extracted values -> prototype -> close manufacturing release. Preliminary board-house quotation can precede prototype qualification if explicitly marked as an engineering prototype.

## 4. Basic operating points

Vin = 22.5 × (1 ± 0.07) = **20.925–24.075 V**.

Vout = 6.25 × (1 ± 0.02) = **6.125–6.375 V**.

Iout nominal = 2000 / 6.25 = **320 A**. If 2 kW must be available at minimum output voltage, size for **326.531 A**. A constant 320 A rating would instead provide only 1960 W at the low voltage limit.

Ideal duty extremes = Vout/Vin = **0.25441–0.30466**. Actual duty must include conduction drops. Nominal duty is 0.27778. At 300 kHz, nominal on-time is 0.926 us. The minimum ideal on-time over the voltage/frequency corners is approximately 0.771 us; controller minimum-on-time is not the primary difficulty, but must be checked for both variants.

Nominal 10–90% load step = **256 A**, taking **73.143 us** at 3.5 A/us. The tolerance-expanded constant-power load step is **261.224 A**, taking **74.636 us**. Both rising and falling ramps are analyzed conservatively.

Vmax assembly = 2000/42.25 = **47.337 in³ = 775.719 cm³**. A 200 × 140 mm footprint leaves **27.704 mm maximum assembly height**, including PCB, heatsink, capacitors, terminals, mounting and enclosure protrusions. This outline is a study; the user explicitly permits shape optimization, so this form factor is not a requirement. The matching KiCad mechanical drawing reserves space but does not establish fit.

## 5. Phase design and corners

Eight phases give nominal 40 A/phase and worst-average 40.816 A/phase before imbalance. Assume +10% worst phase current: **44.898 A**. This imbalance is an assumed required bound, not a guaranteed controller specification.

L nominal = 1 uH. Tolerance ±20%, with an additional possible 30% reduction from bias/temperature: Lmin = 1 × 0.8 × 0.7 = **0.56 uH**. Lmax = **1.2 uH**. A real inductor must be qualified against its full L(I,T) curve; an Isat label often permits a substantial inductance drop and is not enough. Frequency = 300 kHz ±10%, intentionally broader than a tightly synchronized design.

Inductor ripple:

`deltaIpp = Vout (1 - Vout/Vin) / (L fs)`

The executable analysis enumerates **162** voltage, frequency, inductance and current-sharing combinations. It reports the maximum phase ripple and phase peak from each actual corner, rather than combining incompatible voltage corners. Result: **30.998 A pp ripple**, **60.000 A peak**. Design selection target should include additional protection/transient headroom; provisionally require at least 75–80 A usable peak capability at hot temperature, subject to actual current-limit spread and saturation curves. These are candidate ratings, not an established safe limit.

`Iphase_rms = sqrt(Iphase_avg² + deltaIpp²/12)`

Both MOSFET banks carry this inductor current, weighted by duty. Minimum aggregate available slew assuming all phases can be commanded fully on or off is >40 A/us in both directions. That demonstrates power-stage headroom relative to 3.5 A/us; it does **not** establish that the feedback circuit responds fast enough.

Local input-capacitor RMS stress conservatively uses:

`Icin_rms² = Iphase_avg² D(1-D) + D deltaIpp²/12`

Use the value in results.json to size local banks without relying on global cancellation. For a uniformly interleaved ideal eight-phase stage, the common-input ripple is lower; exact cancellation depends on duty, skew, imbalance and input impedance. Do not apply the single-phase ripple current equation to the entire converter and do not count ideal cancellation for local ceramic-capacitor stress. Measure local capacitor temperature and ripple on the prototype.

## 6. Static voltage-error budget

For a 0.6 V reference the ideal feedback ratio is Rt/Rb = **9.4166667**. Exact endpoint evaluation with ±0.75% reference and two independent ±0.1% resistors gives approximately **6.192–6.308 V** before additional errors. Resistor sensitivity is about ±0.181%, not simply ±0.1%. Use a precision matched network or tighter individual resistors if margin is needed.

Allocate **±1.2% = ±75 mV** total static error provisionally. About 58 mV is already consumed by the reference-plus-resistor worst corner above. The remaining ~17 mV must cover divider temperature mismatch, amplifier offset, input bias, line/load regulation, sense-ground error, resistor aging and setpoint quantization if applicable. Full temperature maxima and correlations must be checked in the actual controller data sheet; do not double count drift if already included in a reference maximum. This 1.2% allocation is not a proven budget.

**Important selection constraint:** the LTC3855 regulates up to 12.5 V without its internal differential amplifier, but that amplifier's supported output range is only 0.6–3.3 V. It cannot be wired directly as a 6.25 V differential remote-sense solution. A qualified external sensing circuit, or appropriate ground-referenced sensing and controlled bus drop, is needed. It must also have two manufacturer sources. LM5143A-Q1 has a different reference-accuracy budget; the LTC-like numbers cannot be reused unchanged for that design.

At 326.531 A, a 10 mV allowed connection drop permits only **30.625 microohms**. A total output path of 120 microohms dissipates **12.795 W** and drops **39.184 mV**. If regulated at the load, the sense arrangement can correct voltage drop but cannot eliminate that heating. Kelvin sense conductors must bypass power-current drops and have open-sense protection.

## 7. Historical current-ramp envelope — CPL acceptance not evaluated

For a finite ramp, an assumed delayed-load-following current response produces total capacitor charge deficit:

`Qdeficit = deltaI × tdelay`

This is the area between two equal finite ramps separated by tdelay. A 3.5 A/us ramp lasting 74.6 us is not a 261 A instantaneous step. The model assumes the actual current follows this envelope; a real compensator, saturation behavior and phase-wake logic must demonstrate it. No integrator or voltage restoration is modeled. The accompanying CSV gives the delayed-ramp waveform; it is not a controller simulation.

Conservative combined absolute bound:

`error <= DCerror + ripple_peak + Qdeficit/Ceff + deltaI × ESRtotal + slew × ESLtotal`

The full deltaI ESR term is intentionally pessimistic for delayed ramps: instantaneous capacitor current is smaller in that model. Taking this overbound avoids spending all margin on an optimistic impedance assumption. Real LC resonances and loop overshoot can still exceed this model.

| Term | Initial study | Revised performance requirement |
|---|---:|---:|
| Minimum effective capacitance | 80 mF | 120 mF |
| Maximum total effective ESR at cold/hot/aged | 100 microohms | 60 microohms |
| Maximum effective connection ESL | 2 nH | 1 nH |
| Assumed response delay | 10 us | 5 us |
| Static error allowance | 75 mV | 75 mV |
| Ripple peak allowance | 5 mV | 5 mV |
| Capacitive error | 32.653 mV | 10.884 mV |
| ESR bound | 26.122 mV | 15.673 mV |
| ESL bound | 7 mV | 3.5 mV |
| Total absolute error bound | **145.776 mV: legacy allocation only** | **110.058 mV: legacy allocation only** |
| Remaining ±187.5 mV margin | **41.724 mV** | **77.442 mV** |

The historical surrogate envelope is **6.13994–6.36006 V**, conditional on every input bound. This is not a constant-power-load prediction or a 100 us settling result. The selected capacitor bank must prove its *minimum effective* C after tolerance, temperature, DC bias, aging and assembly; rated/nameplate capacitance is not sufficient. For illustration, a 2200 uF bank with -20% tolerance alone needs at least 69 units to exceed 120 mF. A 10 V, high-ripple polymer part must fit within the complete mechanical envelope; parallel count, ESR distribution, mounting inductance and branch ripple must be verified for each manufacturer. This count is not a BOM selection.

Transient sweep: 54 combinations of C, ESR, ESL and delay are exported. They quantify sensitivity, not yield/probability. Ground return and load connector inductance are included in the effective ESL requirement; placing a low-ESL capacitor far from the load does not meet it.

Check phase-shedding exit, falling ramps, reverse current, prebias, no-load, capacitor discharge and repetitive events independently. If minimum load can become zero, the load-down case is more severe than the specified 10% floor.

## 8. Loss and efficiency analysis

Allowed losses = Pout × (1/eta_target - 1).

| Load | Target | Allowed loss |
|---|---:|---:|
| 10%, 200 W | 90% | 22.222 W |
| 20%, 400 W | 94% | 25.532 W |
| 50%, 1000 W | 96% | 41.667 W |
| 100%, 2000 W | 91% | 197.802 W |

Loss terms in calculate.py are: MOSFET conduction, voltage/current overlap, gate drive, inductor winding, shunts, input/output distribution, core, output capacitance and assumed Coss/recovery/control overhead. High-side turn-on/off energy, nonlinear Coss, low-side recovery and body diode behavior ultimately require device models and double-pulse tests. Some data-sheet switching quantities are typical only; they cannot be called guaranteed maxima.

Initial MOSFET hypothesis uses two CSD18540Q5B per switch position, with **3.3 milliohms maximum at Vgs=4.5 V and 25 C**, multiplied by an assumed 1.7 hot factor and divided by two. Do not use its 2.2 milliohm 10 V rating for a 5 V driver. The hot multiplier and 40 ns overlap time are engineering assumptions. Controller LDO startup/steady thermal dissipation and driver peak/RMS capability need a separate audit.

Revised hypothesis requires <=1.3 milliohms hot per parallel switch bank, <=20 ns total overlap, and <=0.35 milliohms hot inductor DCR. These are procurement/performance requirements, not claimed characteristics of an identified qualified replacement.

Both studies conservatively retain eight phases at light load and the worst ripple corner for all phases simultaneously. That is an illustrative envelope, not a physically proven maximal-loss operating point. The algorithm does not claim to predict realistic light-load operation in discontinuous mode. Its purpose is to reveal that the current assumptions cannot establish compliance.

See generated `design-history/01-requirements-and-feasibility/loss_summary.md` and per-term results.json. The improved bounds still fail the 10%, 20% and 50% targets. Phase shedding, lower switching frequency where both manufacturer variants permit it, lower driver overhead, improved MOSFET switching energy, and improved magnetics need further iteration. Phase shedding cannot be counted as a free efficiency improvement: phase wake-up delay has to be included in the full 10–90% transient.

## 9. Thermal and density constraints

At 2 kW output, full-load heat is 197.8 W at 91%, 127.66 W at 94%, 83.33 W at 96%, 61.86 W at 97%, and 40.82 W at 98%. Thus the selected full-load efficiency threshold alone does not establish the natural-convection density target.

With a provisional 90 C heatsink limit at 40 C ambient, allowable sink-to-ambient thermal resistance is:

- 0.253 K/W at 91% efficiency;
- 0.600 K/W at 96%;
- 0.808 K/W at 97%;
- 1.225 K/W at 98%.

These apply to heat reaching a common sink. Junction-to-case, interface, spreading, inductor hotspot, capacitor hotspot and controller temperatures must be calculated separately, using each loss distribution. A 90 C sink is not a blanket component temperature limit or touch-safe surface.

For scale only, with an assumed effective natural-convection coefficient 5 W/(m² K) and 50 K rise, 83.33 W would need 0.333 m² of effective fin area. Actual fin efficiency, chimney orientation, obstruction, radiation and enclosure recirculation determine performance; this calculation is not a heatsink qualification. No specific sink fitting 47.34 in³ has been selected and verified.

Radiation and convection may help but are not credited without a mechanical model. Ambient -10 C is likely the harsher capacitor-ESR corner; 40 C is the harsher thermal and MOSFET-Rds corner. Qualification must include both.

## 10. Protection and component stress requirements

- Input surge maximum and source impedance must be specified before choosing TVS rating, clamp energy and FET voltage margin. Prefer a 60 V FET study over an unverified 30 V part. A 60 V label does not establish overshoot safety.
- Cycle-by-cycle per-phase current limiting must have a feasible window: maximum normal peak < minimum OCP threshold, and maximum OCP peak including comparator delay < minimum hot inductor usable current and MOSFET SOA. No numerical current-limit release is possible without the actual controller min/max sense threshold, offset, filtering and sense resistor tolerance/TCR.
- 0.5 milliohm shunt is a loss-study assumption only, not a released trip-setting resistor.
- Independent output OVP and upstream disconnect are needed to address a high-side short; disabling PWM cannot interrupt a failed shorted FET. Design input fuse/disconnect against prospective source fault current.
- Check shorted output, individual phase open/short, missing drive, broken remote sense, clock loss, thermal sensor faults, input brownout and input hot-plug.
- Vgs overshoot/undershoot, bootstrap rail, driver dead time and switch-node negative spikes require extracted layout and oscilloscope verification.
- 120 mF stores **2.486 J** at the clarified 6.4375 V transient upper bound. Startup of that bank alone at a 20 ms linear ramp requires **37.5 A**, before the load. Inrush and soft-start must include load behavior.
- Verify capacitor fault-current sharing and disconnect/bleeder paths, input filter damping and source-converter interaction. At approximately 95% efficiency and minimum input, negative incremental input resistance magnitude is about Vin²/Pin ≈ 0.208 ohm at full power; use measured source impedance and Middlebrook-type interaction analysis rather than assuming a benign source.

## 11. Manufacturer sourcing and KiCad implementation strategy

Candidate control architectures: ADI LTC3855 and TI LM5143A-Q1. Both support multiphase external-MOSFET bucks and the required nominal voltage range. They are not pin-compatible or circuit-equivalent. A two-manufacturer requirement therefore implies separately engineered controller variants, or a controller platform with qualified alternate implementation. Do not tie different controllers' COMP/ITH nodes together. Each variant must independently qualify sensing, timing, protection, stability and efficiency.

The candidate CSV explicitly distinguishes preliminary candidates, mismatches and missing selections. It is **not** a complete BOM and does not satisfy the two-manufacturer requirement yet. A final AVL must include exact orderable part numbers, two independent legal manufacturers, datasheet revisions, footprint/pin audit, lifecycle, current availability, procurement channel, derating, qualification results and any assembly-variant code for every populated line and fitted mechanical part.

Planned readable electrical sheets after G1: (1) input/filter/protection; (2) primary control and remote sense; (3) phase timing and secondary controls; (4–11) one complete power-phase sheet each, with visibly wired switching loops; (12) output bank and busbars; (13) auxiliary supply, thermal monitoring, enable/status. Avoid label-only arrays masquerading as reviewed circuits. Use actual manufacturer pin numbers and verified land patterns.

Provisional PCB fabrication study: 200 × 140 mm, 8 copper layers; consider 70 um external and internal power copper subject to the fabricator's actual stackup and etch capability. Keep a continuous local ground return below switching/control circuits. Input/output high-current paths require bolted copper busbars or an equivalent qualified current-distribution solution. Heavy copper alone is not a validated 326 A conductor. Compute DC resistance, current crowding, via/bolt/contact losses and thermal rise with the final cross-section.

Clock study: 8 phases separated by 45 degrees. The exact LTC3855 clock chain/PHASMD connections or TI external phase clocks remain to be designed from their individual datasheets. No synthesized clock configuration is assumed proven.

Local MOSFET-input capacitor hot loops must be short and symmetric. Separate gate drive/source Kelvin paths; no routing through power-source common inductance. Keep switch-node copper compact and away from sensing. Place shunts and differential filters per controller reference layout. Spread inductors to control magnetic/thermal coupling. Put bulk/output high-frequency bypass at the load bus and sense pickup. Define AGND/PGND joining from the actual controller guidance, not a generic split plane rule.

## 12. Verification and manufacturing acceptance

Schematic: ERC, intentional exceptions individually justified, every pin and footprint audited against current manufacturer drawings, multi-unit/stacked pins checked, topology/netlist reviewed independently of appearance, and alternate designs generated from their own data.

Control: averaged and switched models, min/max Vin, all C/L/ESR corners, phase count transitions, loop crossover/phase/gain margins (provisionally >=50 degrees and >=10 dB), startup/prebias, current limit, no-load and load release. Do not equate the delayed-ramp calculation with these tests.

Layout: DRC against the board-house stackup, all nets routed, schematic-board connectivity match, extracted parasitics, current return review, Kelvin routing and busbar contact/thermal analysis. Export Gerbers/drills only after this gate; visually compare plots to copper, drill and stackup data.

Prototype: efficiency at 10/20/50/100% power for input extremes and ambient extremes; load step both directions at 3.5 A/us with a suitable >300 A fixture; remote-sense voltage measurement with bounded bandwidth/connection inductance; long thermal soak at 40 C in actual orientation/enclosure; hotspot temperatures; startup at -10 C; overload/short and failed-phase behavior; surge/ringing; conducted/radiated EMI and lifetime checks. Calibrate loss measurement uncertainty tightly enough to distinguish 95.8% from 96%.

Manufacturing handoff: native KiCad design, exact stackup, copper/finish/material/impedance notes, Gerbers, plated/nonplated drill files, board outline, IPC-D-356 netlist, fabrication drawing, paste/mask layers, BOM/AVL with manufacturer alternatives, top/bottom centroid files, assembly drawings, variant and DNP table, busbar/heatsink mechanical drawings, torque/TIM instructions, programming/configuration image if present, test procedure and acceptance limits, revision manifest and checksums. Current package deliberately has no orderable manufacturing data because these gates have not passed.

## 13. Sources consulted

Primary sources, checked during this design study:

- CLEAResult, 80 PLUS PSU ratings: https://www.clearesult.com/80plus/80plus-psu-ratings-explained
- Analog Devices LTC3855 product page: https://www.analog.com/en/products/ltc3855.html
- Analog Devices LTC3855 datasheet: https://www.analog.com/media/en/technical-documentation/data-sheets/3855f.pdf
- TI LM5143A-Q1 product page: https://www.ti.com/product/LM5143A-Q1
- TI LM5143A-Q1 datasheet: https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf
- TI CSD18540Q5B product page and datasheet: https://www.ti.com/product/CSD18540Q5B and https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf
- Infineon BSC010N04LS6 product page: https://www.infineon.com/part/BSC010N04LS6
- Vishay high-temperature IHLP series: https://www.vishay.com/en/inductors/ihlp-power-inductors-hitemp/
- Coilcraft XAL1510: https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal1510/ (surveyed, not selected; the listed range starts at 4.7 uH and is not the 1 uH candidate needed here).

Product-page summaries are insufficient for final selection. Exact current datasheet tables, drawings and models must be archived and reviewed during G2. Web checks do not establish lifecycle supply assurance or manufacturer interchangeability.
