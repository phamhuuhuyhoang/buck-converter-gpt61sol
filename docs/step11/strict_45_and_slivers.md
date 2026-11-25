# Strict 45-degree routing and small-area copper-gap DRC

The subsequent [step 12 feedback-value ECO](../step12/feedback_and_electrical_readiness.md) updates two resistor values and electrical checks while preserving this copper geometry. Use the step 12 verifier for the current combined gate.

November 24, 2026. Both saved boards have been rerouted with exact horizontal,
vertical or ±45-degree straight track segments. There are no free-angle track
segments or track arcs. Rounded **zone** contours remain; this routing policy
applies to track centerlines. Footprints, pads, vias, nets and component choices
are unchanged. This supersedes the free-angle shortcut policy in step 10.

The GH3 triangle from the user's screenshot was a **0.037206 mm² enclosed empty
gap** between same-net track/via copper. It is gone. The area check also found
four other full-board gaps, on SW6, LOGIC3V3, CLK750K and COMP_SHARED; redundant
loop legs were removed while preserving connectivity. Seven local round material
reliefs remove acute filled-pour tips/notches created by the new routing.

| Geometry check | Full board before | Full board after | Cell before | Cell after |
|---|---:|---:|---:|---:|
| Off-45° straight segments, exact integer coordinates | 1,017 | 0 | 178 | 0 |
| Track arcs | 13 | 0 | 0 | 0 |
| Small enclosed empty gaps under the defined rule | 5 | 0 | 0 | 0 |
| Unanchored copper islands below 0.02 mm² | 0 | 0 | 0 | 0 |

## Review files

- [Full-board PCB](../../kicad/layout_review/buck_integrated.kicad_pcb),
  [top drawing](../../kicad/layout_review/layout_top.pdf),
  [all eight copper layers](../../kicad/layout_review/layout_copper_layers.pdf).
- [Cell PCB](../../kicad/controller_cell_review/controller_cell.kicad_pcb),
  [top drawing](../../kicad/controller_cell_review/controller_cell_top.pdf),
  [all eight copper layers](../../kicad/controller_cell_review/controller_cell_copper.pdf).
- GH3 detail: [before](../../analysis/step11/results/gh3_before.png) and
  [after](../../analysis/step11/results/gh3_after.png). These are CAD-derived F.Cu
  pad/via/trace views with pours hidden for inspection; the native PDFs include
  actual filled copper.
- [Verification manifest](../../analysis/step11/results/verification.json),
  [full-board geometry DRC](../../analysis/step11/results/full/geometry_drc.json),
  [cell geometry DRC](../../analysis/step11/results/cell/geometry_drc.json).

## Two required DRC layers

**Native KiCad DRC:** both `.kicad_dru` files now contain a strict direction
assertion on every straight track, including fine-pitch and pad/via approaches.
It compares start/end coordinates directly; there are no courtyard or net
exemptions. Conventional through-via and via-to-pad rules remain.

The earlier draft rule used `90deg` in a `track_angle` threshold. That syntax was
invalid in the installed build and stopped subsequent rules from loading. The
old native angle/short-segment warning blocks have been removed. Exposed acute
corners and short-segment review are handled by the independent geometry audit,
which distinguishes an exposed corner from a vertex absorbed inside a same-net
land. The new direction assertion uses the installed build's `Start_X/Start_Y`
properties; the documented `Origin_X/Origin_Y` names did not evaluate correctly
in our tests. Both complete production-project rule files are now tested against
known failing and passing fixtures, so silent rule-loading failures are caught.

**Extended geometry DRC:** native rules cannot measure the area of a pocket
bounded jointly by pads, via lands, traces and poured copper. The required
`geometry_drc.py` check unions their actual saved polygons by net and layer,
then checks:

- Enclosed empty copper gaps with area from 0.0000001 through **0.10 mm²**.
- Unanchored copper islands below **0.02 mm²**.
- Every straight track's exact integer-coordinate direction, plus any track arc.
- The companion routing audit rejects acute two-track junctions outside same-net
  lands. The filled-zone audit checks acute outline features with adjacent edges
  at least 0.05 mm long and geometric angles at or below 45.01°.

