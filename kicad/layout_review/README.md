# Six-phase PCB review project

**Routing/checks in progress. Not for fabrication, assembly or energizing.**

Open `buck_integrated.kicad_pro` in KiCad10. The project contains a five-sheet,283-item schematic and a200×140mm eight-layer physical board. Four mounting holes are additional non-BOM features. Custom footprints and maximum-envelope body models are local to this directory. Standard footprints need the installed KiCad10 libraries.

Read [the layout review and conditional WCA](../../docs/step6/layout_review.md). The first placed-board geometry check was free of shorts, clearance and courtyard overlaps. This is not the routed DRC result; final review evidence will be saved separately.

- `buck_integrated.pdf`: readable schematic.
- `review_bom.csv`: per-reference footprint and sourcing gaps; not a procurement BOM.
- `package_audit.csv`: source drawings and explicit custom-pattern changes/holds.
- `placement_manifest.json`: footprint positions and schematic associations.
- `review_body_envelopes.json`: simplified mechanical bodies; not detailed manufacturer3D models.
- `create_schematic.py`, `create_footprints.py`, `create_layout.py`: reproducible schematic, custom libraries and initial placement/power copper.
- `prepare_router.py`: route rules and reproducible DSN proposals.
- `add_review_models.py`, `build_review_registers.py`: review models and registers.

Use the KiCad-bundled Python for scripts importing `pcbnew`; use ordinary Python3 for the others. Regeneration changes schematic UUIDs, so regenerate the board/netlist and all checks together. Never regenerate the initial placement on top of a reviewed routed board without retaining its checkpoint. External source isolation/clamping is an explicit prototype boundary. Control, bias, source/fault, hot-current, thermal/density, manufacturer-alternate and manufacturing gates remain open.
