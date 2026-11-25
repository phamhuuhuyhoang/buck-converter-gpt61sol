# Routing-quality gap closure

**Historical checkpoint:** [step 11](../step11/strict_45_and_slivers.md) supersedes this free-angle cleanup with strict octilinear routing and an area-based gap check. It also corrects the earlier native rule syntax/loading issue. The old verifier entry point forwards to the current gate; measurements below describe the prior checkpoint.

November 24, 2026. Both the full board and two-phase cell were updated. This
revision removes raster staircases, short redundant jogs, overlapping pad/via
entries and acute backtracks, including the GH3 gate-resistor example. Efficiency
optimization remains deferred. Electrical integration and manufacturing release
remain on HOLD.

| Saved geometry | Before | After |
|---|---:|---:|
| Full-board straight segments | 5,591 | 1,885 |
| Full-board native track arcs | 13 | 13 |
| Full-board through-vias | 482 | 480 |
| Cell straight segments | 1,051 | 318 |
| Cell through-vias | 110 | 110 |

The two removed signal vias on CLK_B and AUX5 had become redundant single-layer
contacts after land-entry cleanup. All remaining via positions, diameters, drills,
layer pairs and process modes are unchanged. An independent before/after snapshot
also confirms all 287 full-board footprints, all 55 cell footprints, and all 16
locked full-board sense tracks are unchanged. No microvias, blind/buried vias,
via-in-pad, filling or capping were introduced.

## Inspection files

- [Updated full-board PCB](../../kicad/layout_review/buck_integrated.kicad_pcb),
  [top drawing](../../kicad/layout_review/layout_top.pdf),
  [eight copper layers](../../kicad/layout_review/layout_copper_layers.pdf).
- [Updated cell PCB](../../kicad/controller_cell_review/controller_cell.kicad_pcb),
  [top drawing](../../kicad/controller_cell_review/controller_cell_top.pdf),
  [eight copper layers](../../kicad/controller_cell_review/controller_cell_copper.pdf).
- GH3 trace detail: [before](../../analysis/step10/results/routing_gh3_before.png)
  and [after](../../analysis/step10/results/routing_gh3_after.png).
  These are exact CAD-derived F.Cu trace/pad/via views with pours hidden, not
  simulations. Native layer PDFs include filled copper.

## Required routing acceptance gate

Native clearance/connectivity DRC alone is insufficient. Both projects now also
declare supplemental 90-degree minimum track-angle and 0.25 mm minimum segment
review warnings. These are engineering review thresholds, not fabricator limits.
**The installed KiCad did not report angle/length warnings on the deliberately
bad native fixture. Do not rely on these declarations as the acceptance gate.**
The independent geometry check is mandatory and has its own failure exit code.

Run on the Mac:

```sh
/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node analysis/step10/verify.mjs
```

The verifier runs native DRC on both boards, full-system schematic parity on the
full board, the independent routing checks, existing power/sense/process checks,
and regression fixtures. It rejects findings rather than adding DRC exclusions.
It writes [verification.json](../../analysis/step10/results/verification.json)
with board hashes; changing copper requires a fresh run.

The independent check constructs homogeneous-width chains ending at actual
branches, width transitions, arcs, locked tracks and pad/via anchors. It searches
for clearance-safe straight shortcuts within a 0.5 mm maximum deviation corridor,
preserving external same-net contacts. It separately lists all straight segments
shorter than 0.25 mm, including ones inside pad/via regions, and flags acute
two-track junctions outside same-net lands. Cleanup uses 0.150001 mm foreign-copper
clearance and 0.250001 mm clearance to NPTH pads, followed by actual native DRC.
Vias and pads never move during chain smoothing. Land-entry normalization centers
unlocked endpoints already inside their same-net land when clearance permits.

Acute-entry repair additionally removes overlapping duplicate legs and validates
branch continuity with native DRC. During the first trial, deleting both copies
of two duplicate legs opened branches; retaining one physical leg resolved those
opens. That failure is now covered by a duplicate-branch regression test. The
saved final board has zero opens. Regression tests also check legal-angle zigzag
removal, foreign-obstacle rejection, acute-corner detection, locked-track
preservation and branch-junction preservation.

This is a local routing audit, not an exhaustive global router or a proof that
every possible detour is absent. It does not classify every multi-branch angle,
qualify fine-pitch escapes or replace visual and electrical review. The current
register retains 40 full-board and two cell segments below 0.25 mm, plus 277 and
37 obstacle/contact-constrained local candidates respectively. Those entries are
listed with coordinates and contact/obstacle IDs in the routing audit JSONs;
they are not hidden by blanket courtyard exemptions or DRC exclusions. Some
acute centerline joins remain inside same-net lands, where the land absorbs the
vertex; the audit explicitly records those rather than counting them as exposed
trace corners.

## Final verification

| Check | Full board | Cell |
|---|---:|---:|
| Native DRC findings / open connections | 0 / 0 | 0 / 0 |
| Schematic parity issues | 0 | Subset only |
| Pad/net checks against schematic | 892 | 191 |
| Direct filled-power continuity tests | 38 | 10 |
| Locally simplifiable segments under defined policy | 0 | 0 |
| Acute two-track junctions outside same-net lands | 0 | 0 |
| Audited acute filled-pour features | 0 | 0 |
| Protected sense tracks unchanged | 16 | Not applicable |

The 357 functional pin/net checks and six shunt-series tests still pass. The
cell's reserved ground/input planes remain free of foreign signal tracks.
All direct power tests use filled polygons; a narrow signal-track bridge cannot
substitute for a missing power island. Their pass result establishes continuity,
not current capacity. The copper-outline audit considers corners with adjacent
edges at least 0.05 mm long and angles at or below 45.01 degrees.

Evidence: [full-board routing audit](../../analysis/step10/results/full/routing_quality.json),
[cell routing audit](../../analysis/step10/results/cell/routing_quality.json),
[fixed-geometry comparison](../../analysis/step10/results/fixed_geometry_comparison.json),
[full power tests](../../analysis/step10/results/full/power_island_checks.json),
[cell power tests](../../analysis/step10/results/cell/cell_power_paths.json),
[regression results](../../analysis/step10/results/regression.json).
Per-pass cleanup records retain changed coordinates and removed segment IDs.

## Remaining electrical and release work

The [step 9 layout/electrical holds](../step9/layout_rework.md) remain: full-board
TI layout restructuring, gate/return parasitics, ground-domain/remote-feedback
integration, bias and bootstrap sequencing, transient settling, autonomous
protection, current/thermal/density validation, dual-manufacturer qualification,
and fabricator/assembler approval. The cell is still a 55-component geometric
subset, not an operable standalone converter. This revision issues no fabrication
or energizing release.
