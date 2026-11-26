"""Maximum-envelope body models for review, not detailed manufacturer STEP geometry."""
from pathlib import Path
import pcbnew as p,json,math
R=Path(__file__).resolve().parent;D=R/'Review.3dshapes';D.mkdir(exist_ok=True)
data={'TI_Q5B_5x6':('box',6.1,5.1,1.05,(.12,.12,.13)),'TI_RHA0040N':('box',6.1,6.1,1,(.1,.1,.12)),'TI_RPE0009B':('box',2.1,2.1,1,(.12,.12,.14)),'WE_HCFT_2520_74437625200122':('box',26,21.6,22.75,(.25,.27,.29)),'CSS2H_3920_Kelvin':('box',10.3,5.5,1.82,(.64,.50,.29)),'CP_D10_P5_H21p5':('cylinder',10.5,10.5,21.5,(.16,.23,.29)),'Aux_L_6x6_PROVISIONAL':('box',6,6,3,(.2,.22,.24))}
for name,(kind,w,d,h,color)in data.items():
 scale=2.54
 if kind=='box':geom=f'Box {{ size {w/scale} {d/scale} {h/scale} }}'
 else:
  N=40;points=[]
  for zz in [-h/2/scale,h/2/scale]:
   points.extend([(w/(2*scale)*math.cos(2*math.pi*i/N),w/(2*scale)*math.sin(2*math.pi*i/N),zz)for i in range(N)])
  coords=','.join(' '.join(str(z)for z in q)for q in points)
  faces=[]
  for i in range(N):j=(i+1)%N;faces.extend([i,j,j+N,i+N,-1])
  faces.extend(list(range(N-1,-1,-1))+[-1]+list(range(N,2*N))+[-1])
  geom='IndexedFaceSet { coord Coordinate { point ['+coords+'] } coordIndex ['+','.join(map(str,faces))+'] creaseAngle 0.4 solid TRUE }'
 rot=''
 text=f'#VRML V2.0 utf8\n# REVIEW MAXIMUM ENVELOPE; not manufacturer mechanical model\nTransform {{ translation 0 0 {(h/2+.05)/scale} {rot} children [ Shape {{ appearance Appearance {{material Material {{diffuseColor {color[0]} {color[1]} {color[2]}}}}} geometry {geom} }} ] }}\n'
 (D/(name+'.wrl')).write_text(text)
b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'))
for f in b.GetFootprints():
 name=str(f.GetFPID().GetLibItemName())
 if name not in data:continue
 f.Models().clear();m=p.FP_3DMODEL();m.m_Filename='${KIPRJMOD}/Review.3dshapes/'+name+'.wrl';f.Models().append(m)
p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(R/'review_body_envelopes.json').write_text(json.dumps({k:dict(shape=v[0],width_mm=v[1],depth_mm=v[2],height_mm=v[3],status='REVIEW ENVELOPE ONLY')for k,v in data.items()},indent=2)+'\n')
print('Added review-only max-envelope models')
