from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'))
for f in b.GetFootprints():
 if str(f.GetFPID().GetLibNickname())!='Review':continue
 f.Models().clear();m=p.FP_3DMODEL();m.m_Filename='${KIPRJMOD}/../layout_review/Review.3dshapes/'+str(f.GetFPID().GetLibItemName())+'.wrl';f.Models().append(m)
p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
