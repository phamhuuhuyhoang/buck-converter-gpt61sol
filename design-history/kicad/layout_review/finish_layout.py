"""Import an actual router session and fill copper; retain all failed gates and review annotations."""
from pathlib import Path
import pcbnew as p,json,sys,re
R=Path(__file__).resolve().parent
b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'))
if len(sys.argv)>1:
 session=Path(sys.argv[1]);assert session.exists(),session
 assert p.ImportSpecctraSES(b,str(session)),'Router session import failed'
# Add readable capacitor positive marks in free space, once.
existing_points={(t.GetPosition().x,t.GetPosition().y,t.GetText())for t in b.GetDrawings()if isinstance(t,p.PCB_TEXT)}
existing={t.GetText() for t in b.GetDrawings()if isinstance(t,p.PCB_TEXT)}
for f in b.GetFootprints():
 ref=f.GetReference()
 if not ref.startswith(('COUT','CIBULK')):continue
 pos=f.GetPosition()+p.VECTOR2I(p.FromMM(-5.8),0)
 if (pos.x,pos.y,'+')in existing_points:continue
 t=p.PCB_TEXT(b);t.SetText('+');t.SetPosition(pos);t.SetTextSize(p.VECTOR2I(p.FromMM(1),p.FromMM(1)));t.SetTextThickness(p.FromMM(.15));t.SetLayer(p.F_SilkS);b.Add(t)
# Review-only documentation note; deliberately outside fabrication legend.
if 'REVIEW ONLY: collector / cooling / fault isolation NOT QUALIFIED'not in existing:
 t=p.PCB_TEXT(b);t.SetText('REVIEW ONLY: collector / cooling / fault isolation NOT QUALIFIED');t.SetPosition(p.VECTOR2I(p.FromMM(100),p.FromMM(-4)));t.SetTextSize(p.VECTOR2I(p.FromMM(1.5),p.FromMM(1.5)));t.SetTextThickness(p.FromMM(.2));t.SetLayer(p.Dwgs_User);b.Add(t)
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
print('Imported/finalized board; native copper fill saved; runactualKiCadDRC and parity checker next')
