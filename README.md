# 2 kW, 22.5 V to 6.25 V buck converter

**Status: full-board layout rework; the revised two-phase cell passes geometric routing checks and awaits electrical/system verification. Not for fabrication, assembly or energizing.**

The [latest analysis](docs/step14/load_ovp_and_vendor_controller.md) records the
user's load OVP (7 V rising / about 1 µs / 8 V for 1 s / 6.25 V falling restart)
and adds eight pin-mapped manufacturer-macro family-reference transient benches
with ideal MOSFET switches. Their controller execution is **not complete**:
TI's public LM5143 model is PSpice-encrypted and is not exact-part approved for
the fitted LM5143A-Q1. Updated load-only fault simulations reach 7.4224 V in the
isolated screen; they are not a full-controller or complete 8 V/1 s proof.

The latest [manufacturing-review checkpoint](docs/step13/fabrication_review.md)
enlarges the remaining small via drills/lands, retains strict45° routing and
adds native drill/annulus rules with negative controls. A checked Gerber/drill/
IPC-D-356/placement review package is in `manufacturing/dfm_review`; it is not a
fabrication release. New54-case fault-energy simulations expose output
overvoltage after ideal source interruption. The [current worst-case analysis](docs/current_worst_case_analysis.md)
consolidates the actual circuit, conditional results and seven remaining engineering gates.
Use `analysis/step13/verify.mjs` for the current combined gate; its separate
engineering-release check correctly refuses this unresolved design.

The [feedback electrical checkpoint](docs/step12/feedback_and_electrical_readiness.md) corrects the feedback divider to 94.2 kΩ / 10 kΩ, adds static-error/ground budgets and LTspice corner cross-checks, and synchronizes both PCB value sets. Step12's value-only copper invariant records that historical ECO; step13 deliberately changes via lands and four routes. Bias sequencing, ground-domain integration and transient compliance remain open.

The latest [strict 45° and copper-gap revision](docs/step11/strict_45_and_slivers.md) reroutes both boards with horizontal/vertical/45° straight segments, removes the GH3 triangular gap, and adds validated native direction rules plus a required area-based geometry DRC. Both boards pass native and extended checks. Updated boards and review plots remain in their existing project directories; run `analysis/step11/verify.mjs` for the current acceptance gate.

The latest [native KiCad review project](kicad/layout_review/README.md) contains 283 electrical components on five sheets, 287 physical footprints including four non-BOM mounting holes, and a 200 × 140 mm eight-layer PCB. Native KiCad DRC reports zero findings, open connections or schematic/PCB parity issues, without exclusions. Read the [layout review and conditional worst-case analysis](docs/step6/layout_review.md) and actual saved ERC/DRC evidence before interpreting the routing. The review BOM records sourcing gaps; it has zero qualified dual-manufacturer pairs.

The extended 80–190 mF CPL proxy still fails all 64 reserved transient/settling cases, with approximately 483–743 us settling after the sampled actual-power endpoint. The current compensation is provisional. Bootstrap gate-drive margin and VIN/VCCX sequencing are unqualified. Protection, collector/busbar ampacity, thermal/density and manufacturing qualification remain open. The current [conventional-via revision](docs/step8/conventional_vias.md) uses tented, unfilled/uncapped through-vias outside component pads; HDI is prohibited by native DRC rules. The stackup and fabricator remain unapproved.

The selected stage's earlier conditional half-load estimate is 47.261 W loss / 95.487% efficiency, before a completed bulk-bank/collector/layout loss revision. The 96% target remains open. Passing ERC or geometric DRC cannot establish efficiency, stability or hardware safety.

The latest [power-copper revision](docs/step7/power_copper_revision.md) replaces 156 power-track segments with rounded polygon pours, adds 18 track fillets and removes the audited acute copper tips while preserving the Kelvin boundaries.

## Current requirements (revision 0.8)

See [docs/requirements.md](docs/requirements.md) for confirmed requirements, proposed acceptance details and open decisions. The machine-readable baseline is [docs/requirements.json](docs/requirements.json).

