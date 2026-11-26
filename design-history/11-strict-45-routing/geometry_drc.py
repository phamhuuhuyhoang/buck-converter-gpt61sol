"""Extended PCB DRC: octilinear routing and small enclosed copper gaps.

Uses native polygon union of actual saved tracks, pads, via lands and zone fills.
Drills are not void defects: land polygons are solid; NPTH/foreign copper
clearance apertures are classified separately. This supplements native DRC.
"""
import pcbnew as p
import argparse,collections,json,hashlib,math,sys
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('board',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--check',action='store_true');ap.add_argument('--max-gap-area',type=float,default=.10)
a=ap.parse_args();b=p.LoadBoard(str(a.board));a.output.mkdir(parents=True,exist_ok=True)
def uid(o):return o.m_Uuid.AsString()
def point(v):return [p.ToMM(v.x),p.ToMM(v.y)]
def polygon(o,l):
 poly=p.SHAPE_POLY_SET();o.TransformShapeToPolygon(poly,l,0,p.FromMM(.001),p.ERROR_INSIDE,False);return poly
def contour_poly(c):
 q=p.SHAPE_POLY_SET();q.NewOutline()
 for i in range(c.PointCount()):v=c.CPoint(i);q.Append(v.x,v.y)
 return q
def area(c):
 vs=[c.CPoint(i) for i in range(c.PointCount())];return abs(sum(vs[i].x*vs[(i+1)%len(vs)].y-vs[(i+1)%len(vs)].x*vs[i].y for i in range(len(vs))))/2e12
tracks=list(b.GetTracks());pads=[o for f in b.GetFootprints() for o in f.Pads()];objects=tracks+pads;layers=list(b.GetEnabledLayers().CuStack());groups={};parts=collections.defaultdict(list);off=[];arcs=[]
for t in tracks:
 if isinstance(t,p.PCB_VIA):continue
 if isinstance(t,p.PCB_ARC):arcs.append({'uuid':uid(t),'net':t.GetNetname(),'layer':b.GetLayerName(t.GetLayer())});continue
 v,w=t.GetStart(),t.GetEnd();dx,dy=abs(v.x-w.x),abs(v.y-w.y)
 # Exact integer directions; no angular or pad-entry exemptions.
 if min(dx,dy)>0 and abs(dx-dy)>0:off.append({'uuid':uid(t),'net':t.GetNetname(),'layer':b.GetLayerName(t.GetLayer()),'start_mm':point(v),'end_mm':point(w),'width_mm':p.ToMM(t.GetWidth()),'locked':t.IsLocked()})
for l in layers:
 for o in objects:
  if not o.IsOnLayer(l) or not o.GetNetCode():continue
  poly=polygon(o,l);key=(l,o.GetNetCode());parts[key].append((o,poly))
  if key not in groups:groups[key]=p.SHAPE_POLY_SET()
  groups[key].BooleanAdd(poly)
 for z in b.Zones():
  if z.GetLayer()!=l or not z.GetNetCode():continue
  key=(l,z.GetNetCode())
  if key not in groups:groups[key]=p.SHAPE_POLY_SET()
  groups[key].BooleanAdd(z.GetFilledPolysList(l))
gaps=[];clearance=[];islands=[]
for (l,n),poly in groups.items():
 for i in range(poly.OutlineCount()):
  for j in range(poly.HoleCount(i)):
   c=poly.CHole(i,j);ar=area(c)
   if ar<1e-7 or ar>a.max_gap_area:continue
   hole=contour_poly(c);bb=hole.BBox();foreign=[]
   for (fl,fn),other in groups.items():
    if fl!=l or fn==n or not bb.Intersects(other.BBox()):continue
    q=p.SHAPE_POLY_SET();q.BooleanIntersection(hole,other)
    if q.Area()>1e4:foreign.append(b.FindNet(fn).GetNetname())
   npth=[]
   for o in pads:
    if o.GetAttribute()!=p.PAD_ATTRIB_NPTH or not bb.Intersects(o.GetBoundingBox()):continue
    q=p.SHAPE_POLY_SET();q.BooleanIntersection(hole,polygon(o,l))
    if q.Area()>1e4:npth.append(uid(o))
   row={'net':b.FindNet(n).GetNetname(),'layer':b.GetLayerName(l),'area_mm2':ar,'bbox_mm':[p.ToMM(bb.GetX()),p.ToMM(bb.GetY()),p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom())],'outline_mm':[point(c.CPoint(k)) for k in range(c.PointCount())],'foreign_nets_inside':foreign,'NPTH_items':npth}
   if foreign or npth:clearance.append(row);continue
   # Identify source copper along the gap boundary for review/repair.
   border=p.SHAPE_POLY_SET();border.BooleanAdd(hole);border.Inflate(p.FromMM(.004),p.CORNER_STRATEGY_ROUND_ALL_CORNERS,p.FromMM(.001))
   boundary=[]
   for o,q in parts[(l,n)]:
    if not border.BBox().Intersects(q.BBox()):continue
    overlap=p.SHAPE_POLY_SET();overlap.BooleanIntersection(border,q)
    if overlap.Area()>1e3:boundary.append({'uuid':uid(o),'kind':'pad' if isinstance(o,p.PAD) else 'via' if isinstance(o,p.PCB_VIA) else 'arc' if isinstance(o,p.PCB_ARC) else 'track','locked':o.IsLocked()})
   row['boundary_items']=boundary;gaps.append(row)
  outer=contour_poly(poly.COutline(i));ar=outer.Area()/1e12
  if 1e-7<ar<.02:
   anchored=False
   for o,q in parts[(l,n)]:
    if not isinstance(o,(p.PAD,p.PCB_VIA)) or not outer.BBox().Intersects(q.BBox()):continue
    overlap=p.SHAPE_POLY_SET();overlap.BooleanIntersection(outer,q)
    if overlap.Area()>1e3:anchored=True;break
   if not anchored:
    bb=outer.BBox();islands.append({'net':b.FindNet(n).GetNetname(),'layer':b.GetLayerName(l),'area_mm2':ar,'bbox_mm':[p.ToMM(bb.GetX()),p.ToMM(bb.GetY()),p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom())]})
out={'board':str(a.board),'board_sha256':hashlib.sha256(a.board.read_bytes()).hexdigest(),'policy':{'straight_segment_directions_deg':[0,45,90,135,180,225,270,315],'integer_coordinate_tolerance_nm':0,'track_arcs_allowed':False,'small_enclosed_gap_max_area_mm2':a.max_gap_area,'minimum_resolved_area_mm2':1e-7,'unanchored_copper_island_max_area_mm2':.02,'polygon_error_mm':.001,'foreign_copper_and_NPTH_clearance_holes_excluded':True,'native_DRC_also_required':True},'off_45_tracks':off,'track_arcs':arcs,'small_enclosed_gaps':gaps,'small_unanchored_copper_islands':islands,'classified_clearance_apertures':clearance,'pass':not(off or arcs or gaps or islands)}
(a.output/'geometry_drc.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'board':str(a.board),'off45':len(off),'arcs':len(arcs),'small_gaps':len(gaps),'small_islands':len(islands),'clearance_apertures':len(clearance),'pass':out['pass']},indent=2))
if a.check and not out['pass']:sys.exit(1)
