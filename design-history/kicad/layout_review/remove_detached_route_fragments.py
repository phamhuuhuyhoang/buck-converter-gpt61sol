"""Remove pad-free, unlocked routing fragments on nets without copper zones.
These are remnants of the retired escapes, not functional terminals. Refill and DRC afterward.
"""
from pathlib import Path
import pcbnew as p,json,math
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));b.BuildConnectivity();cn=b.GetConnectivity();tracks=list(b.GetTracks());objects={t.m_Uuid.AsString():t for t in tracks};objects.update({a.m_Uuid.AsString():a for f in b.GetFootprints()for a in f.Pads()});zone_nets={z.GetNetCode()for z in b.Zones()};seen=set();removed=[];retained=[]
for seed in tracks:
 uid=seed.m_Uuid.AsString()
 if uid in seen:continue
 queue=[seed];component={};has_pad=False;locked=False
 while queue:
  t=queue.pop();key=t.m_Uuid.AsString()
  if key in component:continue
  t=objects.get(key,t);component[key]=t;seen.add(key);locked=locked or t.IsLocked();has_pad=has_pad or isinstance(t,p.PAD)
  queue.extend(q for q in cn.GetConnectedTracks(t)if q.GetNetCode()==seed.GetNetCode());queue.extend(q for q in cn.GetConnectedPads(t)if q.GetNetCode()==seed.GetNetCode())
 touches_plane=False
 if not has_pad and not locked:
  for item in component.values():
   for zone in b.Zones():
    layer=zone.GetLayer()
    if zone.GetNetCode()!=item.GetNetCode()or not item.GetLayerSet().Contains(layer):continue
    if isinstance(item,p.PCB_VIA):
     pos=item.GetPosition();radius=item.GetWidth(layer)*.45;points=[p.VECTOR2I(pos.x+int(radius*math.cos(k*math.pi/4)),pos.y+int(radius*math.sin(k*math.pi/4)))for k in range(8)]
    elif isinstance(item,p.PCB_ARC):points=[item.GetStart(),item.GetMid(),item.GetEnd()]
    else:
     start,end=item.GetStart(),item.GetEnd();steps=max(1,math.ceil(p.ToMM(item.GetLength())/.25));points=[p.VECTOR2I(int(start.x+(end.x-start.x)*k/steps),int(start.y+(end.y-start.y)*k/steps))for k in range(steps+1)]
    if any(zone.HitTestFilledArea(layer,point)for point in points):touches_plane=True;break
   if touches_plane:break
 if not has_pad and not locked and not touches_plane:
  for key,t in component.items():removed.append({'uuid':key,'net':t.GetNetname()});retained.append(t)
for t in retained:b.Remove(t)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(R.parents[2]/'design-history/08-conventional-vias/results/detached_fragments.json').write_text(json.dumps({'removed':removed,'policy':'Only unlocked, pad-free components with no filled-zone contact'},indent=2)+'\n');print('Removed detached pieces',len(removed))
