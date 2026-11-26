# Six-phase PCB review project

**Routed engineering review draft. Not for fabrication, assembly or energizing.**

**Electrical value ECO:** [step 12](../../12-feedback-correction/feedback_and_electrical_readiness.md) changes RFBT1/RFBB1 to 94.2 kΩ / 10 kΩ and adds actual component-value and divider-guidance checks. Schematic/PDF/BOM/PCB values are synchronized; copper geometry is unchanged. Run `design-history/12-feedback-correction/verify.mjs` for the current combined gate.

**Latest revision:** [strict 45° routing and area-based copper-gap DRC](../../11-strict-45-routing/strict_45_and_slivers.md). The board and review plots here are updated. Native DRC and the mandatory extended geometry gate pass; the GH3 triangle is removed. Ordinary KiCad DRC does not execute the separate copper-union area test.

**Subsequent datasheet audit requires layout rework.** This preserves the full-board geometric checkpoint; it is not accepted as TI-compliant placement/routing. See [the audit and controller-cell trial](../../09-controller-cell-rework/layout_rework.md).

Open `buck_integrated.kicad_pro` in KiCad 10. The five-sheet schematic has 283 electrical items, all represented on the 200 × 140 mm eight-layer board. Four mounting holes are additional non-BOM features. Custom footprints and simplified maximum-envelope models are local; standard footprints/models use installed KiCad 10 libraries.

Current checks: zero ERC findings, 892 physical pad/net checks pass, zero native schematic/PCB parity issues. Routed connectivity and native geometric DRC pass with zero findings. See `drc.json`, `review_checks.json` and `open_routes.csv`. There are no DRC exclusions intended to hide these findings.

- [Copper-pour and fillet revision](../../07-power-copper/power_copper_revision.md).
- [Layout review and conditional worst-case analysis](../../06-ti-board-layout/layout_review.md).
- [Five-sheet schematic PDF](buck_integrated.pdf).
- [Top copper/placement](layout_top.pdf), [mirrored bottom copper/placement](layout_bottom.pdf), [eight copper layers](layout_copper_layers.pdf).
- [Top power-copper detail](power_copper_top.pdf).
- [3D maximum-envelope illustration](placement_3d.png), excluding heatsink, busbars and terminal hardware.
- [Review BOM](review_bom.csv): per-reference footprint and sourcing gaps; zero qualified independent-manufacturer pairs. Not a procurement BOM.
- [Package audit](package_audit.csv): source drawings, custom-pattern deviations and open checks.

`create_schematic.py` and `create_footprints.py` generate the initial design; `create_layout.py` and the former HDI generator are retired to prevent overwriting this checkpoint; **they do not recreate the final routed checkpoint**. The versioned native board is authoritative for subsequent routing edits. `route_components.py` joins actual connected copper components; `split_cleanup_junctions.py` and `prune_leaf_chains.py` clean orphan tails while protecting junctions. `repair_routes.py` proposes local geometry from the current native DRC; every run requires fresh KiCad DRC. Do not regenerate initial placement over the routed board. Use KiCad's bundled Python for `pcbnew` scripts. `export_review.mjs` records the native review-export CLI commands for a Node environment.

All current vias are conventional through-holes outside component copper pads, tented and unfilled/uncapped. The custom DRC rules prohibit micro/blind/buried vias and enforce 0.10 mm via-land-to-pad clearance. See the [conventional-via revision](../../08-conventional-vias/conventional_vias.md). No fabricator or stackup is approved. The 6 mm round inductor holes are an unapproved deviation. Gate paths include narrow connectivity traces; geometric clearance is not gate-drive qualification.

Compensation/CPL response, gate bias, VIN/VCCX sequencing, source isolation/clamps and autonomous faults, hot-current capability, thermal/density, current collectors, terminal hardware and manufacturer alternates remain open. See the review report before energizing; this draft must not be energized.