Via land polygons are solid in the gap union, so drill barrels are not mistaken
for copper-gap defects. Apertures containing actual foreign copper or NPTH
geometry are classified separately as clearance apertures. There are no blanket
footprint/courtyard exclusions. Reports include net, layer, area, coordinates,
outline vertices and boundary item UUIDs when a gap is found.

The area thresholds are **engineering review policy, not fabricator limits**.
Curve polygon approximation is 0.001 mm, so very small reported features require
care with approximation error. This is a nominal CAD check, not etch-process
metrology, a complete open-slot/minimum-web detector, or proof that large routing
loops are absent. The GH3-sized triangle is well above the approximation scale.

## Running the current acceptance gate

Save the PCB with zones refilled, then run from the repository root on this Mac:

```sh
/Applications/ChatGPT.app/Contents/Resources/cua_node/bin/node analysis/step11/verify.mjs
```

The older `analysis/step10/verify.mjs` command forwards to this gate. KiCad's
normal **Inspect → Design Rules Checker** checks directions and ordinary native
rules; it does **not** run the separate area-union check. Both layers are required.
The gate rejects findings with a nonzero exit status and records PCB/rule-file
hashes. It also reruns schematic, pad/net, via-process, sense-path and power-pour
checks. `KICAD_CLI` and `KICAD_PYTHON` can override installed executable paths.

Regression fixtures prove that an entirely 45-degree pad/via/trace triangle still
fails the area check, an arbitrary-angle trace fails the native assertion,
track arcs fail the extended check, and a corrected fixture passes. An intended
foreign-net clearance aperture is excluded, and a via drill is not reported as a
gap. Both full-board and cell rule files undergo the native positive/negative
test. The minimal fixture's intentional single-layer-via warning is separate from
these assertions; the actual design boards have no native findings.

## Final checks and preservation

| Check | Full board | Cell |
|---|---:|---:|
| Native DRC findings / open connections | 0 / 0 | 0 / 0 |
| Full-system schematic parity findings | 0 | Subset only |
| Pad/net checks against schematic | 892 | 191 |
| Direct filled-power continuity tests | 38 | 10 |
| Exposed acute two-track junctions | 0 | 0 |
| Audited acute filled-pour features | 0 | 0 |
| Power-pour bypasses of protected sense legs | 0 | Not applicable |
| Footprint placements/pad geometry unchanged | 287 | 55 |
| Via geometry/process unchanged | 480 | 110 |

The prior 16 locked sense segments form **14 unbranched physical paths**.
Thirteen off-angle locked segments were reshaped; there are now 29 locked
segments. Independent graph checks preserve all original measurement endpoints,
original anchors, path separation, net, layer and width. Every new piece remains
locked, and the filled-copper check finds no bypass outside its measurement pad.
See [sense-path invariants](../../analysis/step11/results/full/fixed_geometry_checks.json).

The 357 functional pin/net checks and six shunt-series tests pass. The cell's
reserved input/ground planes remain free of foreign signal tracks. All vias
remain conventional, tented and outside component solder lands, with no HDI,
filled or capped vias. No component or sourcing substitutions were made.

There are now 3,076 full-board and 530 cell straight segments; the increase from
step 10 replaces arbitrary chords with octilinear bends and preserves tap
anchors. Short-segment registers retain 715 full-board and 102 cell entries below
0.25 mm for inspection; length alone is not a copper-sliver failure, and these
entries are not hidden by DRC exclusions. The current cell gate-family centerline
length is 172.178 mm, reflecting the required routing geometry.

## Release status

Electrical/system and manufacturing release remain **HOLD**. This revision does
not qualify LM5143 gate/return parasitics, full-board TI placement/integration,
bias/bootstrap sequencing, control/transient settling, autonomous protection,
326 A current paths, thermal/density performance or dual-manufacturer sourcing.
The cell is still a 55-component geometric subset, not a standalone converter.
Refer to [step 9 electrical holds](../step9/layout_rework.md). No efficiency
optimization was performed.
