"""Verify actual via spans, land-to-pad clearance and explicit conventional process modes."""
from pathlib import Path
import pcbnew as p,json,math,collections,hashlib
R=Path(__file__).resolve().parent;A=R.parents[2]/'design-history/08-conventional-vias/results';A.mkdir(parents=True,exist_ok=True)
b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));pads=[a for f in b.GetFootprints()for a in f.Pads()];rows=[]
for v in b.GetTracks():
 if not isinstance(v,p.PCB_VIA):continue
 assert v.GetViaType()==p.VIATYPE_THROUGH and v.TopLayer()==p.F_Cu and v.BottomLayer()==p.B_Cu
 assert v.GetFrontTentingMode()==p.TENTING_MODE_TENTED and v.GetBackTentingMode()==p.TENTING_MODE_TENTED
 assert v.GetFillingMode()==p.FILLING_MODE_NOT_FILLED and v.GetCappingMode()==p.CAPPING_MODE_NOT_CAPPED
 for key in ['FrontPlugging','BackPlugging']:assert getattr(v,'Get'+key+'Mode')()==p.PLUGGING_MODE_NOT_PLUGGED
 for key in ['FrontCovering','BackCovering']:assert getattr(v,'Get'+key+'Mode')()==p.COVERING_MODE_NOT_COVERED
 x,y=p.ToMM(v.GetPosition().x),p.ToMM(v.GetPosition().y);radius=p.ToMM(v.GetWidth(p.F_Cu))/2;gaps=[]
 for a in pads:
  bb=a.GetBoundingBox();dx=max(p.ToMM(bb.GetX())-x,0,x-p.ToMM(bb.GetRight()));dy=max(p.ToMM(bb.GetY())-y,0,y-p.ToMM(bb.GetBottom()));gap=math.hypot(dx,dy)-radius
  if a.GetShape()==p.PAD_SHAPE_CIRCLE:gap=math.hypot(x-p.ToMM(a.GetPosition().x),y-p.ToMM(a.GetPosition().y))-p.ToMM(a.GetSize().x)/2-radius
  gaps.append(gap)
 assert min(gaps)>=.1-1e-5,(v.m_Uuid.AsString(),min(gaps))
 rows.append({'uuid':v.m_Uuid.AsString(),'net':v.GetNetname(),'x_mm':x,'y_mm':y,'diameter_mm':2*radius,'drill_mm':p.ToMM(v.GetDrill()),'minimum_pad_bbox_clearance_mm':min(gaps)})
x={'board_sha256':hashlib.sha256((R/'buck_integrated.kicad_pcb').read_bytes()).hexdigest(),'through_vias':len(rows),'micro_blind_buried_vias':0,'via_in_pad_count':0,'filled_or_capped_vias':0,'all_tented':True,'minimum_land_to_pad_bbox_clearance_mm':min(q['minimum_pad_bbox_clearance_mm']for q in rows),'drill_counts_mm':dict(collections.Counter(str(q['drill_mm'])for q in rows)),'method':'Exact circular pads and conservative other component copper bounding boxes on both outer faces; native DRC separately enforces exact pad shapes and different-net clearance. Tenting is solder mask, not copper capping.','vias':rows}
(A/'conventional_via_audit.json').write_text(json.dumps(x,indent=2)+'\n');print(json.dumps({k:v for k,v in x.items()if k!='vias'},indent=2))
