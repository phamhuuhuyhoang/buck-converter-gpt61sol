"""Cross-check LTspice corner measurements and enforce actual feedback values."""
from pathlib import Path
import json,math,xml.etree.ElementTree as E,hashlib,csv
R=Path(__file__).resolve().parent;root=R.parent.parent;analysis=json.loads((R/'results/feedback_analysis.json').read_text());checks={}
for name,(rt,rb) in [('old',(9417.,1000.)),('proposed',(94200.,10000.))]:
 d=json.loads((R/'results'/f'{name}_ltspice.json').read_text());assert d['status']=='completed' and d['step_count']==64
 assert not d.get('errors') and not d.get('failed_measurements') and not d.get('observations') and not d.get('warnings')
 errors=[];values=[]
 for key,ref in [('vout_low',.594),('vout_high',.606)]:
  data=d['measurements'][key]['values'];assert len(data)==64
  for case,v in enumerate(data):
   bit=lambda i:(case>>i)&1;t=rt*(1+.0007*(1 if bit(0) else -1));z=rb*(1+.0007*(1 if bit(1) else -1));ib=30e-9*(1 if bit(2) else -1);dg=.002*(1 if bit(3) else -1);gg=.003*(1 if bit(4) else -1);sp=.002*(1 if bit(5) else -1);gain=1+t/z
   expected=(ref*gain+ib*t+gg+gain*dg-sp)/(1+gain/1e9);assert v is not None and math.isfinite(v);errors.append(abs(v-expected));values.append(v)
 assert max(errors)<1e-6,'SPICE and analytic static equations disagree'
 checks[name]={'measurements_checked':len(values),'maximum_absolute_SPICE_error_V':max(errors),'SPICE_output_range_V':[min(values),max(values)],'mode_detection_simulated':False}
# Recognition is a separate datasheet/static gate, not implemented by the servo.
assert not analysis['results']['old']['adjustable_detection_screen_pass']
assert analysis['results']['proposed']['adjustable_detection_screen_pass']
e=E.parse(root/'design-history/kicad/layout_review/buck_integrated.net').getroot();parts={c.attrib['ref']:c.findtext('value') for c in e.findall('./components/comp')}
expected={'RFBT1':'94.2k 0.01%','RFBB1':'10k 0.01%'}
for ref,value in expected.items():assert parts[ref]==value,(ref,parts[ref],value)
topology={n.attrib['name']:sorted((x.attrib['ref'],x.attrib['pin']) for x in n.findall('node')) for n in e.findall('./nets/net')}
topology_sha=hashlib.sha256(json.dumps(topology,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert topology_sha==json.loads((R/'results/schematic_eco_checks.json').read_text())['topology_sha256'],'The value-only ECO changed electrical topology'
for filename in ['working_parts.csv','review_bom.csv']:
 rows=list(csv.DictReader((root/'design-history/kicad/layout_review'/filename).open()));assert {q['reference']:q['value'] for q in rows}==parts,('BOM/schematic value mismatch',filename)
rt,rb=94200.,10000.;assert rt*rb/(rt+rb)>5000
candidate=analysis['results']['proposed'];lo,hi=candidate['with_allocated_ground_and_sense_range_V'];reserve=max(6.25-lo,hi-6.25)
out={'actual_exported_feedback_values':{r:parts[r] for r in expected},'actual_nominal_Rthevenin_ohm':rt*rb/(rt+rb),'recognition_guidance_pass':True,'conditional_static_corner_check_pass':True,'SPICE_crosschecks':checks,'conditional_absolute_static_error_reserve_V':reserve,'conditional_static_error_fraction':reserve/6.25,'remaining_settling_dynamic_budget_V':.125-reserve,'remaining_ramp_dynamic_budget_V':.1875-reserve,'recommended_next_control_screen_static_reserve_fraction':.017,'control_screen_settling_budget_with_1p7percent_reserve_V':.125-6.25*.017,'control_screen_ramp_budget_with_1p7percent_reserve_V':.1875-6.25*.017,'limitations':'Resistor temperature/aging and physical ground/sense allocations are unqualified. Servo is not an LM5143 model and does not test startup, mode detection, bias, current loop or CPL settling.'}
(R/'results/feedback_verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
