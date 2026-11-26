from pathlib import Path
import xml.etree.ElementTree as E,json,csv,math
R=Path(__file__).resolve().parents[2];K=R/'design-history/kicad/layout_review';e=E.parse(K/'buck_integrated.net').getroot();pn={};checks=0
for net in e.findall('./nets/net'):
 for n in net.findall('node'):pn[(n.attrib['ref'],n.attrib['pin'])]=net.attrib['name']
def check(ref,pin,name):
 global checks
 assert pn[(ref,str(pin))]==name,(ref,pin,pn.get((ref,str(pin))),name);checks+=1
for ic in range(1,4):
 ref=f'U{ic}';a=2*ic-1;b=a+1
 for p in [2,29]:check(ref,p,'COMP_SHARED')
 for p in [1,30]:check(ref,p,'SS_SHARED')
 check(ref,34,f'VDDA{ic}');check(ref,3,'AGND'if ic==1 else f'VDDA{ic}');check(ref,28,'FB6'if ic==1 else f'VDDA{ic}')
 check(ref,33,['CLK_A','CLK_B','CLK_C'][ic-1]);check(ref,15,f'VCC{ic}');check(ref,16,f'VCC{ic}')
 for p in [14,17,41]:check(ref,p,'PGND')
 check(ref,35,'AGND');check(ref,6,'AUX5');check(ref,25,'VIN_PROTECTED')
 for p in [31,40]:check(ref,p,'ENABLE6')
 check(ref,26,f'VOUTSNS{a}');check(ref,5,f'VOUTSNS{b}')
 for phase,ports in [(a,dict(HO=22,HOL=23,LO=18,LOL=19,HB=20,SW=21,CS=27)),(b,dict(HO=9,HOL=8,LO=13,LOL=12,HB=11,SW=10,CS=4))]:
  for name,p in ports.items():check(ref,p,{'HO':f'TG{phase}','HOL':f'HOL{phase}','LO':f'BG{phase}','LOL':f'LOL{phase}','HB':f'BOOST{phase}','SW':f'SW{phase}','CS':f'CSF{phase}'}[name])
  for p in [1,2,3]:check(f'QH{phase}',p,f'SW{phase}')
  for p in [5,6,7,8]:check(f'QH{phase}',p,'VIN_PROTECTED')
  check(f'QH{phase}',4,f'GH{phase}')
  check(f'RGOFFH{phase}',1,f'HOL{phase}');check(f'RGOFFH{phase}',2,f'GH{phase}')
  for suffix in ['A','B']:
   for p in [1,2,3]:check(f'QL{suffix}{phase}',p,'PGND')
   for p in [5,6,7,8]:check(f'QL{suffix}{phase}',p,f'SW{phase}')
   check(f'QL{suffix}{phase}',4,f'GL{phase}{suffix}')
   check(f'RGOFFL{suffix}{phase}',1,f'LOL{phase}');check(f'RGOFFL{suffix}{phase}',2,f'GL{phase}{suffix}')
  check(f'RCS{phase}',1,f'CS{phase}_KELVIN');check(f'RCS{phase}',2,f'CSF{phase}')
  check(f'CCS{phase}',1,f'CSF{phase}');check(f'CCS{phase}',2,f'VOUTSNS{phase}')
  check(f'RSA{phase}',1,f'CS{phase}_KELVIN');check(f'RSB{phase}',2,'VOUT');assert pn[(f'RSA{phase}','2')]==pn[(f'RSB{phase}','1')]
  check(f'CBOOT{phase}',1,f'BOOST{phase}');check(f'CBOOT{phase}',2,f'SW{phase}');check(f'DBOOT{phase}',2,f'VCC{ic}')
for p,n in {1:'AUX_RT',2:'AUX_PG',3:'VIN_RAW',4:'VIN_RAW',5:'AUX_SW',6:'AUX_BOOT',7:'AUX_VCC',8:'AUX_FB',9:'PGND'}.items():check('U20',p,n)
for p,n in {1:'AUX5',2:'PGND',3:'AUX5',5:'LOGIC3V3'}.items():check('U21',p,n)
check('LAUX1',1,'AUX_SW');check('LAUX1',2,'AUX5');check('RAUXTOP1',1,'AUX5');check('RAUXTOP1',2,'AUX_FB');check('RAUXBOT1',1,'AUX_FB');check('RAUXBOT1',2,'PGND');check('RAG1',1,'AGND');check('RAG1',2,'PGND')
# Adjustable-mode divider guidance must be checked independently of layout/ERC.
for ref,pin,net in [('RFBT1',1,'VOUT_FB'),('RFBT1',2,'FB6'),('RFBB1',1,'FB6'),('RFBB1',2,'AGND')]:check(ref,pin,net)
values={c.attrib['ref']:c.findtext('value') for c in e.findall('./components/comp')}
def resistor_value(text):
 v=text.split()[0].lower()
 return float(v[:-1])*1000 if v.endswith('k') else float(v)
