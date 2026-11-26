"""Measure the saved full-board baseline against the engineering layout checklist."""
from pathlib import Path
import pcbnew as p,json,math,re,hashlib
R=Path(__file__).resolve().parent;B=R.parent.parent/'design-history/kicad/layout_review';b=p.LoadBoard(str(B/'buck_integrated.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};rows=[]
def pt(q):return[p.ToMM(q.x),p.ToMM(q.y)]
def pad(ref,n):return next(a for a in fps[ref].Pads()if a.GetNumber()==str(n))
for t in b.GetTracks():
 if isinstance(t,p.PCB_VIA)or not re.fullmatch(r'(TG|GH|HOL|BG|LOL|GL)\d+[AB]?',t.GetNetname()):continue
 rows.append({'net':t.GetNetname(),'width_mm':p.ToMM(t.GetWidth()),'length_mm':p.ToMM(t.GetLength()),'uuid':t.m_Uuid.AsString()})
local=[]
for i in range(1,4):
 x={'controller':'U'+str(i),'AGND_pin_to_RAG1_mm':math.dist(pt(pad('U'+str(i),35).GetPosition()),pt(fps['RAG1'].GetPosition()))}
 for n,hb,sw in [(2*i-1,20,21),(2*i,11,10)]:
  x['phase'+str(n)+'_bootstrap_pad_spans_mm']={'HB_to_cap1':math.dist(pt(pad('U'+str(i),hb).GetPosition()),pt(pad('CBOOT'+str(n),1).GetPosition())),'SW_to_cap2':math.dist(pt(pad('U'+str(i),sw).GetPosition()),pt(pad('CBOOT'+str(n),2).GetPosition()))}
 local.append(x)
length=sum(q['length_mm']for q in rows);narrow=sum(q['length_mm']for q in rows if q['width_mm']<.65-1e-6)
out={'baseline_commit':'1cab5e5','board_sha256':hashlib.sha256((B/'buck_integrated.kicad_pcb').read_bytes()).hexdigest(),'geometry_only':True,'gate_family_total_length_mm':length,'gate_family_length_below_0p65mm_mm':narrow,'fraction_below_0p65mm':narrow/length,'local_geometry':local,'gate_segments':rows,'verdict':'FAIL engineering layout acceptance: narrow gate trunks and remote analog-ground star. Native DRC pass is not datasheet layout compliance.'}
(R/'results/existing_layout_audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items()if k!='gate_segments'},indent=2))
