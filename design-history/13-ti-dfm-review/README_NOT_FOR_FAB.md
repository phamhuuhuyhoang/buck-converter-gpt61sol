# DFM review only — do not fabricate, assemble or energize

This is a current manufacturing-format review export of the six-phase2 kW
design. **It is not a fabrication-ready or assembly-ready converter.**
The current engineering release register is
`design-history/13-ti-dfm-review/results/release_readiness.json`; seven acceptance gates remain open.

Start with `design-history/13-ti-dfm-review/current_worst_case_analysis.md`,
`design-history/13-ti-dfm-review/fabrication_review.md` and `FABRICATION_REVIEW_NOTES.md`.
The latest load OVP and unresolved manufacturer-controller simulation requirement
are in `design-history/14-load-ovp-and-ti-models/load_ovp_and_vendor_controller.md`. The family-reference decks
are unexecuted; their TI library/signature remain local and are fetched separately.
Open `design-history/kicad/layout_review/buck_integrated.kicad_pro` in KiCad10 for native review.
The five-sheet schematic PDF is alongside it. Layout plots are in `drawings`.

`gerber` contains native X2 exports; `drill` contains separate PTH/NPTH files,
maps and report. `assembly` contains checked CAD placements, manual-interface
registers, unqualified inventory and reversible IPC-D-356 alias maps.
`buck_integrated.d356` uses those aliases; Gerbers, schematics and placements
retain the original reference names. Always retain the alias maps with that file.

The native Gerber job file contains implicit KiCad default construction.
**It is not an approved material stackup, finish or copper/plating specification.**
No CAM file is a purchase instruction. The bare-board pad-only power interfaces
have no selected rated hardware, and the BOM is not qualified for procurement.

Coordinates: Excellon and placement outputs use absolute board origin and mm.
Placement Y is negated from KiCad's screen-down board coordinates. Bottom X is
not negated. Rotations are native CAD values and have not been approved for an
assembler's machine/pickup convention. Bottom assembly PDF is mirrored for viewing.
Do not use the viewing mirror as a machine-placement transform.

`cam_checks.json` verifies pad/via identities and coordinates, drill hits and
layer inventory. This is not independent Gerber connectivity extraction or
board-house DFM acceptance. `package_manifest.json` and `SHA256SUMS.txt` bind
the review to exact source and output files.

Remaining work includes bias/SYNC shutdown, local-energy fault protection,
control/ground/drive-loop redesign, thermal/current/mechanical density proof,
qualified dual-manufacturer parts, approved land patterns/stackup and assembler
instructions. The main board remains unsafe to energize as a finished converter.
