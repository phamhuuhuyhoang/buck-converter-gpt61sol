"""Four-sheet electrical prototype draft. Controller/logic/bias added; qualification remains open."""
from pathlib import Path
import json,re,csv,uuid,math
R=Path(__file__).resolve().parent;SRC=R.parent/'selected_six_phase/create_power_stage.py'
s=SRC.read_text().replace('buck_selected','buck_integrated').replace('(paper "A3")','(paper "A2")').replace('20+130*col;y=45+102*row','20+180*col;y=50+148*row').replace("'220n/25V PROV'","'4.7u/25V Ceff>=2u'").replace("'100V bootstrap TBD'","'PMEG4020ER PROV'").replace("netstub('DRV5',x+81.92,y+23)","netstub(f'VCC{(n+1)//2}',x+81.92,y+23)")
s=s.replace("part('L',f'L{n}'", "resistor(f'RGOFFH{n}','0.47R PROV',x+145,y+45,f'HOL{n}',f'GH{n}')\n resistor(f'RGOFFLA{n}','0.47R PROV',x+145,y+60,f'LOL{n}',f'GL{n}A')\n resistor(f'RGOFFLB{n}','0.47R PROV',x+145,y+75,f'LOL{n}',f'GL{n}B')\n part('L',f'L{n}'")
s=s.replace('Controller, bias, bulk banks and protection are interfaces under development.','Controllers, clock and bias are on child sheets; bulk banks and fault isolation remain unfinished.')
s=s.replace('15,254','15,350').replace('15,262','15,360').replace('15,270','15,370').replace('DRV5 bias, 125 kHz clocks, bulk input/output banks, fault isolation and controllers are not implemented on this sheet.','HO/HOL and LO/LOL use independent pull-up / pull-down resistors. See controller, clock and auxiliary sheets.')
s=s.replace('rev "0.4 DRAFT"','rev "0.5 PROTOTYPE DRAFT"')
# Orient net labels away from symbol bodies for readable pin names.
s=s.replace('def label(n,x,y):','def label(n,x,y,angle=0):').replace('(shape bidirectional)(at {x} {y} 0)(effects(font(size 1.1 1.1))(justify left))','(shape bidirectional)(at {x} {y} 0)(effects(font(size 1.1 1.1))(justify {"right" if angle==0 else "left"}))').replace('label(n,xx,y)','label(n,xx,y,0 if left else 180)')
ns={'__file__':str(Path(__file__).resolve())};exec(compile(s,str(SRC),'exec'),ns)
rootid=ns['root'];base_lib=ns['lib'];allparts=list(ns['parts']);extra_defs={};chipmaps={};child_sheets=[]
U=ns['U'];q=ns['q']

def new_sheet(file,page,title):
 uid=U();suid=U();ns['a']=[];ns['parts']=[];ns['root']=rootid+'/'+suid
 return {'file':file,'page':page,'title':title,'uuid':uid,'sheet_uuid':suid}
def st(s,x,y,size=1.7):ns['txt'](s,x,y,size)
def res(*a,**k):ns['resistor'](*a,**k)
def cap(*a,**k):ns['capacitor'](*a,**k)
def nc(x,y):ns['a'].append(f'(no_connect(at {x} {y})(uuid {U()}))')
def chipdef(kind,left,right):
 h=max(len(left),len(right))*1.27+2.54;body=f'(rectangle(start -17.78 {h})(end 17.78 {-h})(stroke(width .254)(type default))(fill(type background)))';pins=[];m={}
 for side,ls in [(-1,left),(1,right)]:
  for j,(num,name,typ) in enumerate(ls):
   y=((len(ls)-1)/2-j)*2.54;x=side*20.32
   pins.append(ns['pin'](str(num),name,x,y,0 if side<0 else 180,2.54,typ));m[str(num)]=(x,y,name,typ)
 extra_defs[kind]=f'(symbol "Selected:{kind}"(pin_names(offset .508))(in_bom yes)(on_board yes)(property "Reference" "U"(at 0 {h+3.81} 0)(effects(font(size 1.27 1.27))))(property "Value" {q(kind)}(at 0 {-h-3.81} 0)(effects(font(size 1.27 1.27))))(symbol "{kind}_0_1" {body})(symbol "{kind}_1_1" {"".join(pins)}))'
 chipmaps[kind]=(m,h)
