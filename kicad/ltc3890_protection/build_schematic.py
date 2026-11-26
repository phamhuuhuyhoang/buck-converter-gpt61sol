"""Generate the protection ECO without modifying the routed LTC3890 checkpoint."""
from pathlib import Path
import importlib.util
import json
import re
import shutil
import uuid

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / 'design-history/kicad/ltc3890_review'
PROJECT = 'buck_integrated'
spec = importlib.util.spec_from_file_location('pivot_sheet_tools', BASE/'build_schematic.py')
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
k.HERE = HERE
ROOT = k.ROOT
q = k.q
RES = k.RES
C0603 = k.C0603
C1206 = k.C1206
SOT23 = 'Package_TO_SOT_SMD:SOT-23'
SO8 = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
TSSOP8 = 'Package_SO:TSSOP-8_4.4x3mm_P0.65mm'
DDA = 'Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.81mm'
SMB = 'Diode_SMD:D_SMB'
IND = 'Inductor_SMD:L_Coilcraft_XAL6060-XXX'

titles = {'aux_bias':'VIN-derived 5.5 V and logic bias',
          'clock_reset':'125 kHz clock, hardware permit and latch',
          'protection':'VIN window and restart supervisor',
          'current_limit':'Aggregate current regulation and TRACK control',
          'bench_access':'Rear-side prototype validation probes'}
k.TITLES.update(titles)
for page, name in enumerate(('protection','current_limit','bench_access'),6):
    k.CHILDREN[name] = {
        'title':titles[name], 'file':name, 'page':page,
        'uuid':str(uuid.uuid5(uuid.UUID(ROOT),name)),
        'sheet_uuid':str(uuid.uuid5(uuid.UUID(ROOT),name+'-hierarchy'))
    }

new_symbols = []
placement = {}

def chip(name, left, right):
    layouts = k.pin_rows(tuple(x[0] for x in left),tuple(x[0] for x in right))
    k.PINS[name] = layouts
    h = max(len(left),len(right))*1.27 + 2.54
    pins = []
    for n, pin_name, kind in left+right:
        x,y = layouts[n]
        pins.append(f'(pin {kind} line(at {x} {-y:.4f} {0 if x<0 else 180})(length 2.54)'
                    f'(name {q(pin_name)}(effects(font(size 1 1))))(number "{n}"(effects(font(size 1 1)))))')
    new_symbols.append(f'(symbol "Selected:{name}"(pin_names(offset .508))(in_bom yes)(on_board yes)'
        f'(property "Reference" "U"(at 0 {h+2.54} 0)(effects(font(size 1.1 1.1))))'
        f'(property "Value" {q(name)}(at 0 {-h-2.54} 0)(effects(font(size 1.1 1.1))))'
        f'(symbol "{name}_0_1"(rectangle(start -17.78 {h})(end 17.78 {-h})(stroke(width .254)(type default))(fill(type background))))'
        f'(symbol "{name}_1_1"{"".join(pins)}))')


def rows(pin_labels):
    return [(i+1,name,'passive') for i,name in enumerate(pin_labels.split())]


chip('LMR36520',[(2,'VIN','power_in'),(3,'EN','input'),(1,'PGND','power_in'),(9,'EP','passive')],
     [(8,'SW','output'),(7,'BOOT','passive'),(6,'VCC','power_out'),(5,'FB','input'),(4,'PG','open_collector')])
chip('TLV1702',[(3,'UV_IN+','input'),(2,'UV_IN-','input'),(5,'OV_IN+','input'),(6,'OV_IN-','input'),
                (8,'V+','power_in'),(4,'GND','power_in')],
     [(1,'UV_OUT','open_collector'),(7,'OV_OUT','open_collector')])
chip('LM4040A25',[(1,'K','passive'),(2,'A','passive')],[(3,'NC','no_connect')])
chip('STM32G031K',rows('PB9 PC14 PC15 VDD VSS PF2-NRST PA0 PA1 PA2 PA3 PA4 PA5 PA6 PA7 PB0 PB1'),
     [(i+17,n,'passive') for i,n in enumerate('PB2 PA8 PA9_NC PC6 PA10_NC PA11 PA12 PA13 PA14 PA15 PB3 PB4 PB5 PB6 PB7 PB8'.split())])
