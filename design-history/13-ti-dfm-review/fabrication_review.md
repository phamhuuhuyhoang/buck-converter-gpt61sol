# Manufacturing review and fault-energy checkpoint

November 24, 2026. **Engineering review package available; fabrication, assembly
and energizing release remain HOLD. This is not a fabrication-ready converter.**

The current PCB is `design-history/kicad/layout_review/buck_integrated.kicad_pcb`. It now uses
0.25 mm / 0.55 mm instead of 0.20 mm / 0.45 mm for thirteen through vias. The
remaining 365 / 72 / 30 vias retain0.30 / 0.35 / 0.40 mm drills. All 480 via centres,
net assignments, layer spans, tenting and unfilled/uncapped construction remain
unchanged. There are no laser, blind, buried or in-pad vias. Components, lands,
outline and locked measurement paths remain fixed.

Four unlocked tracks—COMP_SHARED, PG1, RES1 and SW1—needed clearance rerouting
around the enlarged lands. They retain their endpoints, width, layer and net;
every replacement is horizontal, vertical or exactly45°. The 13 edits and four
route replacements have explicit before/after records in
`design-history/13-ti-dfm-review/results/via_adoption.json` and
`design-history/13-ti-dfm-review/results/candidate/via_clearance_routes.json`.

## Real fabricator comparison and its limits