- Input: shared DC bus powered by a bench supply with a 3 kW power limit, a 150 A current limit and a 12 in source-to-converter cable (user-specified assumptions). Nominal 22.5 V with 20.925–24.075 V steady operating range. Supply fault policy: shutdown after 10 us, three retries at 60 s intervals, then latch off until the bench supply is power cycled. Stored energy, interruption waveform, cable gauge/R/L and surge behavior remain open.
- Output measured at board output terminals: 6.125–6.375 V in steady state (±2%); 6.0625–6.4375 V during specified load ramps (±3%). External cable/connector drop is excluded. Startup and fault behavior require separate limits.
- Output power: 2,000 W continuous at 40 C ambient (confirmed). Rate the current path for 326.531 A to support 2 kW at minimum output voltage.
- Load: constant power, 200–1800 W ramps (10–90% of rating), with ramp starts every second and settling to ±2% within 100 us after each ramp ends. A first-pass alternating up/down profile is proposed. At 6.25 V this is 32–288 A; actual current is P/V and the original 3.5 A/us limit must be checked. See docs/load_transient_profile.md.
- Ambient: -10 to +40 C; natural convection, open air with vertical heatsink fins (user selected).
- Density: >=42.25 W/in^3 at rated power; optimize footprint and height within 47.337 in³. The old 200 x 140 mm outline is not fixed. Include heatsink, terminals and enclosure in bounding-box volume; cables outside converter excluded provisionally.
- Efficiency: >=90/94/96/91% at 10/20/50/100% rated output power (user selected Titanium-like curve). These are design acceptance targets, not an 80 PLUS certification claim for this 22.5 V DC input product.
- Every component must have two independent manufacturers (user selected). Distributor aliases do not qualify.
- Git tracks requirements, calculation iterations, and results.

## Historical iteration 3: restored execution and controller diagnostics

See [reconnected validation](docs/step3/reconnected_validation.md), [design review](docs/step3/design_iteration.md) and [worst-case analysis](docs/step3/worst_case_analysis.md).

The Mac connection is restored. Six LTspice runs completed: startup smoke, nominal ideal-CPL up/down, a combined stress point, and nominal slew-limited up/down. Nominal slew-limited diagnostics settle in about90.3/92.9us with an additional1.5% static reserve; the ideal-CPL stress point takes145.5us. These are two-phase ideal-switch diagnostics with provisional values, not full2kW or all-corner qualification. The prior60s controller timeout was too short; the original deck completes in63.2s with a300s limit.

KiCad10.0.3 exported new [revision0.3 native review files and PDFs](kicad/iteration3_review/README.md). They preserve the older open files and contain architecture annotations only. Placement remains held: all-target conservative efficiency, actual manufacturer variants, complete control/protection corners, source energy/damping, natural-convection fit and the qualified dual-manufacturer BOM remain open.

Expanded loss-screen results remain4608 survivors and zero all-target conservative passes; best-ranked half-load efficiency95.54% and full-load loss116.75W. The provisional hot DC accuracy budget remains approximately1.50%. See the reports for the different component values and scopes of the loss/protection/control proposals.

## First optimization and control study

See [power-stage optimization](docs/power_stage_optimization.md) and [control modeling / conditional worst-case analysis](docs/control_modeling.md). The sweep retains 3,600 candidates; no conservative efficiency case passes all four targets. The bounded aggregate CPL model has 729 stable linear corners and 128 transient voltage passes, but 11 settling failures with the existing ±1.2% static-error allocation (maximum about 126 µs). A tighter ±1.0% allocation passes a separate sensitivity study and remains a component qualification target. Actual controller, input-bus, hot protection and thermal verification remain open.

## Read first

1. `docs/design_review.md`: design plan, calculations, worst cases and gate decision.
2. `analysis/results.json`, `analysis/corners.csv`: executable analysis outputs.
3. `sourcing/candidates.csv`: manufacturer-level candidate register, NOT a purchasable BOM.
4. `manufacturing/RELEASE_HOLD.md`: required production handoff and missing work.
5. `kicad/integrated_six_phase/`: latest electrical draft; older folders preserve the historical studies.

Run `python3 analysis/calculate.py` from this directory. Standard-library Python only. The numerical sweep uses explicit engineering assumptions; it is not transistor-level SPICE, controller simulation, extracted-parasitic simulation, thermal FEA, or hardware validation.

## Release gates

G0 requirements -> G1 analytic feasibility -> G2 manufacturer-specific electrical design and dual-source qualification -> G3 compensation/transistor/thermal verification -> G4 schematic ERC and independent review -> G5 PCB routing and DRC -> G6 prototype qualification -> G7 fabrication/assembly release.

Current position: **G1 incomplete**. The first conservative design misses the 50% efficiency target; the historical current-ramp envelopes fit the voltage-error allocation, but do not establish constant-power-load stability or 100 us settling. CPL compliance is not established: the aggregate-model study identifies corner settling failures; controller-specific verification remains open. Thermal performance and two manufacturer implementations remain unresolved. The user subsequently reviewed these limitations and authorized development of the selected power-stage electrical schematic. This does not relax requirements or authorize manufacturing; incomplete qualification is recorded in docs/step4/selected_design.md.


## Datasheet layout rework — November 24, 2026

Efficiency optimization is deferred by user direction. The [layout audit and cell study](docs/step9/layout_rework.md) now prioritize electrical structure, gate/return loops, local grounding, sensing and bypass placement. Zero DRC on the old full board did not establish TI layout compliance. The isolated [controller-cell trial](kicad/controller_cell_review/README.md) is not yet accepted for replication or fabrication.