chip('INA240A1',[(2,'IN+','input'),(3,'IN-','input'),(5,'VS','power_in'),(1,'GND','power_in'),
                (4,'GND','power_in'),(6,'REF2','input'),(7,'REF1','input')],[(8,'OUT','output')])
chip('TLV9064',[(3,'A+','input'),(2,'A-','input'),(5,'B+','input'),(6,'B-','input'),
                (10,'C+','input'),(9,'C-','input'),(12,'D+','input'),(13,'D-','input'),
                (4,'V+','power_in'),(11,'V-','power_in')],
     [(1,'A_OUT','output'),(7,'B_OUT','output'),(8,'C_OUT','output'),(14,'D_OUT','output')])
chip('NMOS_SOT23',[(1,'G','input'),(2,'S','passive')],[(3,'D','passive')])
k.PINS['L'] = {1:(-5.08,0),2:(5.08,0)}

k.PINS['PROBE_PAD'] = {1:(-5.08,0)}
new_symbols.append('(symbol "Selected:PROBE_PAD"(pin_names hide)(pin_numbers hide)'
                   '(in_bom no)(on_board yes)'
                   '(property "Reference" "TP"(at 0 4 0)(effects(font(size 1.1 1.1))))'
                   '(property "Value" "PROBE_PAD"(at 0 -4 0)(effects(font(size 1.1 1.1))))'
                   '(symbol "PROBE_PAD_0_1"(circle(center 0 0)(radius 1.1)'
                   '(stroke(width .254)(type default))(fill(type none))))'
                   '(symbol "PROBE_PAD_1_1"(pin passive line(at -5.08 0 0)(length 3.98)'
                   '(name "Probe"(effects(font(size 1.1 1.1))))(number "1"(effects(font(size 1.1 1.1)))))))')


def setpos(ref, pos):
    if pos is not None:
        placement[ref] = (*pos, True) if len(pos)==3 else pos

def add(s,dev,ref,value,x,y,nets,fp,mpn='',pos=None,mf='Texas Instruments'):
    s.add(dev,ref,value,x,y,nets,fp,mpn,mf if mpn else '')
    setpos(ref,pos)

def r(s,ref,val,x,y,a,b,pos=None):
    s.r(ref,val,x,y,a,b)
    setpos(ref,pos)

def c(s,ref,val,x,y,a,b,pos=None,fp=C0603):
    s.c(ref,val,x,y,a,b,fp)
    setpos(ref,pos)


