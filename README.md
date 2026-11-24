# 2 kW, 22.5 V to 6.25 V buck converter

**Status: preliminary engineering; schematic-placement gate NOT passed. Not for fabrication or assembly.**

The requested final design is not complete. No electrically populated schematic, routed PCB, production BOM, Gerbers, or placement file is released. The KiCad files contain only an annotated architecture study and mechanical envelope, not an electrical implementation. This avoids implying that a failed/unverified design is manufacturable.

## Current requirements (revision 0.7)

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

## Current iteration3: requested steps1–5

See [iteration3 review](docs/step3/design_iteration.md), [preliminary worst-case circuit analysis](docs/step3/worst_case_analysis.md) and [calculation scripts/results](analysis/step3/README.md).

- Expanded screen:4608 magnetic-screened survivors; no all-target conservative efficiency pass. Best-ranked half-load efficiency95.54%; full-load loss116.75W. Frequency, current limit and dual-manufacturer implementation remain blockers.
- Provisional hot accuracy approximately±1.50%, so the±1% settling allocation is not closed.
- New vendor-controller diagnostic:60s timeout, then transport loss during rerun. No usable new controller result.
- Input network:7 unstable cases among81 hypothetical RLC/CPL corners; a parallelRC damper proposal needs full verification.
- Thermal/density:the proposed opposite-side heatsink stack fails the old200×140mm envelope; natural-convection compliance remains unproven.
- KiCad electrical placement remains held. The Mac disconnected during this iteration; scripts, reports and reconstructed diagnostic deck were preserved directly through GitHub. Reconcile uncommitted local step3 files after reconnecting.

## First optimization and control study

See [power-stage optimization](docs/power_stage_optimization.md) and [control modeling / conditional worst-case analysis](docs/control_modeling.md). The sweep retains 3,600 candidates; no conservative efficiency case passes all four targets. The bounded aggregate CPL model has 729 stable linear corners and 128 transient voltage passes, but 11 settling failures with the existing ±1.2% static-error allocation (maximum about 126 µs). A tighter ±1.0% allocation passes a separate sensitivity study and remains a component qualification target. Actual controller, input-bus, hot protection and thermal verification remain open.

## Read first

1. `docs/design_review.md`: design plan, calculations, worst cases and gate decision.
2. `analysis/results.json`, `analysis/corners.csv`: executable analysis outputs.
3. `sourcing/candidates.csv`: manufacturer-level candidate register, NOT a purchasable BOM.
4. `manufacturing/RELEASE_HOLD.md`: required production handoff and missing work.
5. `kicad/`: readable architecture notes and 200 x 140 mm mechanical study only.

Run `python3 analysis/calculate.py` from this directory. Standard-library Python only. The numerical sweep uses explicit engineering assumptions; it is not transistor-level SPICE, controller simulation, extracted-parasitic simulation, thermal FEA, or hardware validation.

## Release gates

G0 requirements -> G1 analytic feasibility -> G2 manufacturer-specific electrical design and dual-source qualification -> G3 compensation/transistor/thermal verification -> G4 schematic ERC and independent review -> G5 PCB routing and DRC -> G6 prototype qualification -> G7 fabrication/assembly release.

Current position: **G1 incomplete**. The first conservative design misses the 50% efficiency target; the historical current-ramp envelopes fit the voltage-error allocation, but do not establish constant-power-load stability or 100 us settling. CPL compliance is not established: the aggregate-model study identifies corner settling failures; controller-specific verification remains open. Thermal performance and two manufacturer implementations remain unresolved. User explicitly required design confidence before component placement; consequently electrical placement is held.
