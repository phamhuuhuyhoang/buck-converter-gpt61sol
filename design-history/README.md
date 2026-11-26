# Design timeline

Read from top to bottom to follow the design decisions. The milestone numbers match the original step numbers used in reports and Git history. Each folder contains the review notes and the supporting scripts, decks or results available for that milestone. Saved tool reports can contain paths from the machine and directory layout used at the time.

For feedback on the present board, start with the [LTC3890 protection revision](../kicad/ltc3890_protection/README.md). Its circuit and prototype validation follow the step 16 model study.

## Requirements and electrical architecture

| Milestone | Decision or result | Review material |
| --- | --- | --- |
| 01 · Requirements and feasibility | Established the 2 kW design basis and conducted the first corner calculations. The conservative efficiency screen left the feasibility gate open. | [Initial design review](01-requirements-and-feasibility/design_review.md), [corner results](01-requirements-and-feasibility/results.json), [updated requirements](../docs/requirements.md) |
| 02 · Power-stage and control screening | Screened component families and modeled constant-power-load response. The conservative efficiency and settling screens exposed gaps. | [Power-stage optimization](02-power-stage-and-control-screen/power_stage_optimization.md), [control model](02-power-stage-and-control-screen/control_modeling.md), [LTspice schematics](02-power-stage-and-control-screen/spice/README.md) |
| 03 · Pre-placement validation | Expanded the loss and worst-case screens and ran two-phase controller diagnostics after restoring simulator access. The KiCad studies still represented architecture and envelope proposals. | [Design iteration](03-pre-placement-validation/design_iteration.md), [worst-case bounds](03-pre-placement-validation/worst_case_analysis.md), [restored simulation runs](03-pre-placement-validation/reconnected_validation.md), [sourcing register](03-pre-placement-validation/sourcing/qualification_register.csv) |
| 04 · Six-phase selection | Selected a 125 kHz six-phase stage for schematic development. Loss, bias and exact-part qualification remained open. | [Selection rationale](04-six-phase-selection/selected_design.md), [working sourcing register](04-six-phase-selection/sourcing/working_qualification.csv), [power-stage schematic](kicad/selected_six_phase/README.md) |
| 05 · TI controller integration | Added TI control, timing and auxiliary bias. The conditional transient screen still missed settling and voltage budgets. | [Integration review](05-ti-controller-integration/controller_integration.md), [analysis and decks](05-ti-controller-integration/README.md), [integrated schematic](kicad/integrated_six_phase/README.md) |

## TI PCB design and manufacturing review

| Milestone | Decision or result | Review material |
| --- | --- | --- |
| 06 · TI board layout | Routed the eight-layer board with bulk-capacitor interfaces and Kelvin sensing. Native geometry and connectivity checks passed. | [Board review and conditional analysis](06-ti-board-layout/layout_review.md), [native project and plots](kicad/layout_review/README.md) |
| 07 · Power copper | Replaced selected high-current traces with filleted copper pours. | [Copper revision and checks](07-power-copper/power_copper_revision.md) |
| 08 · Conventional vias | Replaced HDI and via-in-pad with tented through-vias and checked clearance and connectivity. | [Via conversion](08-conventional-vias/conventional_vias.md) |
| 09 · Controller-cell rework | Audited gate paths, return loops and analog grounding against TI guidance and studied an isolated controller cell. | [Layout audit](09-controller-cell-rework/layout_rework.md), [controller-cell project](kicad/controller_cell_review/README.md) |
| 10 · Routing cleanup | Reduced acute entries and routing jogs and added geometry checks. | [Routing quality](10-routing-cleanup/routing_quality.md) |
| 11 · Strict 45° routing | Enforced horizontal, vertical and 45° routing and added a small-area copper-gap check. | [Geometry criteria and verifier](11-strict-45-routing/strict_45_and_slivers.md) |
| 12 · Feedback correction | Corrected the divider, allocated grounding and static error budgets, and compared LTspice corner results. | [Electrical correction and readiness](12-feedback-correction/feedback_and_electrical_readiness.md) |
| 13 · TI DFM review | Improved drill geometry, checked CAM consistency and screened local fault energy. The release register still held fabrication. | [Manufacturing checkpoint](13-ti-dfm-review/fabrication_review.md), [TI worst-case analysis](13-ti-dfm-review/current_worst_case_analysis.md), [saved CAM package](../manufacturing/dfm_review/README_NOT_FOR_FAB.md) |
| 14 · Load OVP and TI models | Recorded the load OVP interface and simulated fault energy. Prepared TI family-reference decks while exact-part controller execution remained open. | [Interface and model constraints](14-load-ovp-and-ti-models/load_ovp_and_vendor_controller.md), [decks and reproduction](14-load-ovp-and-ti-models/README.md) |

## LTC3890 validation and protection

| Milestone | Decision or result | Review material |
| --- | --- | --- |
| 15 · Steady-state test plan | Defined the 10 ms phase-current capture and recorded the TI model execution blocker. | [Capture plan](15-steady-state-test-plan/README.md) |
| 16 · LTC3890 switched validation | Ran six-phase manufacturer-model cases with ideal switches and examined startup, load steps and phase sharing. | [Switched validation](16-ltc3890-switched-validation/ltc3890_validation.md), [testbench instructions](16-ltc3890-switched-validation/README.md), [original LTC3890 CAD pivot](kicad/ltc3890_review/README.md) |
| Current · Protection and prototype DFM | Added VIN-derived bias, soft start, current limiting, supervision and input protection. Added bench access and a mechanical package for review. | [Current design](../kicad/ltc3890_protection/README.md), [prototype validation](../docs/validation.md), [current DFM review](../manufacturing/protection_dfm_review/README_NOT_FOR_FAB.md) |