def bias():
    s=k.Sheet('aux_bias')
    s.note('MAIN INPUT BIAS | 5.5 V / 2 A AND 3.3 V LOGIC',15,17,2.6)
    s.note('AUX5V5 and LOGIC3V3 derive from VIN_PROTECTED. BIAS_OK gates controller RUN in hardware.',15,28)
    s.note('A reverse Schottky limits differential voltage on input collapse. Fast hot-unplug and hard-short sequencing require validation.',15,38)
    for n,net in enumerate(('VIN_PROTECTED','PGND','AUX5V5','AGND'),1):
        add(s,'PWR_FLAG',f'#FLG{n}','PWR_FLAG',45+72*(n-1),54,{1:net},'')
    add(s,'LMR36520','U20','LMR36520ADDAR',95,106,{1:'PGND',2:'VIN_PROTECTED',3:'VIN_PROTECTED',
        4:'BIAS_OK',5:'AUX_FB',6:'AUX_VCC',7:'AUX_BOOT',8:'AUX_SW',9:'PGND'},DDA,'LMR36520ADDAR',(21,53,180))
    add(s,'L','LAUX1','22uH / Isat >= 3.2 A',192,93,{1:'AUX_SW',2:'AUX5V5'},IND,'', (30,54,180))
    c(s,'CAUXIN1','10u/100V X7R',43,155,'VIN_PROTECTED','PGND',(16,50,90),C1206)
    c(s,'CAUXHF1','100n/100V',97,155,'VIN_PROTECTED','PGND',(17,54,90))
    c(s,'CAUXVCC1','1u/16V',141,155,'AUX_VCC','PGND',(20,58,180))
    c(s,'CAUXBOOT1','100n/16V',185,155,'AUX_BOOT','AUX_SW',(25,52,90))
    c(s,'CAUXOUT1','22u/16V',237,93,'AUX5V5','PGND',(35.5,50.7,90),C1206)
    c(s,'CAUXOUT2','22u/16V',280,93,'AUX5V5','PGND',(36,55.5,90),C1206)
    c(s,'CAUXBK1','100u/10V +1 PROV',330,93,'AUX5V5','PGND',fp='Review:CP_D10_P5_H21p5')
    r(s,'RAUXTOP1','45.0k 0.1%',233,133,'AUX5V5','AUX_FB',(26,59.8,180))
    r(s,'RAUXBOT1','10.0k 0.1%',299,133,'AUX_FB','PGND',(23,62.8,180))
    r(s,'RAUXPG1','10k',351,133,'LOGIC3V3','BIAS_OK',(18,59.3,180))
    add(s,'D','DAUXREV1','B3100-13-F',265,166,{2:'AUX5V5',1:'VIN_PROTECTED'},SMB,'B3100-13-F',(31.5,44.2,180),'Diodes Incorporated')
    r(s,'RAUXBLEED1','2.2k',342,166,'AUX5V5','PGND',(36,60,180))
    add(s,'TPS7A20','U21','TPS7A2033PDBVR',127,216,{1:'AUX5V5',3:'AUX5V5',2:'PGND',5:'LOGIC3V3'},
        'Package_TO_SOT_SMD:SOT-23-5','TPS7A2033PDBVR')
    c(s,'CLDOIN1','2.2u Ceff>=1u',45,233,'AUX5V5','PGND')
    c(s,'CLDOOUT1','2.2u Ceff>=1u',199,233,'LOGIC3V3','PGND')
    r(s,'RAG1','0R KELVIN STAR',51,270,'AGND','PGND')
    return s


def clock():
    s=k.Sheet('clock_reset')
    s.note('125 kHz CLOCK | HARDWARE VIN WINDOW, STARTUP AND LATCH INTERLOCK',15,17,2.55)
    s.note('POR clears the logic latch. Firmware requests RUN and clocks the second flip-flop to latch off.',15,28)
    add(s,'XO4','X1','4 MHz / 3.3 V',60,65,{4:'LOGIC3V3',1:'LOGIC3V3',2:'PGND',3:'XO4M'},
        'Oscillator:Oscillator_SMD_Abracon_ASV-4Pin_7.0x5.1mm','ASV-4.000MHZ-EJ-T',mf='Abracon')
    add(s,'HC393','U10','SN74HC393D /32',185,73,{1:'XO4M',2:'PGND',13:'CLK250K',12:'PGND',
        14:'LOGIC3V3',7:'PGND',6:'CLK250K',11:'CLK_MASTER'},k.LOGIC,'SN74HC393D')
    add(s,'LVC74','U11','SN74LVC74AD',319,76,{1:'POR_N',2:'LOGIC3V3',3:'CLK_MASTER',4:'LOGIC3V3',
        13:'POR_N',12:'LOGIC3V3',11:'CTRL_LATCH',10:'LOGIC3V3',14:'LOGIC3V3',7:'PGND',
        5:'CLOCK_STARTED',8:'LATCH_N'},k.LOGIC,'SN74LVC74AD')
    add(s,'TPS3808','U14','TPS3808G33DBVR',66,147,{6:'LOGIC3V3',5:'LOGIC3V3',3:'LOGIC3V3',
        2:'PGND',1:'POR_N',4:'POR_CT'},'Package_TO_SOT_SMD:SOT-23-6','TPS3808G33DBVR')
    add(s,'HC11','U16','SN74HC11D RUN PERMIT',188,158,{1:'CLOCK_STARTED',2:'CTRL_RUN',13:'RUN_PERMIT',
        3:'VIN_UV_OK',4:'VIN_OV_OK',5:'BIAS_OK',9:'INPUT_READY',10:'LATCH_N',11:'POR_N',14:'LOGIC3V3',7:'PGND',
        12:'ENABLE6',6:'INPUT_READY',8:'RUN_PERMIT'},k.LOGIC,'SN74HC11D')
    add(s,'HEADER10','JCTRL1','SWD / LOAD READY / STATUS',344,151,{1:'SWDIO',2:'SWCLK',3:'MCU_NRST',
        4:'LOAD_READY',5:'INPUT_READY',6:'LATCH_N',7:'PG5',8:'PG6',9:'LOGIC3V3',10:'PGND'},
        'Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical')
    r(s,'RPOR1','10k',54,188,'LOGIC3V3','POR_N')
    c(s,'CPOR1','10n',105,192,'POR_CT','PGND')
    r(s,'RENPD1','4.7k',170,217,'ENABLE6','PGND')
    r(s,'RRUNPD1','47k',55,216,'CTRL_RUN','PGND')
    r(s,'RFAULTPD1','47k',55,232,'CTRL_LATCH','PGND')
    for i,ref in enumerate(('X1','U10','U11','U14','U16')):
        c(s,f'CDEC{ref}','100n',45+55*i,261,'LOGIC3V3','PGND')
    return s


