"""Adopt only the reviewed drill ECO, with exact old/new via comparisons."""
from pathlib import Path
import hashlib, json, subprocess, sys
R=Path(__file__).resolve().parents[2]
board=R/'design-history/kicad/layout_review/buck_integrated.kicad_pcb'
candidate=Path(sys.argv[1]); out=R/'design-history/13-ti-dfm-review/results'
py='/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3'
snapshot=R/'design-history/10-routing-cleanup/snapshot_fixed_geometry.py'
for name,path in [('before',board),('after',candidate)]:
    subprocess.run([py,str(snapshot),str(path),str(out/(name+'_geometry_snapshot.json'))],check=True,capture_output=True)
old=json.loads((out/'before_geometry_snapshot.json').read_text())
new=json.loads((out/'after_geometry_snapshot.json').read_text())
assert old['footprints']==new['footprints']
assert old['locked_tracks']==new['locked_tracks']
record=json.loads((out/'via_drill_eco.json').read_text())
assert hashlib.sha256(board.read_bytes()).hexdigest()==record['baseline_sha256']
expected=json.loads(json.dumps(old['vias']))
for edit in record['changes']:
    q=expected[edit['uuid']]
    assert q['width']==450000 and q['drill']==200000
    q['width']=550000; q['drill']=250000
assert expected==new['vias'], 'An unapproved via property changed'
def digest(q):
    return hashlib.sha256(json.dumps(q,sort_keys=True,separators=(',',':')).encode()).hexdigest()
refpath=R/'design-history/11-strict-45-routing/fixed_geometry_reference.json'
ref=json.loads(refpath.read_text())
assert digest(old['vias'])==ref['full']['vias_sha256']
ref['full']['via_geometry_ECO']={
    'baseline_commit':'bdfec1b',
    'old_vias_sha256':ref['full']['vias_sha256'],
    'proof':'design-history/13-ti-dfm-review/results/via_adoption.json',
    'scope':'Exactly thirteen 0.20/0.45 mm through vias become 0.25/0.55 mm; every other via property and all via positions remain identical.'}
ref['full']['vias_sha256']=digest(new['vias'])
refpath.write_text(json.dumps(ref,indent=2)+'\n')
board.write_bytes(candidate.read_bytes())
record.update(adopted_board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),
              exact_via_property_comparison_pass=True,
              component_pad_placement_and_locked_paths_unchanged=True,
              routing_proof='design-history/13-ti-dfm-review/results/candidate/via_clearance_routes.json',
              footprint_geometry_sha256=digest(new['footprints']),
              updated_via_geometry_sha256=digest(new['vias']))
(out/'via_adoption.json').write_text(json.dumps(record,indent=2)+'\n')
print('Adopted reviewed drill/land ECO and refreshed only its fixed-via fingerprint.')
