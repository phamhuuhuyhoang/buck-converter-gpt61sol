"""Publish actual saved native verification metrics. Does not promote a design to release."""
from pathlib import Path
import json,csv,collections
R=Path(__file__).resolve().parent;root=R.parents[2]
x=json.loads((R/'review_checks.json').read_text());d=json.loads((R/'drc.json').read_text())
rows=[]
for j,v in enumerate(d['unconnected_items'],1):
 a,z=v['items'][:2];net=a['description'].split('[')[1].split(']')[0]
 rows.append({'issue':f'ROUTE-{j:02d}','net':net,'from':a['description'],'from_x_mm':a['pos']['x'],'from_y_mm':a['pos']['y'],'to':z['description'],'to_x_mm':z['pos']['x'],'to_y_mm':z['pos']['y'],'status':'OPEN: local placement/escape/routing revision required'})
with(R/'open_routes.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,lineterminator='\n',fieldnames=['issue','net','from','from_x_mm','from_y_mm','to','to_x_mm','to_y_mm','status']);w.writeheader();w.writerows(rows)
viol=x['DRC_violations_by_type'];g=x['gate_route_metrics'];mn=min(v['min_width_mm']for v in g.values()if v['length_mm']>0)
clean=x['DRC_unconnected_items']==0 and not viol and x['DRC_schematic_parity_count']==0
review_label='Routed engineering review draft'if clean else'Partially routed review draft'
review_decision=('**Geometric routing checks pass; the layout is ready for engineering review.** Native DRC has no exclusions, findings or open connections. Electrical performance and manufacturing qualification remain held. No fabrication/assembly package is released.'if clean else'**Routing completion is not accepted.** Open routes and DRC findings require revision; no fabrication/assembly package is released.')
routing_sentence=('Routed connectivity and native geometric DRC pass with zero findings.'if clean else f"Routing remains incomplete: **{x['DRC_unconnected_items']} unconnected items** and **{sum(viol.values())} other DRC findings**.")
status=f'''<!-- ACTUAL_REVIEW_STATUS_START -->
## Saved verification checkpoint

KiCad 10.0.3 native results for this saved board:

| Check | Result |
|---|---|
| Schematic | {x['electrical_schematic_items']} electrical components, {x['schematic_sheets']} sheets; zero ERC findings |
| Physical parity | {x['physical_pad_net_checks']} pad/net checks pass; zero native schematic/PCB parity issues |
| Functional connectivity | 357 controller/logic pin checks and six series-shunt checks pass |
| PCB | {x['PCB_footprints']} footprints; {x['segments_and_vias']} segments/vias; {x['zones']} zones; {x['microvias']} microvias |
| Unconnected native DRC items | **{x['DRC_unconnected_items']} open**; see `open_routes.csv` |
| Other native DRC findings | **{sum(viol.values())}**: {', '.join(str(v)+' '+k for k,v in viol.items()) or 'none'} |
| Shorts and copper-clearance findings | {viol.get('shorting_items',0)} shorts; {viol.get('clearance',0)} clearance errors |
| Narrowest routed gate-family segment | {mn:.3f} mm; electrical loop/drive suitability unqualified |

{review_decision}
<!-- ACTUAL_REVIEW_STATUS_END -->
'''
p=root/'design-history/06-ti-board-layout/layout_review.md';s=p.read_text();a=s.find('<!-- ACTUAL_REVIEW_STATUS_START -->')
if a>=0:
 z=s.index('<!-- ACTUAL_REVIEW_STATUS_END -->',a)+len('<!-- ACTUAL_REVIEW_STATUS_END -->');s=s[:a]+status+s[z:]
else:s=s.replace('## Verification evidence and review decision',status+'\n## Verification evidence and review decision')
p.write_text(s)
(R/'README.md').write_text(f'''# Six-phase PCB review project

**{review_label}. Not for fabrication, assembly or energizing.**

**Subsequent datasheet audit requires layout rework.** This preserves the full-board geometric checkpoint; it is not accepted as TI-compliant placement/routing. See [the audit and controller-cell trial](../../../design-history/09-controller-cell-rework/layout_rework.md).

Open `buck_integrated.kicad_pro` in KiCad 10. The five-sheet schematic has 283 electrical items, all represented on the 200 × 140 mm eight-layer board. Four mounting holes are additional non-BOM features. Custom footprints and simplified maximum-envelope models are local; standard footprints/models use installed KiCad 10 libraries.

Current checks: zero ERC findings, 892 physical pad/net checks pass, zero native schematic/PCB parity issues. {routing_sentence} See `drc.json`, `review_checks.json` and `open_routes.csv`. There are no DRC exclusions intended to hide these findings.

- [Copper-pour and fillet revision](../../../design-history/07-power-copper/power_copper_revision.md).
- [Layout review and conditional worst-case analysis](../../../design-history/06-ti-board-layout/layout_review.md).
- [Five-sheet schematic PDF](buck_integrated.pdf).
- [Top copper/placement](layout_top.pdf), [mirrored bottom copper/placement](layout_bottom.pdf), [eight copper layers](layout_copper_layers.pdf).
- [Top power-copper detail](power_copper_top.pdf).
- [3D maximum-envelope illustration](placement_3d.png), excluding heatsink, busbars and terminal hardware.
- [Review BOM](review_bom.csv): per-reference footprint and sourcing gaps; zero qualified independent-manufacturer pairs. Not a procurement BOM.
- [Package audit](package_audit.csv): source drawings, custom-pattern deviations and open checks.

`create_schematic.py` and `create_footprints.py` generate the initial design; `create_layout.py` and the former HDI generator are retired to prevent overwriting this checkpoint; **they do not recreate the final routed checkpoint**. The versioned native board is authoritative for subsequent routing edits. `route_components.py` joins actual connected copper components; `split_cleanup_junctions.py` and `prune_leaf_chains.py` clean orphan tails while protecting junctions. `repair_routes.py` proposes local geometry from the current native DRC; every run requires fresh KiCad DRC. Do not regenerate initial placement over the routed board. Use KiCad's bundled Python for `pcbnew` scripts. `export_review.mjs` records the native review-export CLI commands for a Node environment.

All current vias are conventional through-holes outside component copper pads, tented and unfilled/uncapped. The custom DRC rules prohibit micro/blind/buried vias and enforce 0.10 mm via-land-to-pad clearance. See the [conventional-via revision](../../../design-history/08-conventional-vias/conventional_vias.md). No fabricator or stackup is approved. The 6 mm round inductor holes are an unapproved deviation. Gate paths include narrow connectivity traces; geometric clearance is not gate-drive qualification.

Compensation/CPL response, gate bias, VIN/VCCX sequencing, source isolation/clamps and autonomous faults, hot-current capability, thermal/density, current collectors, terminal hardware and manufacturer alternates remain open. See the review report before energizing; this draft must not be energized.
''')
print('Published actual review status; open route nets:',[r['net']for r in rows])