[PCBWay's published capabilities](https://www.pcbway.com/capabilities.html)
list0.20 mm holes up to 1.6 mm board thickness,0.25 mm up to 2.0 mm, nominal
normal-process aspect ratio≤8, and 0.15 mm annular rings in the general table.
The ECO reduces the nominal maximum via aspect ratio from 10:1 to 8:1 and raises
the affected nominal annulus from 0.125 to 0.150 mm. Native rules now enforce
those drill and annulus floors. Negative fixtures independently prove that a
0.20 mm hole and 0.10 mm annulus fail, while0.25 / 0.55 mm passes.

**This compares the drill geometry only.** The same capability page has separate
copper-weight-dependent widths, spacings, annuli and mask limits. Its 70 µm
copper process calls for wider spacing than the board's0.15 mm electrical rule.
The comparison therefore does not approve a heavy-copper stackup. Hole/tool
diameter, plating, registration and thickness tolerance also require actual DFM
confirmation. At 2.2 mm total thickness, for example, a 0.25 mm hole has 8.8:1 ratio.
No board-house order, quotation, DFM approval or stackup acceptance has occurred.

The PCB has **no explicitly approved material stackup**. KiCad's exported job
file fills this absence with default FR4,35 µm copper and evenly divided
dielectrics. Those defaults are preserved as export evidence, not released
manufacturing requirements. In particular, do not substitute thicker power
copper without revisiting spacing, annulus, resin fill and thermal/current paths.

## CAM and assembly exports

`manufacturing/dfm_review` contains:

-15 X2 Gerbers: eight copper, two mask, two paste, two silkscreen, one outline.
-Separate PTH /NPTH Excellon files:618 / 4 hits, plus drill maps and report.
-An IPC-D-356 netlist with reversible reference/net aliases.
-281 CAD position records:214 SMT,61 THT and 6 unfitted power-interface landings.
-Native KiCad project and local libraries, schematic/layout drawings,
  unqualified inventory/BOM, analysis reports, release register and checksums.

The export check verifies all 892 electrical pad records,480 vias and 4 NPTH
records back to the PCB by reference, pin, net and coordinates. Native placement
X/Y, rotation, value and side also round-trip against the actual board.
JAUX1/2 are bare auxiliary test pads and are excluded from position files; four
mounting holes are also excluded. Power landings are not selected rated hardware.
Assembler pickup origins, rotation transforms, polarity instructions, stencil
and heavy-component solder processes remain unapproved.

A native IPC-D-356 export silently truncated long reference names. That collides
for, among others, CIBULK1/2 and RGOFFLA1/2. Native net-name conversion also changes
generated names such as `Net-(RSA6-Pad2)`. The reviewed netlist is instead exported
from a temporary board with 46 reversible short reference aliases and 25 ASCII net
aliases. The design PCB, Gerber attributes and assembly files keep their original
names. The alias maps must accompany the test netlist. There are no unresolved
identity/coordinate mismatches in the reviewed export.

These are **consistency checks**, not independent CAM extraction of etched copper
or board-house DFM acceptance. The zip is deliberately named
`buck_2kw_DFM_REVIEW_NOT_FOR_FAB.zip`.

## Before-placement fault analysis

TI's LM5143A-Q1 EN1/EN2 pin descriptions explicitly qualify low-IQ shutdown:
both EN pins must be disabled **and no SYNC signal may remain at DEMB**. The
current clocks continue after RUN/FAULT disables EN. Consequently, a VIN holdup
calculation that simply assumes the 7 µA shutdown maximum is invalid for this
wiring. EN also does not remove the requirement that VIN stay above external
VCCX at all times. The next bias ECO must coordinate a gated/discharged VCCX
rail, hardware EN inhibit and positive SYNC inhibition; bounded timing and gate
drive must pass before that circuit is placed. No speculative bias circuit has
been added to the current PCB.

The new [LTspice deck](spice/local_energy_hs_short.cir)
screens a failed-short high-side MOSFET after **instantaneous removal of external
source drive**. A 1.2 µH phase inductor starts at zero current; other phases
contribute no energy. A generic low-side diode clamps the switch node and a
200 W CPL consumes output energy. Initial output is6.4375 V, the allowed ramp
maximum. This is an isolated fault subsystem, not a full converter model.

The 54 cases combine 20.925 / 24.075 V input;1.056 / 1.584 / 1.872 mF input capacitance;
66.3552 / 103.68 / 155.52 mF output capacitance; and 0.6 / 3 / 10 mΩ series resistance.
Capacitor cold/lifetime factors and total impedance are conditional screening
assumptions, not approved component guarantees. Local input energy is0.231–0.543 J.
Only 0.0268–0.0629 J raises the selected output capacitance from 6.4375 to 6.5 V.

LTspice completes all 54 cases without warnings, observations or failed
measurements. Output peaks range **6.5743–7.3871 V**. Initial-energy measurements
match the analytic values; all simulated peaks stay below the corresponding
lossless energy ceiling. Every case exceeds the **illustrative**6.5 V screen.
The simulation excludes bench output capacitance and other-phase energy, so this
range is not a full-system upper/lower bound or a prediction of actual hardware.

**6.5 V has not been specified by the user as a fault limit.** The design needs
the load's maximum fault voltage and permissible duration to choose and verify
output protection. An input disconnect upstream of the local capacitor bank
alone cannot be assumed to protect that load against a shorted high-side switch.
The 3 kW /150 A /10 µs bench settings do not specify its stored output energy.

## Release gate and next engineering order

The latest full-board and cell native DRC/open/parity checks pass with zero
findings. Extended direction, enclosed-gap, island, exposed-corner and Kelvin
pour-boundary checks pass. All 38 main and 10 cell direct power-pour tests pass.
The 283 / 55 component values and 361 functional pin/net checks pass. These results
do not close engineering acceptance.

The current [worst-case analysis](current_worst_case_analysis.md) consolidates
the numerical results and their limits. Seven engineering gates remain open in
`design-history/13-ti-dfm-review/results/release_readiness.json`. Current inventory has 0 / 283
qualified rows,173 missing/nonexact primary entries and 275 missing exact alternate
entries. The existing CPL proxy has 64 / 64 failures; the ground/drive, bias,
protection and complete natural-convection mechanical design remain unresolved.

Continue in this dependency order:

1. Establish load fault-voltage/duration acceptance and source energy boundaries;
   design the sequenced bias/SYNC/EN subsystem and autonomous fault protection.
2. Integrate local driver returns with a valid shared-control ground architecture,
   extract parasitics and revise compensation against CPL ramps and 1.7% static reserve.
3. Complete hot current/thermal calculations, collectors and natural-convection
   packaging within775.719 cm³; the current stacked sink proposal does not fit.
4. Freeze exact parts/qualified alternate variants and manufacturer land patterns,
   then select an actual copper/dielectric/plating construction and complete DFM.
5. Reroute affected circuitry, rerun electrical/native/extended/CAM checks, complete
   assembly/mechanical/test instructions, and issue a new reviewed release package.

Run `node design-history/13-ti-dfm-review/verify.mjs` for the current combined gate. It also proves
that `release_gate.py --require-release` refuses this unresolved design. Step12's
value-only copper invariant is historical and intentionally no longer describes
this drill/land/routing ECO. Do not bypass it to turn a CAD pass into a release.

Primary references: [TI LM5143A-Q1](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf),
[TI CSD18510Q5B](https://www.ti.com/lit/ds/symlink/csd18510q5b.pdf),
[TI TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf),
[PCBWay capabilities](https://www.pcbway.com/capabilities.html).
