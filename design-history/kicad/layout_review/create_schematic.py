"""Reproduce review-only schematic from step5; retain failed gates, add physical bulk/interfaces."""
from pathlib import Path
import csv,json,re
R=Path(__file__).resolve().parent
source=(R.parent/'integrated_six_phase/create_integrated.py').read_text()
# Step12 feedback-divider ECO; retain the older integration checkpoint unchanged.
source=source.replace("'RFBT1','9.417k 0.01%'","'RFBT1','94.2k 0.01%'").replace("'RFBB1','1k 0.01%'","'RFBB1','10k 0.01%'")
insert=r'''
sh=new_sheet('bulk_interfaces',5,'Bulk capacitors and prototype power interfaces')
st('BULK / INTERFACES | REVIEW DRAFT - EXTERNAL PROTECTION REQUIRED',15,13,2.5)
st('Pin1 of every bulk capacitor is POSITIVE. Main input fault isolation/clamping is external and not implemented here.',15,23,1.4)
for j in range(48):
 col=j%12;row=j//12;x=27+31*col;y=48+43*row
 cap('COUT'+str(j+1),'2700u/16V +1',x,y,'VOUT','PGND')
 ns['parts'][-1].update(manufacturer='Nippon Chemi-Con',mpn='APSG160ELL272MJ20S')
for j in range(6):
 x=35+j*58;cap('CIBULK'+str(j+1),'220u/50V +1 PROV',x,224,'VIN_PROTECTED','PGND')
 ns['parts'][-1].update(manufacturer='Nichicon',mpn='UHW1H221MPD')
chipdef('PORT1',[(1,'POWER','passive')],[])
for j,(ref,net) in enumerate([('JIN1','VIN_PROTECTED'),('JIN2','PGND'),('JOUTP1','VOUT'),('JOUTN1','PGND'),('JOUTP2','VOUT'),('JOUTN2','PGND'),('JAUX1','VIN_RAW'),('JAUX2','PGND')]):
 chip('PORT1',ref,'M5 Cu collector'if j<6 else'AUX ONLY',65+(j%4)*70,246+(j//4)*26,{'1':net},'CUSTOM - NOT QUALIFIED','Custom mechanical')
finish(sh)
# Add three MLCCs per phase to the existing one; four10u/50V nominal per phase.
ns['parts']=[];ns['a']=[];ns['root']=rootid
for n in range(1,7):
 col=(n-1)%3;row=(n-1)//3;x=20+180*col;y=50+148*row
 for j in range(1,4):cap(f'CIN{100+(n-1)*3+j}','10u/50V Ceff>=4u',x+30+40*(j-1),y+121,'VIN_PROTECTED','PGND')
for n in range(1,7):
 col=(n-1)%3;row=(n-1)//3;x=20+180*col;y=50+148*row
 res('RVS'+str(n),'0R KELVIN TAP',x+145,y+101,'VOUT',f'VOUTSNS{n}')
res('RFBV1','0R TERMINAL TAP',280,395,'VOUT','VOUT_FB')
allparts.extend(ns['parts'])
p=R/'buck_integrated.kicad_sch';t=p.read_text();pos=t.rfind('(sheet_instances');t=t[:pos]+'\n'.join(ns['a'])+'\n'+t[pos:];p.write_text(t)
'''
# Quiet negative-current-sense and output-terminal feedback nets.
source=source.replace("26:'VOUT'","26:f'VOUTSNS{a}'").replace("5:'VOUT'","5:f'VOUTSNS{b}'").replace("f'CSF{n}','VOUT')","f'CSF{n}',f'VOUTSNS{n}')").replace("38,267,'VOUT','FB6'","38,267,'VOUT_FB','FB6'")
source=source.replace('# Write child sheets, project-local symbols, hierarchy and merged engineering inventory.',insert+'\n# Write child sheets, project-local symbols, hierarchy and merged engineering inventory.')
source=source.replace("'paper \"A3\"'", "'paper \"A3\"'")
source=source.replace('Controllers, clock and bias are on child sheets; bulk banks and fault isolation remain unfinished.','Controllers, clock, bias and provisional bulk banks are on child sheets; input fault isolation remains unfinished.').replace('no footprint/pad audit completed.','review land patterns assigned; qualification remains open.')
source=source.replace('rev "0.5 PROTOTYPE DRAFT"','rev "0.6 LAYOUT REVIEW"').replace('No footprint/pad audit completed.','Review footprints assigned separately; no manufacturing release.').replace('No footprint/pad audit completed.','Review footprints assigned separately; no manufacturing release.')
source=source.replace('x=20+j*180;y=330','x=20+(j%3)*180;y=330+(j//3)*55')
source=source.replace("sheets.append(f'(sheet(at {x} {y})(size 145 14)","sheets.append(f'(sheet(at {x} {y})(size 145 14)")
source=source.replace("'sheet_count':4","'sheet_count':5").replace("'sheets':4","'sheets':5")
exec(compile(source,str(R/'_integrated_source.py'),'exec'),{'__file__':str(R/'_integrated_source.py')})
# Assign review footprint names on every actual symbol; precise pin sets are checked against PCB.
parts=list(csv.DictReader((R/'working_parts.csv').open()));mapping={}
for c in parts:
 r=c['reference'];v=c['value']
 if r.startswith('Q'):fp='Review:TI_Q5B_5x6'
 elif re.fullmatch('L[1-6]',r):fp='Review:WE_HCFT_2520_74437625200122'
 elif r.startswith(('RSA','RSB')):fp='Review:CSS2H_3920_Kelvin'
 elif re.fullmatch('U[1-3]',r):fp='Review:TI_RHA0040N'
 elif r=='U20':fp='Review:TI_RPE0009B'
 elif r=='U21' or r=='U15':fp='Package_TO_SOT_SMD:SOT-23-5'
 elif r=='U14':fp='Package_TO_SOT_SMD:SOT-23-6'
 elif r.startswith('U'):fp='Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
 elif r=='X1':fp='Oscillator:Oscillator_SMD_Abracon_ASV-4Pin_7.0x5.1mm'
 elif r=='JCTRL1':fp='Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical'
 elif r.startswith('J'):fp='Review:Collector_M5' if r not in ['JAUX1','JAUX2']else'TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm'
 elif r.startswith('COUT'):fp='Review:CP_D10_P5_H21p5'
 elif r.startswith('CIBULK'):fp='Review:CP_D10_P5_H21p5'
 elif r=='LAUX1':fp='Review:Aux_L_6x6_PROVISIONAL'
 elif r.startswith('D'):fp='Diode_SMD:Nexperia_CFP3_SOD-123W'
 elif r.startswith('R'):fp='Resistor_SMD:R_0603_1608Metric'
 elif r.startswith('C'):
  size='1210'if r.startswith('CIN')or r.startswith('CAUXOUT')else'1206'if r.startswith(('CBOOT','CVCC','CSS','CLDO'))else'0603'
  fp='Capacitor_SMD:C_'+{'1210':'1210_3225Metric','1206':'1206_3216Metric','0603':'0603_1608Metric'}[size]
 else:raise ValueError(r)
 mapping[r]=fp;c['footprint']=fp;c['status']='LAYOUT REVIEW ONLY - NOT QUALIFIED'
 if re.fullmatch('CIN[1-6]',r):c['value']='10u/50V Ceff>=4u'
