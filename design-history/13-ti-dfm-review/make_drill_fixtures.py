"""Negative and positive native-rule fixtures, separate from production copper."""
import json, shutil, tempfile
from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parents[2]; D=Path(tempfile.mkdtemp(prefix='buck-drill-rule-'))
def xy(x,y):return p.VECTOR2I(round(x*1e6),round(y*1e6))
b=p.BOARD(); b.SetCopperLayerCount(2)
for j,(name,drill,land) in enumerate([('BAD_DRILL',.2,.6),('BAD_RING',.3,.5),('GOOD_VIA',.25,.55)]):
    net=p.NETINFO_ITEM(b,name);b.Add(net)
    v=p.PCB_VIA(b);v.SetPosition(xy(10+j*3,10));v.SetWidth(p.FromMM(land));v.SetDrill(p.FromMM(drill));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(net);b.Add(v)
for aa,bb in zip([(5,5),(22,5),(22,15),(5,15)],[(22,5),(22,15),(5,15),(5,5)]):
    s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetLayer(p.Edge_Cuts);s.SetStart(xy(*aa));s.SetEnd(xy(*bb));s.SetWidth(p.FromMM(.05));b.Add(s)
path=D/'drill_rules.kicad_pcb';p.SaveBoard(str(path),b)
shutil.copyfile(R/'design-history/kicad/layout_review/buck_integrated.kicad_pro',path.with_suffix('.kicad_pro'))
shutil.copyfile(R/'design-history/kicad/layout_review/buck_integrated.kicad_dru',path.with_suffix('.kicad_dru'))
(R/'design-history/13-ti-dfm-review/results/drill_fixture_path.json').write_text(json.dumps(dict(board=str(path)),indent=2)+'\n')
print(path)
