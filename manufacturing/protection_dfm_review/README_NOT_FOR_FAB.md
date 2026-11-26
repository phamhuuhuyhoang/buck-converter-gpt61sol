# LTC3890 protection revision DFM review

Engineering review. Fabrication, assembly and energizing are on hold. Source is the current KiCad protection revision in [kicad/ltc3890_protection](../../kicad/ltc3890_protection/README.md).

- CAM includes all eight copper layers, masks, paste, silkscreen, board outline, drills and the IPC-D-356 electrical test netlist. The Gerber job's stack defaults require replacement with the approved fabricator construction.
- Assembly includes a reference-level engineering BOM and native placement exports. Parts approval, approved alternates, component orientation and assembler rotation convention remain open. Test points are exposed pads and need no fitted parts.
- The off-board 150 A Class T fuse and holder are included in the [input harness schematic and BOM](assembly/input_harness/README.md). Mount the fuse at the source end of the converter branch.
- Mechanical includes the custom busbars, bonded-fin heatsink, bare board STEP, 56 rear probe envelopes and the nominal interference results. The oversized concept remains subject to fixture, thermal and packaging qualification. [Mechanical design](mechanical/DESIGN.md)
- Verification includes ERC, DRC with schematic parity and the three-fabricator comparison for this snapshot. [Fabricator DFM comparison and DRC results](verification/vendor_drc/REPORT.md)