for p in R.glob('*.kicad_sch'):
 text=p.read_text()
 # Every generated instance is a one-line symbol; library definitions have no lib_id.
 lines=[]
 for line in text.splitlines():
  if line.startswith('(symbol(lib_id'):
   ref=re.search(r'\(property "Reference" "([^"]+)"',line)[1]
   if ref in mapping:
    line=line.replace('(property "Footprint" ""','(property "Footprint" '+json.dumps(mapping[ref]))
    row=next(c for c in parts if c['reference']==ref)
    if row['mpn']:line=line.replace('(property "MPN" ""','(property "MPN" '+json.dumps(row['mpn']))
    if re.fullmatch('CIN[1-6]',ref):line=line.replace('4.7u/50V PROV','10u/50V Ceff>=4u')
  lines.append(line)
 p.write_text('\n'.join(lines)+'\n')
with (R/'working_parts.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=parts[0],lineterminator='\n');w.writeheader();w.writerows(parts)
(R/'footprint_map.json').write_text(json.dumps(mapping,indent=2)+'\n')
(R/'fp-lib-table').write_text('(fp_lib_table\n (version 7)\n (lib (name "Review")(type "KiCad")(uri "${KIPRJMOD}/Review.pretty")(options "")(descr "Review-only audited pin mappings; see package audit")))\n')
print('Review schematic',len(parts),'components; all footprints assigned for review')

# Repeatable review notices; physical power-down correction remains unresolved.
import uuid
for name in ['controllers','aux_bias']:
 p=R/(name+'.kicad_sch');t=p.read_text();pos=t.rfind('\n)')
 msg='VIN/VCCX interruption sequencing remains unresolved. TI requires VIN above external VCCX. DO NOT ENERGIZE.'
 t=t[:pos]+'\n(text '+json.dumps(msg)+'(at 15.24 31.75 0)(effects(font(size 1.3 1.3))(justify left top))(uuid '+str(uuid.uuid4())+'))'+t[pos:];p.write_text(t)
(R/'expected_parts.json').write_text(json.dumps({'count':len(parts),'sheets':5,'FETs':18,'power_inductors':6,'shunts':12,'status':'Review land patterns assigned; compensation,bias sequencing,protection,thermal,density and dual-source qualification OPEN'},indent=2)+'\n')
