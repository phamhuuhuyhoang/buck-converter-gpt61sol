"""Local escape proposal: remove the AUX5 fence at CSF1 and create explicit exits.
Native DRC must accept the new geometry; all removed AUX5 segments stay visible as gaps.
"""
from pathlib import Path
import pcbnew as p,json,math,sys
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'))
removed=[]
# These five segments enclose the In6 CSF1 escape; retain other AUX5 copper.
uids={'209afa8a-5732-4e8c-a7f3-b0f37ffbf107','651ba011-3fa7-40a0-9815-17428ab3db17','d5ba558c-d1b7-49fb-933d-59ec97862cd0','dcdf5004-c483-49e8-b501-41a906cd1435','e5ea240b-fafb-47e2-bc58-a40a9a5adb2b'}
if '--add'not in sys.argv:
 for t in list(b.GetTracks()):
  if t.m_Uuid.AsString()in uids:removed.append(t.m_Uuid.AsString());b.Remove(t)
 p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
 print('Removed AUX5 fence; rerun with --add in a new Python process')
 sys.exit(0)
nets={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()if n.GetNetname()}
def xy(a):return p.VECTOR2I(p.FromMM(a[0]),p.FromMM(a[1]))
for net,a,z,width in [('CSF1',(41.1,69.25),(40.1,69.25),.15),('HOL4',(101.9,71.25),(102.8,71.25),.2)]:
 t=p.PCB_TRACK(b);t.SetStart(xy(a));t.SetEnd(xy(z));t.SetLayer(p.In6_Cu);t.SetWidth(p.FromMM(width));t.SetNet(nets[net]);b.Add(t)
 if net=='CSF1':continue # Through-via at this test site failed native clearance; route onward instead.
 v=p.PCB_VIA(b);v.SetPosition(xy(z));v.SetWidth(p.FromMM(.45));v.SetDrill(p.FromMM(.2));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(nets[net]);b.Add(v)
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(R/'escape_corridor_changes.json').write_text(json.dumps({'targeted_original_AUX5_fence_segments':sorted(uids),'new_exit_sites_mm':{'CSF1_trace_end_only':[40.1,69.25],'HOL4':[102.8,71.25]},'status':'Applied local corridor proposal; CSF1 through-via test rejected and omitted. Native DRC required after routing.'},indent=2)+'\n')
print('Explicit exits created; removed AUX5 segments',len(removed))
