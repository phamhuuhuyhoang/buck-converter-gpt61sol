"""Exact CAD-derived GH3 routing detail. Pours hidden for trace inspection."""
import pcbnew as p,sys,html
from pathlib import Path
b=p.LoadBoard(sys.argv[1]);out=Path(sys.argv[2]);xmin,ymin,w,h=94,62,13,8
def pt(q):return (p.ToMM(q.x),p.ToMM(q.y))
def color(t):return '#d43a31' if t.GetNetname()=='GH3' else '#b5bbc2'
def visible(t):
 bb=t.GetBoundingBox();return p.ToMM(bb.GetRight())>=xmin and p.ToMM(bb.GetX())<=xmin+w and p.ToMM(bb.GetBottom())>=ymin and p.ToMM(bb.GetY())<=ymin+h
s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{xmin} {ymin} {w} {h}" width="1040" height="640"><rect x="{xmin}" y="{ymin}" width="{w}" height="{h}" fill="#fcfcfc"/>']
for t in b.GetTracks():
 if not t.IsOnLayer(p.F_Cu) or not visible(t):continue
 if isinstance(t,p.PCB_VIA):
  x,y=pt(t.GetPosition());s.append(f'<circle cx="{x}" cy="{y}" r="{p.ToMM(t.GetWidth(p.F_Cu))/2}" fill="{color(t)}"/><circle cx="{x}" cy="{y}" r="{p.ToMM(t.GetDrill())/2}" fill="white"/>')
 elif not isinstance(t,p.PCB_ARC):
  a,c=pt(t.GetStart()),pt(t.GetEnd());s.append(f'<path d="M{a[0]},{a[1]} L{c[0]},{c[1]}" stroke="{color(t)}" stroke-width="{p.ToMM(t.GetWidth())}" stroke-linecap="round"/>')
for f in b.GetFootprints():
 for a in f.Pads():
  if not a.IsOnLayer(p.F_Cu) or not visible(a):continue
  poly=p.SHAPE_POLY_SET();a.TransformShapeToPolygon(poly,p.F_Cu,0,p.FromMM(.005),p.ERROR_INSIDE,False)
  for k in range(poly.OutlineCount()):
   c=poly.COutline(k);points=' '.join(','.join(map(str,pt(c.CPoint(i)))) for i in range(c.PointCount()));s.append(f'<polygon points="{points}" fill="{color(a)}"/>')
  if f.GetReference() in ['RGH3','RGOFFH3'] and a.GetNumber()=='2':
   x,y=pt(a.GetPosition());s.append(f'<text x="{x-.7}" y="{y-.55}" fill="#111" font-family="Arial" font-size=".28">{html.escape(f.GetReference())}:2 GH3</text>')
s.append(f'<text x="94.2" y="62.35" font-family="Arial" font-size=".28" fill="#111">GH3 in red; F.Cu tracks/pads/vias; pours hidden</text></svg>');out.write_text(''.join(s))
