"""Regression fixture: legal-angle zigzag, foreign obstacle, branch and locked path.
Run with KiCad Python. Native rule verification is a separate CLI invocation.
"""
import pcbnew as p
import json,subprocess,sys,tempfile,shutil
from pathlib import Path
R=Path(__file__).resolve().parent;D=Path(tempfile.mkdtemp(prefix='buck-routing-test-'));b=p.BOARD()
def point(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
for a,c in zip([(5,5),(45,5),(45,20),(5,20)],[(45,5),(45,20),(5,20),(5,5)]):
 e=p.PCB_SHAPE(b);e.SetShape(p.SHAPE_T_SEGMENT);e.SetStart(point(a));e.SetEnd(point(c));e.SetWidth(p.FromMM(.05));e.SetLayer(p.Edge_Cuts);b.Add(e)
def route(net,points,locked=False):
 n=p.NETINFO_ITEM(b,net);b.Add(n);ts=[]
 for i,v in enumerate([points[0],points[-1]]):
  f=p.FOOTPRINT(b);f.SetReference(net+str(i));b.Add(f);a=p.PAD(f);a.SetNumber('1');a.SetAttribute(p.PAD_ATTRIB_SMD);a.SetShape(p.PAD_SHAPE_RECT);a.SetSize(point((.25,.25)));a.SetPosition(point(v));ls=p.LSET();ls.AddLayer(p.F_Cu);a.SetLayerSet(ls);a.SetNet(n);f.Add(a)
 for a,c in zip(points,points[1:]):
  t=p.PCB_TRACK(b);t.SetStart(point(a));t.SetEnd(point(c));t.SetLayer(p.F_Cu);t.SetWidth(p.FromMM(.15));t.SetNet(n);t.SetLocked(locked);b.Add(t);ts.append(t.m_Uuid.AsString())
 return ts
zig=route('LEGAL_135_ZIG',[(10,10),(10.2,10),(10.4,10.2),(10.6,10.2),(10.8,10)])
locked=route('LOCKED',[(10,15),(10.2,15),(10.4,15.2),(10.8,15)],True)
route('BRANCH',[(20,10),(20.2,10.2),(20.4,10),(22,10)])
n=next(x for x in b.GetNetInfo().NetsByNetcode().values() if x.GetNetname()=='BRANCH');t=p.PCB_TRACK(b);t.SetStart(point((20.4,10)));t.SetEnd(point((20.4,12)));t.SetWidth(p.FromMM(.2));t.SetLayer(p.F_Cu);t.SetNet(n);b.Add(t)
route('BLOCKED',[(30,10),(30,10.5),(31,10.5),(31,10)])
route('OBSTACLE',[(30.5,9.8),(30.5,10.1)])
route('ACUTE',[(38,10),(41,10),(38,11.2)])
route('SHORT',[(10,18),(12,18),(12.2,18.1),(14,18.1)])
route('DUPLICATE',[(25,17),(26,17),(25,17)])
fixture=D/'fixture.kicad_pcb';p.SaveBoard(str(fixture),b)
native=D/'native.kicad_pcb';shutil.copyfile(fixture,native)
shutil.copyfile(R.parent.parent/'design-history/kicad/controller_cell_review/controller_cell.kicad_pro',native.with_suffix('.kicad_pro'))
shutil.copyfile(R.parent.parent/'design-history/kicad/controller_cell_review/controller_cell.kicad_dru',native.with_suffix('.kicad_dru'))
subprocess.run([sys.executable,str(R/'routing_quality.py'),str(fixture),str(D/'results'),'--apply'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
d=json.loads((D/'results/cleanup.json').read_text());names={q['net'] for q in d['changes']}
assert 'LEGAL_135_ZIG' in names,'Legal-angle zigzag was not removed'
assert 'LOCKED' not in names and d['locked_segments_preserved']==len(locked),'Locked geometry changed'
assert any(q['net']=='BLOCKED' and q['foreign_obstacles'] for q in d['constrained_local_candidates']),'Obstacle was not detected'
assert any(q['net']=='ACUTE' for q in d['acute_junctions_outside_lands']),'Custom acute-corner check missed the fixture'
# Branch junction must survive as a chain end.
for q in d['changes']:
 if q['net']=='BRANCH':assert [20.4,10.] in [q['new_polyline_mm'][0],q['new_polyline_mm'][-1]]
subprocess.run([sys.executable,str(R/'repair_acute_entries.py'),str(fixture),str(D/'results')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
probe="import pcbnew as p,json; b=p.LoadBoard("+repr(str(fixture))+"); print(json.dumps(sum(t.GetNetname()=='DUPLICATE' for t in b.GetTracks())))"
assert json.loads(subprocess.check_output([sys.executable,'-c',probe],stderr=subprocess.DEVNULL))==1,'Duplicate branch leg was lost'
result={'fixture_directory':str(D),'legal_135_degree_zigzag_detected_and_removed':True,'locked_segments_preserved':True,'foreign_obstacle_blocks_shortcut':True,'branch_junction_preserved':True,'native_rule_fixture_board':str(native),'native_fixture_note':'Contains intentional dangling tracks and acute corner; native reports are expected to contain these types.'}
result.update(custom_acute_corner_detected=True,duplicate_branch_leg_retained=True)
(R/'results/regression.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
