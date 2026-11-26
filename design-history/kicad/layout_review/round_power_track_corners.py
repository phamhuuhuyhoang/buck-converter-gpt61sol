"""Native arc fillets at unconstrained two-track power-net corners.
Never move pads, vias, locked Kelvin tails, branches or footprint escapes.
"""
from pathlib import Path
import pcbnew as p,json,math,re,collections
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));tracks=list(b.GetTracks());retained=[];nodes=collections.defaultdict(list);pads=[a for f in b.GetFootprints()for a in f.Pads()];vias=[t for t in tracks if isinstance(t,p.PCB_VIA)]
def pt(q):return p.ToMM(q.x),p.ToMM(q.y)
def xy(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def power(n):return n in ['PGND','VIN_PROTECTED','VOUT']or bool(re.fullmatch(r'SW[1-6]',n))
for t in tracks:
 if isinstance(t,(p.PCB_VIA,p.PCB_ARC)):continue
 for side,pos in [('start',t.GetStart()),('end',t.GetEnd())]:nodes[(t.GetLayer(),pos.x,pos.y)].append((t,side))
used=set();records=[]
for (layer,ix,iy),entries in nodes.items():
 if len(entries)!=2 or layer not in [p.F_Cu,p.B_Cu]:continue
 (a,sa),(z,sz)=entries
 if a.IsLocked()or z.IsLocked()or not power(a.GetNetname())or a.GetNetCode()!=z.GetNetCode()or a.GetWidth()!=z.GetWidth():continue
 if any(t.m_Uuid.AsString()in used for t in [a,z]):continue
 node=(p.ToMM(ix),p.ToMM(iy));av=pt(a.GetEnd()if sa=='start'else a.GetStart());zv=pt(z.GetEnd()if sz=='start'else z.GetStart());la,lz=math.dist(av,node),math.dist(zv,node)
 if min(la,lz)<1:continue
 if any(v.GetLayerSet().Contains(layer)and math.dist(pt(v.GetPosition()),node)<1.0 for v in vias):continue
 if any(q.GetLayerSet().Contains(layer)and q.HitTest(xy(node))for q in pads):continue
 ua=((av[0]-node[0])/la,(av[1]-node[1])/la);uz=((zv[0]-node[0])/lz,(zv[1]-node[1])/lz);angle=math.acos(max(-1,min(1,ua[0]*uz[0]+ua[1]*uz[1])))
 if not math.radians(25)<angle<math.radians(155):continue
 width=p.ToMM(a.GetWidth());radius=min(.6,max(.3,width*2),.30*min(la,lz)*math.tan(angle/2))
 if radius<max(.2,width*.75):continue
 trim=radius/math.tan(angle/2);ta=(node[0]+ua[0]*trim,node[1]+ua[1]*trim);tz=(node[0]+uz[0]*trim,node[1]+uz[1]*trim);bis=(ua[0]+uz[0],ua[1]+uz[1]);norm=math.hypot(*bis);bis=(bis[0]/norm,bis[1]/norm);distance=radius/math.sin(angle/2);center=(node[0]+bis[0]*distance,node[1]+bis[1]*distance);mid=(center[0]-bis[0]*radius,center[1]-bis[1]*radius)
 record={'net':a.GetNetname(),'layer':b.GetLayerName(layer),'node_mm':node,'radius_mm':radius,'included_angle_deg':math.degrees(angle),'tracks':[{'uuid':t.m_Uuid.AsString(),'start_mm':pt(t.GetStart()),'end_mm':pt(t.GetEnd())}for t in [a,z]]}
 for t,side,q in [(a,sa,ta),(z,sz,tz)]:
  (t.SetStart if side=='start'else t.SetEnd)(xy(q));used.add(t.m_Uuid.AsString())
 arc=p.PCB_ARC(b);arc.SetStart(xy(ta));arc.SetMid(xy(mid));arc.SetEnd(xy(tz));arc.SetWidth(a.GetWidth());arc.SetLayer(layer);arc.SetNetCode(a.GetNetCode());b.Add(arc);record['arc_uuid']=arc.m_Uuid.AsString();records.append(record)
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(R.parents[2]/'design-history/07-power-copper/results/track_fillets.json').write_text(json.dumps({'native_DRC_required':True,'fillets':records,'scope':'unlocked F/B power-net degree-two corners; locked sense tails/pads/vias unchanged'},indent=2)+'\n');print('Native arc fillets:',len(records))
