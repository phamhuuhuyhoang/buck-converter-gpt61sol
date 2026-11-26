# Fabricator and assembler review inputs

The current source uses an eight-layer, nominal 2.0 mm board. The drill report shows 552 standard through vias, including 93 at 0.25 mm, plus the component drill set and four 3.2 mm NPTH mounting holes. The smallest vias give an 8:1 thickness-to-drill ratio at nominal thickness and 8.8:1 at 2.2 mm. The board uses tented through vias outside component pads. Keep the construction free of microvias, blind/buried vias, filling and capping.

The 35 µm reference construction passes the updated KiCad geometry rules. Sierra Circuits is the closest published fit. PCBWay and JLCPCB have vendor-specific findings. Finished copper per layer, drill and plating tolerances, actual clearance, finished board thickness, solder mask, hole wall clearance and press-fit or bolt interfaces still require a construction-specific review. The Gerber job's automatically populated construction values are review defaults. [Fabricator DFM comparison and DRC results](vendor_drc/REPORT.md)

Review component land patterns against maker drawings, including the 6 mm round holes for large flat-wire inductor terminals. Confirm assembler rotations and polarity against front and back placement, as well as insertion order for the through-hole capacitors, inductors and power collectors. Check assembly and fixture tool access in the custom mechanical STEP. Release CAM, positions and BOM together from one source revision after the remaining ECOs.

[Native track-width inventory](copper_width_inventory.json) lists each routing layer and the nets using segments below the 6 mil comparison. The inventory applies that width only as a sensitivity. Fix the layer-specific rules from the actual accepted copper construction before modifying traces.
