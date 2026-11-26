"""Selected six-phase electrical draft. No invented package qualification or production release."""
from pathlib import Path
import uuid,json,csv,re
R=Path(__file__).resolve().parent
U=lambda:str(uuid.uuid4())
root=U();parts=[];a=[]
def q(s):return json.dumps(str(s))
def txt(s,x,y,size=1.5):a.append(f'(text {q(s)} (at {x} {y} 0) (effects(font(size {size} {size}))(justify left top)) (uuid {U()}))')
def wire(x,y,xx,yy):
 if (x,y)==(xx,yy):return
 a.append(f'(wire(pts(xy {x} {y})(xy {xx} {yy}))(stroke(width 0)(type default))(uuid {U()}))')
def label(n,x,y):a.append(f'(global_label {q(n)} (shape bidirectional)(at {x} {y} 0)(effects(font(size 1.1 1.1))(justify left))(uuid {U()})(property "Intersheetrefs" "${{INTERSHEET_REFS}}"(at {x} {y} 0)(effects(font(size 1.1 1.1))(hide yes))))')
def netstub(n,x,y,left=True):
 xx=x-5.08 if left else x+5.08;wire(x,y,xx,y);label(n,xx,y)
def pin(n,name,x,y,ang=0,length=2.54,typ='passive'):
 return f'(pin {typ} line (at {x} {y} {ang})(length {length})(name {q(name)}(effects(font(size 1.1 1.1))))(number {q(n)}(effects(font(size 1.1 1.1)))))'
def symboldef(name,ref,body,pins):
 return f'(symbol "Selected:{name}" (pin_names(offset 0) hide)(pin_numbers hide)(in_bom yes)(on_board yes)(property "Reference" "{ref}"(at 0 5.08 0)(effects(font(size 1.1 1.1))))(property "Value" "{name}"(at 0 -5.08 0)(effects(font(size 1.1 1.1))))(symbol "{name}_0_1" {body})(symbol "{name}_1_1" {"".join(pins)}))'
line=lambda x,y,xx,yy:f'(polyline(pts(xy {x} {y})(xy {xx} {yy}))(stroke(width .254)(type default))(fill(type none)))'
resbody='(rectangle(start -2.54 1.27)(end 2.54 -1.27)(stroke(width .254)(type default))(fill(type none)))'
res=symboldef('R','R',resbody,[pin('1','1',-5.08,0),pin('2','2',5.08,0,180)])
ind=symboldef('L','L',line(-2.54,0,-1.905,1.27)+line(-1.905,1.27,-.635,-1.27)+line(-.635,-1.27,.635,1.27)+line(.635,1.27,1.905,-1.27)+line(1.905,-1.27,2.54,0),[pin('1','1',-5.08,0),pin('2','2',5.08,0,180)])
cap=symboldef('C','C',line(-2.54,1.27,2.54,1.27)+line(-2.54,-1.27,2.54,-1.27),[pin('1','1',0,5.08,270,3.81),pin('2','2',0,-5.08,90,3.81)])
# MOSFET pins deliberately enumerate every package lead. Stack all drain/source terminals electrically.
mb=line(-1.27,2.54,-1.27,-2.54)+line(0,3.81,0,-3.81)+line(0,3.81,2.54,3.81)+line(0,-3.81,2.54,-3.81)+line(-5.08,0,-1.27,0)
mos=symboldef('NMOS_8','Q',mb,[pin('4','G',-7.62,0,0,2.54,'input')]+[pin(str(i),'D',2.54,7.62,270,3.81)for i in [5,6,7,8]]+[pin(str(i),'S',2.54,-7.62,90,3.81)for i in [1,2,3]])
db=line(-2.54,1.27,-2.54,-1.27)+line(-2.54,1.27,2.54,0)+line(2.54,0,-2.54,-1.27)+line(2.54,1.27,2.54,-1.27)
diode=symboldef('D','D',db,[pin('2','A',-5.08,0),pin('1','K',5.08,0,180)])
lib=''.join([res,ind,cap,mos,diode])
def part(kind,ref,val,x,y,mpn='',mf='',note=''):
 uid=U();pref={'R':'R','L':'L','C':'C','NMOS_8':'Q','D':'D'}[kind]
 # Value/ref text is deliberately offset from wires; footprints are blank until land-pattern audit.
 a.append(f'(symbol(lib_id "Selected:{kind}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(dnp no)(uuid {uid})(property "Reference" {q(ref)}(at {x} {y-10 if kind=="NMOS_8" else y-3.2} 0)(effects(font(size 1.1 1.1))))(property "Value" {q(val)}(at {x} {y+11 if kind=="NMOS_8" else y+3.2} 0)(effects(font(size 1.1 1.1))))(property "Footprint" ""(at {x} {y} 0)(effects(font(size 1.1 1.1))(hide yes)))(property "Manufacturer" {q(mf)}(at {x} {y} 0)(effects(font(size 1.1 1.1))(hide yes)))(property "MPN" {q(mpn)}(at {x} {y} 0)(effects(font(size 1.1 1.1))(hide yes)))(property "Qualification" {q(note or "ENGINEERING DRAFT - NOT QUALIFIED")}(at {x} {y} 0)(effects(font(size 1.1 1.1))(hide yes)))(instances(project "buck_selected"(path "/{root}"(reference {q(ref)})(unit 1)))))')
 parts.append(dict(reference=ref,value=val,manufacturer=mf,mpn=mpn,status=note or 'DRAFT - NOT QUALIFIED',footprint='UNASSIGNED - AUDIT REQUIRED'))