def chip(kind,ref,value,x,y,nets,mpn='',mfg='Texas Instruments'):
 m,h=chipmaps[kind];uid=U()
 ns['a'].append(f'(symbol(lib_id "Selected:{kind}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(dnp no)(uuid {uid})(property "Reference" {q(ref)}(at {x} {y-h-3.81} 0)(effects(font(size 1.5 1.5))))(property "Value" {q(value)}(at {x} {y+h+3.81} 0)(effects(font(size 1.27 1.27))))(property "Footprint" ""(at {x} {y} 0)(effects(font(size 1.27 1.27))(hide yes)))(property "MPN" {q(mpn)}(at {x} {y} 0)(effects(font(size 1.27 1.27))(hide yes)))(instances(project "buck_integrated"(path "/{ns["root"]}"(reference {q(ref)})(unit 1)))))')
 for pin,(px,py,name,typ)in m.items():
  if nets.get(pin) is None:nc(x+px,y-py)
  else:ns['netstub'](nets[pin],x+px,y-py,px<0)
 ns['parts'].append({'reference':ref,'value':value,'manufacturer':mfg,'mpn':mpn,'status':'PROTOTYPE DRAFT - QUALIFICATION OPEN','footprint':'UNASSIGNED - AUDIT REQUIRED'})
def finish(sh):
 sh['elements']='\n'.join(ns['a']);child_sheets.append(sh);allparts.extend(ns['parts'])
def numbered(d):return {str(k):v for k,v in d.items()}
# Physical LM5143A-Q1 pin map, including exposed ground pad41.
left=[(25,'VIN','power_in'),(6,'VCCX','power_in'),(15,'VCC_A','power_out'),(16,'VCC_B','passive'),(36,'VDDA','power_out'),(35,'AGND','power_in'),(17,'PGND1','power_in'),(14,'PGND2','power_in'),(41,'EP','passive'),(31,'EN1','input'),(40,'EN2','input'),(33,'DEMB/SYNC','input'),(34,'MODE','input'),(38,'DITH','input'),(37,'RT','input'),(32,'RES','passive'),(30,'SS1','passive'),(1,'SS2','passive'),(28,'FB1','input'),(3,'FB2','input')]
right=[(29,'COMP1','passive'),(2,'COMP2','passive'),(27,'CS1','input'),(26,'VOUT1','input'),(22,'HO1','output'),(23,'HOL1','output'),(20,'HB1','passive'),(21,'SW1','passive'),(18,'LO1','output'),(19,'LOL1','output'),(24,'PG1','open_collector'),(4,'CS2','input'),(5,'VOUT2','input'),(9,'HO2','output'),(8,'HOL2','output'),(11,'HB2','passive'),(10,'SW2','passive'),(13,'LO2','output'),(12,'LOL2','output'),(7,'PG2','open_collector'),(39,'SYNCOUT','output')]
chipdef('LM5143A_Q1',left,right)
sh=new_sheet('controllers',2,'TI primary and two secondary controllers')
st('TI CONTROLLER CIRCUIT | PRIMARY + TWO SECONDARIES',15,13,3)
st('MODE/FB configuration disables five secondary error amplifiers. Compensation remains provisional.',15,23)
for ic in range(1,4):
 a=2*ic-1;b=a+1;x=70+130*(ic-1);y=86
 nets=numbered({25:'VIN_PROTECTED',6:'AUX5',15:f'VCC{ic}',16:f'VCC{ic}',36:f'VDDA{ic}',35:'AGND',17:'PGND',14:'PGND',41:'PGND',31:'ENABLE6',40:'ENABLE6',33:['CLK_A','CLK_B','CLK_C'][ic-1],34:f'VDDA{ic}',38:f'VDDA{ic}',37:f'RT{ic}',32:f'RES{ic}',30:'SS_SHARED',1:'SS_SHARED',28:'FB6' if ic==1 else f'VDDA{ic}',3:'AGND'if ic==1 else f'VDDA{ic}',29:'COMP_SHARED',2:'COMP_SHARED',27:f'CSF{a}',26:'VOUT',22:f'TG{a}',23:f'HOL{a}',20:f'BOOST{a}',21:f'SW{a}',18:f'BG{a}',19:f'LOL{a}',24:f'PG{a}',4:f'CSF{b}',5:'VOUT',9:f'TG{b}',8:f'HOL{b}',11:f'BOOST{b}',10:f'SW{b}',13:f'BG{b}',12:f'LOL{b}',7:f'PG{b}',39:None})
 chip('LM5143A_Q1',f'U{ic}','LM5143A-Q1',x,y,nets,'LM5143QRHARQ1')
 res(f'RRT{ic}','178k PROV',x-25,134,f'RT{ic}','AGND')
 cap(f'CRES{ic}','10n PROV',x+24,143,f'RES{ic}','AGND')
 cap(f'CVDDA{ic}','470n',x-34,157,f'VDDA{ic}','AGND')
 cap(f'CVCCA{ic}','10u Ceff>=5u',x,157,f'VCC{ic}','PGND')
 cap(f'CVCCB{ic}','10u Ceff>=5u',x+34,157,f'VCC{ic}','PGND')
 cap(f'CVCCX{ic}','10u',x,183,'AUX5','PGND')
 cap(f'CVIN{ic}','100n/50V',x+34,183,'VIN_PROTECTED','PGND')
 for j,n in enumerate([a,b]):
  res(f'RCS{n}','10R PROV',x-25,201+j*17,f'CS{n}_KELVIN',f'CSF{n}')
  cap(f'CCS{n}','1n C0G PROV',x+24,205+j*17,f'CSF{n}','VOUT')
  res(f'RPG{n}','10k',x-25,238+j*10,'LOGIC3V3',f'PG{n}')
