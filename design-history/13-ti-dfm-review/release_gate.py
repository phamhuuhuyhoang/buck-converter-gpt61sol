"""Fail-closed release register. Exportable CAD is not electrical qualification."""
from pathlib import Path
import os
import csv, hashlib, json, sys
R=Path(__file__).resolve().parents[2];O=R/'design-history/13-ti-dfm-review/results'
cam_dir = Path(os.environ.get('BUCK_TI_DFM_DIR', R/'manufacturing/dfm_review'))
def read(s):return json.loads((R/s).read_text())
board=R/'design-history/kicad/layout_review/buck_integrated.kicad_pcb'
sha=hashlib.sha256(board.read_bytes()).hexdigest()
v=read('design-history/11-strict-45-routing/results/verification.json')['boards'][0]
assert v['board_sha256']==sha
assert all(v[k]==0 for k in ['native_DRC_findings','open_connections','schematic_parity','off_45_segments','track_arcs','small_enclosed_gaps','unanchored_small_islands','exposed_acute_two_track_junctions','acute_filled_copper_features','power_pour_sense_bypasses'])
cam=read(cam_dir/'cam_checks.json'); assert cam['board_sha256']==sha and cam['native_exports_consistent']
placement=read(cam_dir/'assembly/placement_checks.json'); assert placement['source_PCB_sha256']==sha
rows=list(csv.DictReader((R/'design-history/kicad/layout_review/review_bom.csv').open()))
missing_primary=[q['reference'] for q in rows if not q['MPN_A'] or q['MPN_A']=='TBD' or 'TBD' in q['MPN_A'] or 'family' in q['MPN_A'].lower()]
missing_alt=[q['reference'] for q in rows if not q['candidate_MPN_B'] or q['candidate_MPN_B']=='TBD']
qualified=sum(q['procurement_release']=='RELEASED' for q in rows)
gates=read('design-history/13-ti-dfm-review/release_evidence.json')['gates']
assert len({g['id'] for g in gates})==len(gates)
for g in gates: assert (R/g['evidence']).is_file(),g['id']
requirements=read('docs/requirements.json')
manufacturer_required='simulation_requirements' in requirements
manufacturer_transient_pass=False
if manufacturer_required:
    manufacturer_transient_pass=read('design-history/14-load-ovp-and-ti-models/results/verification.json')['exact_controller_manufacturer_transient_requirement_satisfied']
ready=all(g['passed'] for g in gates) and qualified==len(rows) and not missing_primary and not missing_alt and placement['machine_rotation_and_pickup_origin_approval'] and cam['approved_stackup'] and cam['independent_CAM_connectivity_extraction'] and (not manufacturer_required or manufacturer_transient_pass)
out=dict(board_sha256=sha,CAD_geometry_and_connectivity_gate_pass=True,manufacturing_export_consistency_pass=True,
         fabrication_ready=ready,assembly_ready=ready,energizing_release=False,
         manufacturer_controller_transient_required=manufacturer_required,manufacturer_controller_transient_requirement_pass=manufacturer_transient_pass,
         sourcing=dict(schematic_inventory_rows=len(rows),qualified_rows=qualified,missing_or_nonexact_primary_rows=len(missing_primary),missing_exact_alternate_rows=len(missing_alt),missing_primary_references=missing_primary),
         engineering_gates=gates,release='RELEASED' if ready else 'HOLD',
         note='The review bundle contains native CAM exports for inspection only. No fabrication/assembly order or2kW operation is authorized by this register.')
(O/'release_readiness.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['engineering_gates','sourcing']},indent=2))
print('Qualified inventory rows:',qualified,'/',len(rows),'; missing exact primary:',len(missing_primary),'; missing exact alternate:',len(missing_alt))
if '--require-release' in sys.argv and not ready:
    print('Release refused: '+', '.join(g['id']+' '+g['name'] for g in gates if not g['passed']),file=sys.stderr)
    sys.exit(2)