def resistor(ref,val,x,y,n1=None,n2=None,mpn='',mf=''):
 part('R',ref,val,x,y,mpn,mf)
 if n1:netstub(n1,x-5.08,y)
 if n2:netstub(n2,x+5.08,y,False)
def capacitor(ref,val,x,y,n1,n2):
 part('C',ref,val,x,y);netstub(n1,x,y-5.08);netstub(n2,x,y+5.08)
txt('SELECTED SIX-PHASE POWER STAGE | ELECTRICAL DRAFT',15,13,3)
txt('125 kHz/phase; 2 kW / 6.25 V. Controller, bias, bulk banks and protection are interfaces under development.',15,23,1.8)
txt('Selected semiconductor lead map: S=1,2,3; G=4; D=5,6,7,8. All physical leads are explicitly netlisted.',15,30,1.5)
for n in range(1,7):
 col=(n-1)%3;row=(n-1)//3;x=20+130*col;y=45+102*row
 txt(f'PHASE {n} | {[0,180,60,240,120,300][n-1]} deg intended',x,y,1.7)
 hx=x+30;hy=y+22;lx=x+30;ly=y+60;lx2=x+50;sy=y+40
 part('NMOS_8',f'QH{n}','CSD18540Q5B',hx,hy,'CSD18540Q5B','Texas Instruments')
 netstub('VIN_PROTECTED',hx+2.54,hy-7.62)
 wire(hx+2.54,hy+7.62,hx+2.54,sy);netstub(f'SW{n}',hx+2.54,sy)
 wire(hx+2.54,sy,x+55.92,sy)
 resistor(f'RGH{n}','1R provisional',x+10,hy,f'TG{n}',None)
 wire(x+15.08,hy,hx-7.62,hy)
 resistor(f'RHPD{n}','100k',x+9,y+10,f'GH{n}',f'SW{n}')
 # The same explicit gate net links resistor output, MOS gate and pull-down.
 label(f'GH{n}',hx-7.62,hy)
 for suffix,qx in [('A',lx),('B',lx2)]:
  part('NMOS_8',f'QL{suffix}{n}','CSD18510Q5B',qx,ly,'CSD18510Q5B','Texas Instruments')
  wire(qx+2.54,ly-7.62,qx+2.54,sy)
  a.append(f'(junction(at {qx+2.54} {sy})(diameter 0)(color 0 0 0 0)(uuid {U()}))')
  if suffix=='B':
   wire(lx+2.54,ly+7.62,lx2+2.54,ly+7.62);label('PGND',lx+12.54,ly+7.62)
  # Labels keep the paired independent gate resistors clear of the power path.
  label(f'GL{n}{suffix}',qx-7.62,ly)
  resistor(f'RGL{suffix}{n}','1R provisional',x+87,y+61+(0 if suffix=='A'else 13),f'BG{n}',f'GL{n}{suffix}')
  resistor(f'RLPD{suffix}{n}','100k',x+87,y+86+(0 if suffix=='A'else 9),f'GL{n}{suffix}','PGND')
 part('L',f'L{n}','1.2uH',x+61,sy,'74437625200122','Wurth Elektronik')
 netstub(f'SW{n}',x+55.92,sy);wire(x+66.08,sy,x+70,sy)
 part('R',f'RSA{n}','0.3mR',x+75.08,sy,'CSS2H-3920R-L300F','Bourns')
 wire(x+80.16,sy,x+82.54,sy)
 part('R',f'RSB{n}','0.3mR',x+87.62,sy,'CSS2H-3920R-L300F','Bourns')
 netstub('VOUT',x+92.7,sy,False);label(f'CS{n}_KELVIN',x+70,sy)
 capacitor(f'CIN{n}','4.7u/50V PROV',x+113,y+18,'VIN_PROTECTED','PGND')
 capacitor(f'CBOOT{n}','220n/25V PROV',x+113,y+53,f'BOOST{n}',f'SW{n}')
 part('D',f'DBOOT{n}','100V bootstrap TBD',x+87,y+23);netstub('DRV5',x+81.92,y+23);netstub(f'BOOST{n}',x+92.08,y+23,False)
