"""Value-only feedback ECO after the static calculation gate has passed.
Never regenerate UUIDs, component placement, tracks or zones.
"""
from pathlib import Path
import json,re,csv,sys,hashlib,uuid
R=Path(__file__).resolve().parents[2];K=R/'design-history/kicad/layout_review';a=json.loads((R/'design-history/12-feedback-correction/results/feedback_analysis.json').read_text());assert a['results']['proposed']['adjustable_detection_screen_pass'] and a['results']['proposed']['conditional_static_window_pass']
new={'RFBT1':'94.2k 0.01%','RFBB1':'10k 0.01%'};old={'RFBT1':'9.417k 0.01%','RFBB1':'1k 0.01%'}
sch=K/'controllers.kicad_sch';lines=[];changed=[]
for line in sch.read_text().splitlines():
 if line.startswith('(symbol(lib_id'):
  m=re.search(r'\(property "Reference" "([^"]+)"',line)
  if m and m[1] in new:
   ref=m[1];value=re.search(r'\(property "Value" "([^"]*)"',line)[1];assert value in [old[ref],new[ref]];line=re.sub(r'(\(property "Value" )"[^"]*"',lambda m:m[1]+json.dumps(new[ref]),line,count=1);changed.append(ref)
 lines.append(line)
assert set(changed)==set(new);text='\n'.join(lines)+'\n'
note='FEEDBACK ECO: 94.2k / 10k; Rth=9.04k (>5k adjustable-mode guidance).'
if note not in text:
 idx=text.rfind('\n)');text=text[:idx]+'\n(text '+json.dumps(note)+'(at 15.24 257.81 0)(effects(font(size 1.2 1.2))(justify left top))(uuid '+str(uuid.uuid5(uuid.NAMESPACE_URL,'buck-feedback-ECO-step12'))+'))'+text[idx:]
sch.write_text(text)
# Preserve the historical generator; override its values only in the current review builder.
builder=K/'create_schematic.py';src=builder.read_text();anchor="source=(R.parent/'integrated_six_phase/create_integrated.py').read_text()"
if '# Step12 feedback-divider ECO' not in src:
 assert anchor in src;src=src.replace(anchor,anchor+'''\n# Step12 feedback-divider ECO; retain the older integration checkpoint unchanged.
source=source.replace("'RFBT1','9.417k 0.01%'","'RFBT1','94.2k 0.01%'").replace("'RFBB1','1k 0.01%'","'RFBB1','10k 0.01%'")''');builder.write_text(src)
for name in ['working_parts.csv','review_bom.csv']:
 p=K/name;rows=list(csv.DictReader(p.open()));fields=list(rows[0]);key='reference'
 for row in rows:
  if row[key] in new:assert row['value'] in [old[row[key]],new[row[key]]];row['value']=new[row[key]]
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
print('Schematic and review inventory values updated; run apply_feedback_pcb.py once per board, then export/check actual netlist.')