rt,rb=resistor_value(values['RFBT1']),resistor_value(values['RFBB1']);rth=rt*rb/(rt+rb);setpoint=.6*(1+rt/rb)
assert rth>5000,'FB divider outside TI adjustable-output impedance guidance'
assert 6.125<=setpoint<=6.375,'Nominal feedback ratio does not target the specified output'
# Execute the actual netlisted DFF network at750kHz; pin connections determine state transitions.
ffs=[('U11',1),('U11',2),('U12',1),('U12',2),('U13',1),('U13',2)];state={x:0 for x in ffs}
pins={1:dict(clr=1,d=2,clk=3,pre=4,q=5,qn=6),2:dict(clr=13,d=12,clk=11,pre=10,q=9,qn=8)}
def env(por):
 z={'LOGIC3V3':1,'PGND':0,'POR_N':por,'CLK750K':1}
 for ref,unit in ffs:
  z[pn[(ref,str(pins[unit]['q']))]]=state[(ref,unit)];z[pn[(ref,str(pins[unit]['qn']))]]=1-state[(ref,unit)]
 return z
def val(ref,pin,z):return z[pn[(ref,str(pin))]]
def asynchronous(por):
 for _ in range(3):
  z=env(por)
  for ref,u in ffs:
   if not val(ref,pins[u]['clr'],z):state[(ref,u)]=0
   elif not val(ref,pins[u]['pre'],z):state[(ref,u)]=1
seq=[]
for cycle in range(90):
 por=int(cycle>=4);asynchronous(por);before=env(por);oldC=before['CLK_C'];new={}
 for ref,u in ffs:
  p=pins[u]
  if pn[(ref,str(p['clk']))]=='CLK750K':new[(ref,u)]=0 if not val(ref,p['clr'],before)else val(ref,p['d'],before)
 state.update(new);asynchronous(por);z=env(por)
 if oldC==0 and z['CLK_C']==1:
  state[('U13',2)]=1 if z['RESET_SYNC_N']else 0
 z=env(por)
 if cycle>30:seq.append([z['CLK_A'],z['CLK_B'],z['CLK_C']])
assert len({tuple(x)for x in seq})==6
assert all(seq[i]==seq[i+6]for i in range(len(seq)-6))
window=seq[-12:];rises=[]
for ch in range(3):
 edge=[i for i in range(1,12)if window[i-1][ch]==0 and window[i][ch]==1];rises.append(edge[0]);assert sum(x[ch]for x in window)==6
assert [(x-rises[0])%6 for x in rises]==[0,1,2]
for run in [0,1]:
 for fault in [0,1]:
  z=env(1);z.update(RUN_ENABLE=run,FAULT_OK=fault);actual=val('U16',1,z)&val('U16',2,z)&val('U16',13,z);assert actual==(run&fault)
asynchronous(0);assert env(0)['CLOCK_STARTED']==0
rc=json.loads((K/'erc.json').read_text());violations=[x for sh in rc['sheets']for x in sh['violations']];assert not violations
parts=e.findall('./components/comp');assert len(parts)==283
out={'component_count':len(parts),'sheet_count':5,'functional_pin_net_checks':checks,'six_shunt_series_checks':6,'logic_source':'Actual exported U11/U12/U13 and U16 pin nets','Johnson_period_steps':6,'phase_offsets_steps':[0,1,2],'duty_fraction':.5,'assert_reset_clears_started':True,'enable_truth_table_checked':True,'default_external_permits_disable_converter':True,'clock_loss_watchdog_present':False,'ERC_errors':0,'ERC_warnings':0,'power_flags':'5intent declarations:2external/source boundaries,VIN_RAW/VIN_PROTECTED;post-inductorAUX5;PGND andAGNDreturns. Not proof of supply or isolator qualification.','hardware_timing_or_load_qualified':False}
out['feedback_divider']={'top_ohm':rt,'bottom_ohm':rb,'thevenin_ohm':rth,'nominal_setpoint_V':setpoint,'adjustable_impedance_guidance_pass':True,'startup_mode_detection_simulated':False}
(R/'design-history/06-ti-board-layout/results/functional_connectivity.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
