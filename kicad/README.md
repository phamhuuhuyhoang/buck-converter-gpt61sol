# Current KiCad review project

Open [layout_review/README.md](layout_review/README.md) for the five-sheet, 283-component electrical design and 200 × 140 mm, eight-layer PCB review draft. Actual native DRC and pin/net checks are stored with that project. This supersedes the historical study statuses below. It is not released for fabrication, assembly or energizing.

# Historical KiCad study status

KiCad 10.0.3 parsed and exported both native files.

- buck_study.kicad_sch: annotation-only architecture review. No electrical components, nets or circuit implementation.
- buck_study.kicad_pcb: 200 x 140 mm mechanical outline with proposed functional regions. No footprints, copper routing or busbars. Eight copper layers are a provisional construction study only; no approved stackup exists.
- preview/: SVG exports for convenient review.
- create_study.py: reproducible generator using KiCad's bundled Python/pcbnew.

These files do not fulfill the requested final electrical schematic or PCB-layout deliverables. Empty ERC/DRC results would provide no design confidence and are not represented as acceptance evidence. No Gerbers or placement files have been exported.

The native concept drawings retain the earlier revision 0.2 annotations. Current electrical acceptance bands and mechanical freedom are defined in the current `../docs/requirements.md`; the old combined ±2% band and fixed study shape are superseded. No electrical placement is authorized by this annotation-only update.

## Current revision0.3 review

Open [iteration3_review/README.md](iteration3_review/README.md) for the latest annotation-only native schematic and board-envelope files, plus inspected PDF exports. They correct stale numerical proposals on the older study. The original open study/history/lock files were preserved. Electrical placement remains held by the current confidence review.

## Selected six-phase electrical draft

The user reviewed the reports and authorized schematic development. [selected_six_phase/README.md](selected_six_phase/README.md) now links the populated90-symbol power-stage sheet and inspected PDF. This supersedes the earlier statement that all KiCad files are annotation-only. Controller/bias/bulk/fault circuits and footprints remain incomplete; no PCB or manufacturing release is represented.

## Latest integrated electrical draft

[Four-sheet integrated_six_phase project](integrated_six_phase/README.md) supersedes the power-stage-only draft for current development. It contains 196 components, three TI controllers, clock/reset and auxiliary supplies. Exported connectivity checks pass and ERC has no errors/warnings. Compensation/transient and bootstrap-bias qualification fail or remain open; all footprints are blank. No routed PCB or manufacturing release exists. Earlier files and the user's open history/lock files are preserved.