def window():
    s=k.Sheet('protection')
    s.note('INPUT WINDOW | OUTPUT UNDERVOLTAGE | 100 ms TRACK COMMAND',15,17,2.55)
    s.note('VIN nominal 22.5 V. UV falling 18.0 V, resume 19.125 V. OV rising 27.0 V, resume 25.875 V.',15,28)
    s.note('Output UV 4.375 V. Three retries after the initial attempt. Fault sequence and LOAD_READY require programmed firmware.',15,38)
    add(s,'TLV1702','U30','TLV1702AIDGKR',86,85,{1:'VIN_UV_OK',2:'REF1V25',3:'UV_SENSE',
        4:'AGND',5:'OV_REF',6:'OV_SENSE',7:'VIN_OV_OK',8:'AUX5V5'},'Package_SO:VSSOP-8_3x3mm_P0.65mm',
        'TLV1702AIDGKR',(27,87,180))
    add(s,'STM32G031K','U31','STM32G031K8T6',302,100,{4:'LOGIC3V3',5:'AGND',6:'MCU_NRST',
        7:'OUT_ADC',8:'REF2V5',9:'RUN_PERMIT',10:'LATCH_N',11:'CTRL_RUN',12:'CTRL_LATCH',13:'SS_PWM',
        14:'LOAD_READY',15:'POR_N',24:'SWDIO',25:'SWCLK'},'Package_QFP:LQFP-32_7x7mm_P0.8mm','STM32G031K8T6',(39.5,88,180),'STMicroelectronics')
    data = (
        ('RUVTOP1','100k 0.1%','VIN_PROTECTED','UV_SENSE',(20,83.7,180)),
        ('RUVBOT1','7.15k 0.1%','UV_SENSE','AGND',(20,86.4,180)),
        ('RUVH1','294k 0.1%','VIN_UV_OK','UV_SENSE',(20,89.1,180)),
        ('RUVPU1','4.7k','LOGIC3V3','VIN_UV_OK',(22,94,180)),
        ('ROVTOP1','100k 0.1%','VIN_PROTECTED','OV_SENSE',(25.5,81,180)),
        ('ROVBOT1','4.99k 0.1%','OV_SENSE','AGND',(30,81,180)),
        ('ROVREF1','10.0k 0.1%','REF1V25','OV_REF',(30,93,180)),
        ('ROVH1','604k 0.1%','VIN_OV_OK','OV_REF',(26.5,96.5,180)),
        ('ROVPU1','4.7k','LOGIC3V3','VIN_OV_OK',(31.5,97,180)),
        ('RADC1','39.0k 0.1%','VOUT_FB','OUT_ADC',(47.5,85.5,180)),
        ('RADC2','15.0k 0.1%','OUT_ADC','AGND',(47.5,88,180)),
        ('RNRST1','10k','LOGIC3V3','MCU_NRST',(34.5,80.2,180)),
        ('RREADY1','47k','LOAD_READY','AGND',(48,91.8,180)),
        ('RPWM1','10.0k','SS_PWM','SS_PWM_F1',(49.7,94.5,180)),
        ('RPWM2','3.32k','SS_PWM_F1','AGND',(45.7,96,180)),
        ('RPWM3','10.0k','SS_PWM_F1','SS_CMD',(45.7,98.6,180)),
        ('RPWMPD1','47k','SS_PWM','AGND',(40.9,96,180)),
    )
    for i,(ref,value,hi,lo,pos) in enumerate(data):
        r(s,ref,value,47+92*(i%4),147+17*(i//4),hi,lo,pos)
    for i,(ref,val,hi,lo,pos) in enumerate((
        ('CDEC30','100n','AUX5V5','AGND',(26,92,180)),
        ('CDEC31','100n','LOGIC3V3','AGND',(36,82.6,180)),
        ('CDECB31','4.7u','LOGIC3V3','AGND',(40,80.7,180)),
        ('CADC1','10n','OUT_ADC','AGND',(52,88,180)),
        ('CPWM1','33n','SS_PWM_F1','AGND',(49.8,97.5,180)),
        ('CPWM2','10n','SS_CMD','AGND',(50.1,100.1,180)),
    )):
        c(s,ref,val,33+47*i,268,hi,lo,pos)
    return s


def cc():
    s=k.Sheet('current_limit')
    s.note('AGGREGATE PHASE-SHUNT CURRENT REGULATOR AND SINK-ONLY TRACK CLAMP',15,17,2.45)
    s.note('Each gain-20 channel uses the existing 0.6 mΩ Kelvin pair. Equal-weight average = 0.5 V + 2 mV/A.',15,28)
    s.note('1.268 V command corresponds to 384 A nominal. The analog error amplifier pulls common ITH down.',15,38)
    sensor_origins=((21,71),(66,92),(82,56),(115,94),(136,55),(166,92))
    for n,(px,py) in enumerate(sensor_origins,1):
        x=59+126*((n-1)%3)
        y=66 if n<=3 else 123
        add(s,'INA240A1',f'U{40+n}','INA240A1PWR',x,y,{1:'AGND',2:f'CS{n}_KELVIN',3:f'VOUTSNS{n}',4:'AGND',
            5:'LOGIC3V3',6:'CS_REF',7:'CS_REF',8:f'IMON{n}'},TSSOP8,'INA240A1PWR',(px,py,180))
        r(s,f'RAVG{n}','10.0k 0.1%',x+53,y-6,f'IMON{n}','IAVG',(px+5.85,py+1,180))
        c(s,f'CDEC{40+n}','100n',x+54,y+12,'LOGIC3V3','AGND',(px-5.5,py-1,180))
    add(s,'TLV9064','U32','TLV9064IDR',141,187,{1:'CS_REF',2:'CS_REF',3:'REF0V5_RAW',4:'LOGIC3V3',
        5:'IAVG',6:'CC_ERR_N',7:'CC_AMP',8:'SS_AMP',9:'SS_ERR_N',10:'SS_SHARED',
        11:'AGND',12:'REF1V25_RAW',13:'REF1V25',14:'REF1V25'},k.LOGIC,'TLV9064IDR',(72,80,180))
    add(s,'LM4040A25','U33','LM4040A25IDBZR',54,174,{1:'REF2V5',2:'AGND'},SOT23,'LM4040A25IDBZR',(81.6,82.5,180))
    add(s,'NMOS_SOT23','Q20','2N7002 ITH sink',234,170,{1:'CC_GATE',2:'CC_ISRC',3:'COMP_SHARED'},
        SOT23,'2N7002',(68,77,180),'onsemi')
    add(s,'NMOS_SOT23','Q21','2N7002 TRACK sink',329,170,{1:'SS_GATE',2:'AGND',3:'SS_SHARED'},
        SOT23,'2N7002',(64,85,180),'onsemi')
    entries=(
        ('RREF1','680R','AUX5V5','REF2V5',(84.5,82.5,180)),
        ('RREFLOW1','40.0k 0.1%','REF2V5','REF0V5_RAW',(84,76,180)),
        ('RREFLOW2','10.0k 0.1%','REF0V5_RAW','AGND',(84,79,180)),
        ('RREFMID1','10.0k 0.1%','REF2V5','REF1V25_RAW',(79.3,72.8,180)),
        ('RREFMID2','10.0k 0.1%','REF1V25_RAW','AGND',(84,72.8,180)),
        ('RILTOP1','9.72k 0.1%','REF2V5','ISET',(83,86,180)),
        ('RILBOT1','10.0k 0.1%','ISET','AGND',(83,89,180)),
        ('RCCT1','10k','ISET','CC_ERR_N',(77.5,86,180)),
        ('RCCZ1','10k','CC_AMP','CC_Z',(75,89,180)),
        ('RCCL1','10M','CC_AMP','CC_ERR_N',(77,91.8,180)),
        ('RCCG1','100R','CC_AMP','CC_GATE',(65.7,75.2,180)),
        ('RCCSRC1','100R','CC_ISRC','AGND',(65.1,79,180)),
        ('RSSG1','1k','SS_AMP','SS_GATE',(62,81.9,180)),
        ('RSSE1','10k','SS_CMD','SS_ERR_N',(66.6,90,180)),
    )
    for i,(ref,value,hi,lo,pos) in enumerate(entries):
        r(s,ref,value,38+77*(i%5),214+16*(i//5),hi,lo,pos)
    c(s,'CAVG1','100n',52,271,'IAVG','AGND',pos=(80.2, 89, 180))
    c(s,'CCC1','22n',104,271,'CC_Z','CC_ERR_N',pos=(73.8, 86, 180))
    c(s,'CDEC32','100n',158,271,'LOGIC3V3','AGND',pos=(76.1, 81.2, 180))
    c(s,'CREF1','100n',213,271,'REF2V5','AGND',pos=(87.8, 83, 180))
    c(s,'CSSE1','1n',260,271,'SS_AMP','SS_ERR_N',pos=(69.5,90,180))
    return s


def bench_access():
    s = k.Sheet('bench_access')
    s.note('REAR-SIDE PROBE ACCESS', 15, 17, 2.6)
    s.note('Probe side B.Cu from the open rear. Keep the front heatsink and hardware clear of all probe approach volumes.', 15, 28)
    s.note('Use isolated differential probes on the shunt pairs and low-capacitance probes on ITH and TRACK.', 15, 38)
    for i, (ref, net, *_anchor) in enumerate(json.loads((HERE/'probe_points.json').read_text())):
        start = len(s.lines)
        s.add('PROBE_PAD', ref, 'PROBE_PAD', 48+61*(i%6), 58+21*(i//6), {1:net},
              'Review:ProbePad_D0p8' if ref=='TP131' else 'TestPoint:TestPoint_Pad_D1.0mm')
        s.lines[start] = s.lines[start].replace('(in_bom yes)','(in_bom no)')
    return s


def extract_old():
    for f in BASE.glob('*.kicad_sch'):
        for line in f.read_text().splitlines():
            if line.startswith('(symbol(lib_id'):
                ref=re.search(r'\(property "Reference" "([^"]+)"',line)[1]
                k.old_instances[ref]=re.search(r'\(uuid ([^)]+)\)',line)[1]


def controller_values(source):
    values = {'RCOMP1': ('15k', '7.50k'), 'CCOMP1': ('4.7n', '9.4n'), 'CHF1': ('100p', '200p')}
    updated = set()
    lines = []
    for line in source.splitlines(keepends=True):
        if line.startswith('(symbol(lib_id'):
            for ref, (old, new) in values.items():
                if f'(property "Reference" "{ref}"' in line:
                    assert f'(property "Value" "{old}"' in line, ref
                    line = line.replace(f'(property "Value" "{old}"', f'(property "Value" "{new}"', 1)
                    updated.add(ref)
                    break
        lines.append(line)
    assert updated == values.keys()
    return ''.join(lines).replace('"33n 5% PROV"', '"10n TRACK clamp"')


def main():
    extract_old()
    for name in ('fp-lib-table','sym-lib-table',f'{PROJECT}.kicad_dru',f'{PROJECT}.kicad_pro'):
        shutil.copyfile(BASE/name,HERE/name)
    for d in ('Review.pretty','Review.3dshapes'):
        shutil.copytree(BASE/d,HERE/d,dirs_exist_ok=True)
    original=(BASE/'Selected.kicad_sym').read_text()
    main_end=original.rfind(')')
    lib=original[original.index('(symbol "'):main_end].strip()
    lib=re.sub(r'\(symbol "([^"]+)"',lambda m:m[0] if re.search(r'_[01]_1$',m[1]) else f'(symbol "Selected:{m[1]}"',lib)
    added=''.join(new_symbols)
    (HERE/'Selected.kicad_sym').write_text(original[:main_end]+added.replace('Selected:','')+')\n')
    for s in (bias(),clock(),window(),cc(),bench_access()):
        s.write(lib+added)

    source=(BASE/f'{PROJECT}.kicad_sch').read_text()
    source=source.replace('(rev "LTC3890 REVIEW")','(rev "PROTECTION R1")')
    source=source.replace('Controllers, clock, bias and provisional bulk banks are on child sheets; input fault isolation remains unfinished.',
                          'Child sheets contain VIN-derived bias, protection, controller timing and bulk banks. External F1 (JJN-150) is in the positive input lead before JIN1. See input_harness/input_harness.kicad_sch.')
    for name in ('clock_reset','aux_bias'):
        old={'clock_reset':'125 kHz clock and fixture interlock','aux_bias':'Sequenced 5.5 V bias and logic supply'}[name]
        source=source.replace(q(old),q(titles[name]))
    sheets=[]
    for x,name in zip((199.39,379.73),('protection','current_limit')):
        y=371.5
        a=k.CHILDREN[name]
        sheets.append(f'(sheet(at {x} {y})(size 92 12)(uuid {a["sheet_uuid"]})'
                      f'(property "Sheetname" {q(titles[name])}(at {x} {y-2.54} 0)(effects(font(size 1.5 1.5))(justify left bottom)))'
                      f'(property "Sheetfile" "{name}.kicad_sch"(at {x} {y+16.51} 0)(effects(font(size 1.5 1.5))(justify left top)))'
                      f'(instances(project "{PROJECT}"(path "/{ROOT}"(page "{a["page"]}")))))')
    a=k.CHILDREN['bench_access']
    sheets.append(f'(sheet(at 379.73 354.0)(size 92 9)(uuid {a["sheet_uuid"]})'
                  f'(property "Sheetname" {q(titles["bench_access"])}(at 379.73 351.46 0)(effects(font(size 1.5 1.5))(justify left bottom)))'
                  '(property "Sheetfile" "bench_access.kicad_sch"(at 379.73 364.27 0)(effects(font(size 1.5 1.5))(justify left top)))'
                  f'(instances(project "{PROJECT}"(path "/{ROOT}"(page "{a["page"]}")))))')
    source=source.replace('\n(sheet_instances','\n'+'\n'.join(sheets)+'\n(sheet_instances')
    (HERE/f'{PROJECT}.kicad_sch').write_text(source)
    controllers=controller_values((BASE/'controllers.kicad_sch').read_text())
    (HERE/'controllers.kicad_sch').write_text(controllers)
    bulk=(BASE/'bulk_interfaces.kicad_sch').read_text().splitlines()
    buf=[];skip=0
    for line in bulk:
        if skip:
            assert line.startswith(('(wire','(global_label'))
            skip-=1
            continue
        if re.search(r'\(property "Reference" "JAUX[12]"',line):
            skip=2
            continue
        buf.append(line.replace('Fixture supplies protected input, sequenced 5.5 V bias and hardware fault isolation.',
                                'JIN supplies all converter bias. External F1 (JJN-150) feeds JIN1. JIN2 returns directly to the source.'))
    (HERE/'bulk_interfaces.kicad_sch').write_text('\n'.join(buf)+'\n')
    (HERE/'placement.json').write_text(json.dumps(placement,indent=2)+'\n')


if __name__=='__main__':
    main()
