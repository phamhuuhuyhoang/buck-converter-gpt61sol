"""Fixtures prove 45-degree routing alone does not prevent a pad/via triangle."""
from pathlib import Path
import pcbnew as p,json,tempfile,subprocess,sys,shutil,math
R=Path(__file__).resolve().parent;D=Path(tempfile.mkdtemp(prefix='buck-strict45-test-'));b=p.BOARD()
def v(x,y):return p.VECTOR2I(round(x*1e6),round(y*1e6))
def net(name):n=p.NETINFO_ITEM(b,name);b.Add(n);return n
def track(n,a,c):
 t=p.PCB_TRACK(b);t.SetStart(v(*a));t.SetEnd(v(*c));t.SetLayer(p.F_Cu);t.SetWidth(p.FromMM(.15));t.SetNet(n);b.Add(t);return t
def pad(n,pos,size,shape=p.PAD_SHAPE_RECT):
 f=p.FOOTPRINT(b);f.SetReference(n.GetNetname());b.Add(f);a=p.PAD(f);a.SetNumber('1');a.SetAttribute(p.PAD_ATTRIB_SMD);a.SetShape(shape);a.SetSize(v(*size));a.SetPosition(v(*pos));ls=p.LSET();ls.AddLayer(p.F_Cu);a.SetLayerSet(ls);a.SetNet(n);f.Add(a);return a
for a,c in zip([(5,5),(30,5),(30,25),(5,25)],[(30,5),(30,25),(5,25),(5,5)]):
 s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetLayer(p.Edge_Cuts);s.SetStart(v(*a));s.SetEnd(v(*c));s.SetWidth(p.FromMM(.05));b.Add(s)
n=net('TRIANGLE');pad(n,(10,10),(.5,.6));via=p.PCB_VIA(b);via.SetPosition(v(10.8,10));via.SetWidth(p.FromMM(.6));via.SetDrill(p.FromMM(.3));via.SetViaType(p.VIATYPE_THROUGH);via.SetLayerPair(p.F_Cu,p.B_Cu);via.SetNet(n);b.Add(via)
leg1=track(n,(10,10),(10.4,9.6));leg2=track(n,(10.4,9.6),(10.8,10));track(n,(10,10),(10.8,10))
badnet=net('BAD_DIRECTION');pad(badnet,(14,10),(.25,.25));pad(badnet,(16,10.7),(.25,.25));bad=track(badnet,(14,10),(16,10.7))
arcnet=net('BAD_ARC');badarc=p.PCB_ARC(b);badarc.SetStart(v(24,10));badarc.SetMid(v(24.5,10.5));badarc.SetEnd(v(25,10));badarc.SetWidth(p.FromMM(.15));badarc.SetLayer(p.F_Cu);badarc.SetNet(arcnet);b.Add(badarc)
# A foreign tiny circular land intentionally surrounded by a same-net collector:
# its small aperture is a clearance hole, not an empty triangular gap.
ring=net('COLLECTOR');foreign=net('FOREIGN');pad(foreign,(20,15),(.038,.038),p.PAD_SHAPE_CIRCLE)
r=.245;z=r*(math.sqrt(2)-1);vertices=[(20+r,15+z),(20+z,15+r),(20-z,15+r),(20-r,15+z),(20-r,15-z),(20-z,15-r),(20+z,15-r),(20+r,15-z)]
for x,y in zip(vertices,vertices[1:]+vertices[:1]):track(ring,x,y)
b.BuildConnectivity()
before=D/'before.kicad_pcb';after=D/'after.kicad_pcb';p.SaveBoard(str(before),b)
out=R/'results/fixtures';out.mkdir(parents=True,exist_ok=True)
def audit(board,name,expect_pass):
 dest=out/name;result=subprocess.run([sys.executable,str(R/'geometry_drc.py'),str(board),str(dest),'--check'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 d=json.loads((dest/'geometry_drc.json').read_text());assert (result.returncode==0)==expect_pass;return d
d=audit(before,'bad',False);assert len(d['off_45_tracks'])==1;assert len(d['track_arcs'])==1;assert any(q['net']=='TRIANGLE' for q in d['small_enclosed_gaps']),'45-degree pad/via triangle was missed';assert any(q['foreign_nets_inside']==['FOREIGN'] for q in d['classified_clearance_apertures']),'Foreign clearance aperture was not classified';assert not any(q['net']=='COLLECTOR' for q in d['small_enclosed_gaps']);assert sum(q['net']=='TRIANGLE' for q in d['small_enclosed_gaps'])==1
retained=[leg1,leg2,bad,badarc]
for t in retained:b.Remove(t)
track(badnet,(14,10),(15.3,10));track(badnet,(15.3,10),(16,10.7));b.BuildConnectivity();p.SaveBoard(str(after),b);fixed=audit(after,'fixed',True)
for board in [before,after]:
 shutil.copyfile(R.parent.parent/'design-history/kicad/controller_cell_review/controller_cell.kicad_pro',board.with_suffix('.kicad_pro'));shutil.copyfile(R.parent.parent/'design-history/kicad/controller_cell_review/controller_cell.kicad_dru',board.with_suffix('.kicad_dru'))
results={'triangle_bounded_by_only_45_degree_tracks_detected':True,'non_45_direction_detected':True,'track_arc_detected':True,'foreign_net_clearance_aperture_excluded':True,'via_drill_not_misclassified_as_gap':True,'fixed_fixture_passes':fixed['pass'],'triangle_area_mm2':next(q['area_mm2'] for q in d['small_enclosed_gaps'] if q['net']=='TRIANGLE'),'native_bad_board':str(before),'native_good_board':str(after)}
(R/'results/regression.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results,indent=2))
