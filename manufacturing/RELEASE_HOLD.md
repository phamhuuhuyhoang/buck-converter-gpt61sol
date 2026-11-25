# Manufacturing release HOLD

This directory contains a **DFM engineering-review export set, not a released
fabrication or assembly set**. See `dfm_review/README_NOT_FOR_FAB.md`, the latest
[checkpoint](../docs/step13/fabrication_review.md) and
[consolidated worst-case analysis](../docs/current_worst_case_analysis.md).

The requested fabrication-ready converter remains outstanding. Native Gerbers,
drills, IPC-D-356 with alias maps, placement registers and drawings are now
available for review. Electrical/protection, thermal/mechanical, exact sourcing,
stackup/footprint and assembly acceptance remain unresolved. Historical entries
below describe earlier checkpoints and are superseded by the current register
in `analysis/step13/results/release_readiness.json`.

Do not order parts from `sourcing/candidates.csv`: it is an incomplete sourcing register, not a BOM or qualified AVL. Independent manufacturers are not established by naming two distributors. All populated parts, fitted mechanical items and alternate controller configurations need exact approved selections and qualification evidence.

Before release, complete all gates described in `docs/design_review.md`, then issue:

- Audited native electrical KiCad project and validated device libraries.
- Routed board with approved stackup, material, copper weights, finish and mechanical drawings.
- Copper/mask/paste/silkscreen/outline Gerbers plus PTH/NPTH drills and drill map.
- IPC-D-356 netlist and validated fabricator panel/rail instructions if applicable.
- Full manufacturer-qualified dual-source BOM/AVL and variant/DNP matrix.
- Centroids with rotation convention checked against actual pads and assembly drawings.
- Busbar, heatsink, insulator and fastener drawings; torque and TIM specifications.
- Assembly/test instructions and firmware/configuration artifacts where required.
- Reviewed ERC/DRC, extraction, worst-case circuit analysis and prototype qualification reports.
- Revision manifest and SHA-256 checksums of released files.

No ERC/DRC result on empty concept files is evidence of electrical design correctness. No measured thermal or efficiency results exist yet.

## Iteration3 gate review

See [the current pre-placement review](../docs/step3/design_iteration.md) and [conditional worst-case analysis](../docs/step3/worst_case_analysis.md). All-target conservative loss, static-error/settling compatibility, hot protection, actual controller response, source damping, natural-convection packaging and complete dual-manufacturer qualification remain open. The Mac execution environment has reconnected. New KiCad architecture-review native files were parsed and exported, and vendor-controller diagnostics completed; this does not establish electrical/production acceptance. Existing architecture drawings may retain older numerical proposals and are not authoritative over the reviewed requirements/calculations.

## Selected-design development

The user authorized proceeding after reviewing the conditional studies. A populated six-phase power-stage schematic now exists in kicad/selected_six_phase, but its controller, bias, clock, bulk-capacitor and fault-isolation circuits are unfinished and footprints are unassigned. The working-parts CSV is not a qualified purchasable BOM. Selection does not establish96% half-load efficiency or a manufacturing release. See docs/step4/selected_design.md.

## Integrated controller draft, 2026-11-24

The latest `kicad/integrated_six_phase` project has 196 electrical components on four sheets, including TI controllers, clock/reset and auxiliary bias. This supersedes the historical power-stage-only status above. Zero ERC violations and passing connection/logic checks do not release the design. All 64 conditional TI-gain proxy transients fail the reserved settling/voltage budgets; bootstrap gate-bias margin is unqualified. No usable LM5143A-Q1 LTspice vendor model has been established.

Main bulk/input isolation/clamps, autonomous fault shutdown/watchdog, terminals, actual manufacturer alternates, footprints, hot thermal/loss/density proof and PCB routing remain outstanding. `working_parts.csv` is not a procurement BOM. See `docs/step5/controller_integration.md` for calculations and next gates.

## Current layout review, November 23, 2026

`kicad/layout_review` contains 283 electrical components, 287 footprints, eight-layer copper proposals, review plots, a sourcing-gap BOM and native verification evidence. See `docs/step6/layout_review.md` and `kicad/layout_review/review_checks.json` for the current routing status. The current revision removes HDI and filled/capped via-in-pad: conventional tented, unfilled/uncapped through-vias sit outside component copper pads. A fabricator and stackup still require approval. See `docs/step8/conventional_vias.md`. The 6 mm round inductor holes are a deliberate deviation requiring vendor/fabricator approval.

Compensation still fails the conditional CPL settling screen. Gate-bias margin, VIN/VCCX sequencing, input isolation/clamping and autonomous faults, current collectors, natural-convection cooling, density, hot limits and manufacturer alternates remain unresolved. There are no released Gerbers, drills, procurement BOM or assembler placement files. Do not energize this draft.

The November 24, 2026 native routing review has zero DRC findings, open connections and schematic/PCB parity issues, without exclusions. This closes the geometric connectivity review only; all electrical, sourcing and manufacturing release holds above remain.

## Rounded power-copper revision

The November 24 power-pour revision has 46 solid, filleted zones, 18 rounded track corners and four additional 0.30 mm stitching drills. Native DRC and the filled-copper/Kelvin checks pass. Solid pad connections, via plating/current sharing, copper current capacity, parasitics and assembly heating still require qualification; the electrical and manufacturing release holds remain unchanged. See `docs/step7/power_copper_revision.md`.


## Datasheet layout audit — November 24, 2026

The full-board `1cab5e5` checkpoint fails engineering layout acceptance despite its zero native DRC: gate-family copper is below the recommended trunk width and the analog star is remote from the controllers. Rework is being evaluated in `kicad/controller_cell_review`. Do not replicate or fabricate that isolated trial until its own acceptance report passes. Efficiency-driven optimization is deferred by the user; electrical, transient, protection and thermal limits remain active. See `docs/step9/layout_rework.md`.