txt('INTERFACES: TG/BG gate-driver outputs; BOOST bootstrap; CS_KELVIN positive sense; VOUT negative Kelvin sense.',15,254,1.5)
txt('DRV5 bias, 125 kHz clocks, bulk input/output banks, fault isolation and controllers are not implemented on this sheet.',15,262,1.5)
txt('User authorized schematic development after review. No board-house or assembly release; no footprint/pad audit completed.',15,270,1.5)
head=f'(kicad_sch(version 20250114)(generator "eeschema")(uuid {root})(paper "A3")(title_block(title "Selected 6-phase buck power stage")(rev "0.4 DRAFT"))(lib_symbols {lib})'
(R/'Selected.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")'+lib.replace('(symbol "Selected:','(symbol "')+')\n')
(R/'sym-lib-table').write_text('(sym_lib_table\n  (version 7)\n  (lib (name "Selected") (type "KiCad") (uri "${KIPRJMOD}/Selected.kicad_sym") (options "") (descr "Selected power-stage draft symbols"))\n)\n')
(R/'buck_selected.kicad_sch').write_text(head+'\n'+'\n'.join(a)+f'\n(sheet_instances(path "/"(page "1"))))\n')
# Quantize every electrical endpoint to the standard50mil connection grid.
def snap(m):return '('+m[1]+' '+str(round(float(m[2])/1.27)*1.27)+' '+str(round(float(m[3])/1.27)*1.27)
for path in [R/'buck_selected.kicad_sch',R/'Selected.kicad_sym']:
 path.write_text(re.sub(r'\((at|xy)\s+(-?[0-9.]+)\s+(-?[0-9.]+)',snap,path.read_text()))
(R/'buck_selected.kicad_pro').write_text(json.dumps({'meta':{'filename':'buck_selected.kicad_pro','version':1}},indent=2)+'\n')
with (R/'working_parts.csv').open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=parts[0],lineterminator="\n");w.writeheader();w.writerows(parts)
(R/'expected_parts.json').write_text(json.dumps({'count':len(parts),'FETs':18,'inductors':6,'shunts':12,'status':'Power-stage sheet only, controller/bulk/bias/protection incomplete'},indent=2)+'\n')
print('Placed',len(parts),'electrical symbols; footprints intentionally unassigned')