# Common analog parts are shown along lower margin, away from per-controller networks.
res('RFBT1','9.417k 0.01%',38,267,'VOUT','FB6');res('RFBB1','1k 0.01%',125,267,'FB6','AGND')
res('RCOMP1','15k PROV',213,267,'COMP_SHARED','COMP_Z');cap('CCOMP1','22n PROV',280,266,'COMP_Z','AGND');cap('CHF1','470p PROV',350,242,'COMP_SHARED','AGND');cap('CSS1','2.2u PROV',395,242,'SS_SHARED','AGND')
st('Aux bias, reset and three-phase clocks are supplied by the other sheets. AGND joins PGND at one Kelvin star.',15,282,1.3)
finish(sh)
# Clock: dual-counter plus3dual flip-flops; raw POR asserts asynchronously, release is synchronized.
chipdef('HC393',[(1,'CLK1','input'),(2,'MR1','input'),(13,'CLK2','input'),(12,'MR2','input'),(14,'VCC','power_in'),(7,'GND','power_in')],[(3,'QA1','output'),(4,'QB1','output'),(5,'QC1','output'),(6,'QD1','output'),(11,'QA2','output'),(10,'QB2','output'),(9,'QC2','output'),(8,'QD2','output')])
chipdef('LVC74',[(1,'CLR1_N','input'),(2,'D1','input'),(3,'CLK1','input'),(4,'PRE1_N','input'),(13,'CLR2_N','input'),(12,'D2','input'),(11,'CLK2','input'),(10,'PRE2_N','input'),(14,'VCC','power_in'),(7,'GND','power_in')],[(5,'Q1','output'),(6,'Q1_N','output'),(9,'Q2','output'),(8,'Q2_N','output')])
chipdef('INV1G04',[(2,'A','input'),(5,'VCC','power_in'),(3,'GND','power_in')],[(4,'Y','output'),(1,'NC','no_connect')])
chipdef('HC11',[(1,'1A','input'),(2,'1B','input'),(13,'1C','input'),(3,'2A','input'),(4,'2B','input'),(5,'2C','input'),(9,'3A','input'),(10,'3B','input'),(11,'3C','input'),(14,'VCC','power_in'),(7,'GND','power_in')],[(12,'1Y','output'),(6,'2Y','output'),(8,'3Y','output')])
chipdef('TPS3808',[(6,'VDD','power_in'),(5,'SENSE','input'),(3,'MR_N','input'),(2,'GND','power_in')],[(1,'RESET_N','open_collector'),(4,'CT','passive')])
chipdef('XO4',[(4,'VDD','power_in'),(1,'OE','input'),(2,'GND','power_in')],[(3,'OUT','output')])
chipdef('HEADER10',[(i,f'PIN{i}','passive')for i in range(1,6)],[(i,f'PIN{i}','passive')for i in range(6,11)])
sh=new_sheet('clock_reset',3,'Clock generation and enable interlock')
st('CLOCK / RESET / ENABLE | 6 MHz / 8 / 6 = 125 kHz',15,13,3)
st('Logic prototype: exact XO/logic manufacturer alternates and timing still require qualification.',15,23)
chip('XO4','X1','6MHz XO 3.3V PROV',48,62,numbered({4:'LOGIC3V3',1:'LOGIC3V3',2:'PGND',3:'XO6M'}),'ASV family,6MHz ordering TBD','Abracon')
chip('HC393','U10','SN74HC393D',155,62,numbered({1:'XO6M',2:'POR_H',13:'PGND',12:'LOGIC3V3',14:'LOGIC3V3',7:'PGND',3:None,4:None,5:'CLK750K',6:None,11:None,10:None,9:None,8:None}),'SN74HC393D')
chip('INV1G04','U15','SN74LVC1G04DBVR',48,111,numbered({2:'POR_N',5:'LOGIC3V3',3:'PGND',4:'POR_H',1:None}),'SN74LVC1G04DBVR')
chip('LVC74','U11','SN74LVC74AD RESET SYNC',155,134,numbered({1:'POR_N',2:'LOGIC3V3',3:'CLK750K',4:'LOGIC3V3',13:'POR_N',12:'POR_SYNC1',11:'CLK750K',10:'LOGIC3V3',14:'LOGIC3V3',7:'PGND',5:'POR_SYNC1',6:None,9:'RESET_SYNC_N',8:None}),'SN74LVC74AD')
chip('LVC74','U12','SN74LVC74AD JOHNSON A/B',278,68,numbered({1:'RESET_SYNC_N',2:'CLK_C_N',3:'CLK750K',4:'LOGIC3V3',13:'RESET_SYNC_N',12:'CLK_A',11:'CLK750K',10:'LOGIC3V3',14:'LOGIC3V3',7:'PGND',5:'CLK_A',6:None,9:'CLK_B',8:None}),'SN74LVC74AD')
chip('LVC74','U13','SN74LVC74AD C/STARTED',278,145,numbered({1:'RESET_SYNC_N',2:'CLK_B',3:'CLK750K',4:'LOGIC3V3',13:'RESET_SYNC_N',12:'LOGIC3V3',11:'CLK_C',10:'LOGIC3V3',14:'LOGIC3V3',7:'PGND',5:'CLK_C',6:'CLK_C_N',9:'CLOCK_STARTED',8:None}),'SN74LVC74AD')
chip('TPS3808','U14','TPS3808G33DBVR',48,175,numbered({6:'LOGIC3V3',5:'LOGIC3V3',3:'AUX_PG',2:'PGND',1:'POR_N',4:'POR_CT'}),'TPS3808G33DBVR')
res('RPOR1','10k',42,214,'LOGIC3V3','POR_N');cap('CPOR1','10n',88,214,'POR_CT','PGND')
chip('HC11','U16','SN74HC11D ENABLE AND',155,232,numbered({1:'CLOCK_STARTED',2:'RUN_ENABLE',13:'FAULT_OK',3:'PGND',4:'PGND',5:'PGND',9:'PGND',10:'PGND',11:'PGND',14:'LOGIC3V3',7:'PGND',12:'ENABLE6',6:None,8:None}),'SN74HC11D')
chip('HEADER10','JCTRL1','3.3V TEST / MONITOR ONLY',360,229,numbered({1:'RUN_CMD',2:'FAULT_CMD',3:'PG1',4:'PG2',5:'PG3',6:'PG4',7:'PG5',8:'PG6',9:'LOGIC3V3',10:'PGND'}),'TBD','TBD')
res('RRUN1','1k',277,210,'RUN_CMD','RUN_ENABLE');res('RRUNPD1','47k',277,220,'RUN_ENABLE','PGND');res('RFAULT1','1k',277,235,'FAULT_CMD','FAULT_OK');res('RFAULTPD1','47k',277,245,'FAULT_OK','PGND');res('RENPD1','4.7k',277,260,'ENABLE6','PGND')
for i,ref in enumerate(['X1','U10','U11','U12','U13','U14','U15','U16']):cap('CDEC'+ref,'100n',35+(i%4)*68,264+(i//4)*13,'LOGIC3V3','PGND')
st('CLOCK_STARTED verifies an initial C edge, not continuous clock health. RUN/FAULT default low; no autonomous fault latch yet.',15,31,1.3)
finish(sh)
# Auxiliary supply, pin maps verified from current TI manufacturer PDFs.
chipdef('LMR36506',[(4,'VIN','power_in'),(3,'EN','input'),(1,'RT','input'),(9,'GND','power_in')],[(5,'SW','output'),(6,'BOOT','passive'),(7,'VCC','power_out'),(8,'FB','input'),(2,'PGOOD','open_collector')])
chipdef('TPS7A20',[(1,'IN','power_in'),(3,'EN','input'),(2,'GND','power_in')],[(5,'OUT','power_out'),(4,'NC','no_connect')])
sh=new_sheet('aux_bias',4,'Auxiliary bias and logic supply')
st('AUXILIARY BIAS | 5.15 V / 0.25 A DESIGN LOAD',15,13,3)
st('VIN_RAW is upstream of the unfinished power-stage isolator. Supply transients and bootstrap Vf remain open.',15,23)
# ERC source declarations: external fixture rails, actual post-inductor rail, and its grounded returns.
extra_defs['PWR_FLAG']='(symbol "Selected:PWR_FLAG"(power)(pin_names(offset 0) hide)(pin_numbers hide)(in_bom no)(on_board no)(property "Reference" "#FLG"(at 0 3.81 0)(effects(font(size 1 1))(hide yes)))(property "Value" "PWR_FLAG"(at 0 -3.81 0)(effects(font(size 1 1))(hide yes)))(symbol "PWR_FLAG_0_1"(polyline(pts(xy 0 0)(xy -1.27 1.27)(xy 1.27 1.27)(xy 0 0))(stroke(width .254)(type default))(fill(type none))))(symbol "PWR_FLAG_1_1"(pin power_out line(at 0 0 90)(length 0)(name "pwr"(effects(font(size 1 1))))(number "1"(effects(font(size 1 1)))))))'
for j,name in enumerate(['VIN_RAW','VIN_PROTECTED','PGND','AUX5','AGND']):
 x=45+j*75;y=48;ref='#FLG'+str(j+1);uid=U()
 ns['a'].append(f'(symbol(lib_id "Selected:PWR_FLAG")(at {x} {y} 0)(unit 1)(in_bom no)(on_board no)(uuid {uid})(property "Reference" {q(ref)}(at {x} {y} 0)(effects(font(size 1 1))(hide yes)))(property "Value" "PWR_FLAG"(at {x} {y} 0)(effects(font(size 1 1))(hide yes)))(instances(project "buck_integrated"(path "/{ns["root"]}"(reference {q(ref)})(unit 1)))))')
 ns['netstub'](name,x,y)
st('Flags declare intended power sources/returns; VIN_RAW and VIN_PROTECTED still require the external fixture / unfinished isolator.',15,60,1.2)
chip('LMR36506','U20','LMR36506RFRPER FPWM',82,86,numbered({4:'VIN_RAW',3:'VIN_RAW',1:'AUX_RT',9:'PGND',5:'AUX_SW',6:'AUX_BOOT',7:'AUX_VCC',8:'AUX_FB',2:'AUX_PG'}),'LMR36506RFRPER')
cap('CAUXIN1','4.7u/50V',35,137,'VIN_RAW','PGND');cap('CAUXHF1','100n/50V',82,137,'VIN_RAW','PGND');cap('CAUXVCC1','1u/10V',129,137,'AUX_VCC','PGND')
res('RAUXRT1','39.2k',82,163,'AUX_RT','PGND');cap('CAUXBOOT1','100n/16V',162,86,'AUX_BOOT','AUX_SW')
ns['part']('L','LAUX1','47u Isat>=1A PROV',215,86,'TBD','TBD');ns['netstub']('AUX_SW',209.92,86);ns['netstub']('AUX5',220.08,86,False)
cap('CAUXOUT1','22u Ceff>=10u',240,132,'AUX5','PGND');cap('CAUXOUT2','22u Ceff>=10u',300,132,'AUX5','PGND')
res('RAUXTOP1','41.5k 0.01%',243,169,'AUX5','AUX_FB');res('RAUXBOT1','10k 0.01%',335,169,'AUX_FB','PGND');res('RAUXPG1','10k',335,87,'LOGIC3V3','AUX_PG')
chip('TPS7A20','U21','TPS7A2033PDBVR',82,224,numbered({1:'AUX5',3:'AUX5',2:'PGND',5:'LOGIC3V3',4:None}),'TPS7A2033PDBVR')
cap('CLDOIN1','2.2u Ceff>=1u',32,267,'AUX5','PGND');cap('CLDOOUT1','2.2u Ceff>=1u',142,267,'LOGIC3V3','PGND')
res('RAG1','0R KELVIN STAR',253,225,'AGND','PGND')
st('Do not connect6.25V output to VCCX: recommended bias max5.25V. No bias-rail overshoot qualification exists yet.',15,278,1.3)
finish(sh)
# Write child sheets, project-local symbols, hierarchy and merged engineering inventory.
all_lib=base_lib+''.join(extra_defs.values())
for sh in child_sheets:
 h=f'(kicad_sch(version 20250114)(generator "eeschema")(uuid {sh["uuid"]})(paper "A3")(title_block(title {q(sh["title"])})(rev "0.5 PROTOTYPE DRAFT"))(lib_symbols {all_lib})'
 (R/(sh['file']+'.kicad_sch')).write_text(h+'\n'+sh['elements']+'\n)\n')
p=R/'buck_integrated.kicad_sch';text=p.read_text();sheets=[]
for j,sh in enumerate(child_sheets):
 x=20+j*180;y=330
 sheets.append(f'(sheet(at {x} {y})(size 145 14)(uuid {sh["sheet_uuid"]})(property "Sheetname" {q(sh["title"])}(at {x} {y-2} 0)(effects(font(size 1.5 1.5))(justify left bottom)))(property "Sheetfile" {q(sh["file"]+".kicad_sch")}(at {x} {y+16} 0)(effects(font(size 1.5 1.5))(justify left top)))(instances(project "buck_integrated"(path "/{rootid}"(page "{sh["page"]}")))))')
text=text.replace('\n(sheet_instances','\n'+'\n'.join(sheets)+'\n(sheet_instances');p.write_text(text)
(R/'Selected.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")'+all_lib.replace('(symbol "Selected:','(symbol "')+')\n')
def snap(m):return '('+m[1]+' '+format(round(float(m[2])/1.27)*1.27,'.6f').rstrip('0').rstrip('.')+' '+format(round(float(m[3])/1.27)*1.27,'.6f').rstrip('0').rstrip('.')
for p in list(R.glob('*.kicad_sch'))+[R/'Selected.kicad_sym']:p.write_text(re.sub(r'\((at|xy)\s+(-?[0-9.]+)\s+(-?[0-9.]+)',snap,p.read_text()))
with (R/'working_parts.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=['reference','value','manufacturer','mpn','status','footprint'],lineterminator='\n');w.writeheader();w.writerows(allparts)
(R/'design_map.json').write_text(json.dumps({'root_uuid':rootid,'sheet_count':4,'component_count':len(allparts),'children':[{k:v for k,v in sh.items()if k!='elements'}for sh in child_sheets],'chip_pin_maps':{k:{n:{'name':v[2],'type':v[3]}for n,v in x[0].items()}for k,x in chipmaps.items()}},indent=2)+'\n')
print('Built integrated4sheet prototype draft with',len(allparts),'components')

(R/'expected_parts.json').write_text(json.dumps({'count':len(allparts),'FETs':18,'power_inductors':6,'shunts':12,'controller_ICs':3,'sheets':4,'status':'Integrated electrical draft; all footprints blank; bulk/fault circuits unfinished; transient qualification failed'},indent=2)+'\n')
