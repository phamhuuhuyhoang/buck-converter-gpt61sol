# Fabrication and assembly questions — unreleased review

Nominal PCB:200×140 mm outline centreline,2.0 mm thick, eight copper layers.
Layer order: F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu.
The job file's200.05×140.05 mm extents include the 0.05 mm outline stroke;
use the routed outline centreline rather than enlarging the board by that stroke.

Only mechanically drilled through vias are permitted. Vias are outside component
copper pads, tented both faces, unfilled and uncapped. No blind/buried/laser vias,
resin/copper filling, copper caps or via-in-pad processing is requested.
Tenting is a mask operation, not copper capping. Confirm feasible tenting yield
for all drill sizes; do not silently substitute a filled/capped process.

The 618 plated holes include480 vias,108 bulk-capacitor lead holes,12 connector/
auxiliary test holes,6 power-interface holes and 12 inductor lead holes.
Four 3.2 mm NPTH holes are separate. Consult the drill report for tool counts.
The native0.25 mm minimum via hole is a nominal design value. Establish actual
finished-hole/tool compensation, plating, annular registration and thickness
tolerances together; the nominal worst aspect ratio is8:1 at 2.0 mm, not a
tolerance-qualified ratio. No exact minimum barrel plating is approved yet.

Published PCBWay drill/annulus comparison is a partial process screen only.
Determine actual laminate, dielectric spacing, finished copper, resin fill,
finish, mask, test standard and warpage acceptance before release. The ordinary
different-net clearance is0.15 mm and via-to-pad physical clearance is0.10 mm.
These are not blanket compliance with heavy-copper etching/mask limits.
Power-current and heat-flow calculations require the final copper/plating data.

The six Würth inductor footprints currently use 6 mm round holes in place of the
manufacturer's5×4.2 mm rectangular proposal. The maximum rectangular lead,
insertion, solder fill, mechanical support and hot-current performance must be
resolved with component/fabrication/assembly data before accepting those lands.
Do not treat a large round hole that clears a lead as an automatically qualified
power joint. The auxiliary inductor is still an unselected footprint envelope.

No final busbar, heatsink, insulation, M5 lug/terminal, fastener/torque or enclosure
drawings exist. The M5 copper features are landing pads; their position records
do not specify a purchasable connector. Preserve the defined Kelvin sense taps
when designing rated current collectors.

SMT paste apertures, controller exposed-pad soldering and heavy THT assembly
require assembler review. Through vias remain outside exposed pads, changing
thermal paths. Machine-specific rotations/pickup origins, capacitor polarity,
reflow/hand/selective-solder sequence, support fixtures and inspection/test
instructions have not been approved. No panel/rails/fiducials have been qualified.

Electrical release is independently blocked by the bias/SYNC, fault-energy,
ground/drive, CPL settling and continuous natural-convection thermal/density
results. DFM acceptance alone would not close those failures.
