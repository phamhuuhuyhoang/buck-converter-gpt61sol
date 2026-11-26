"""Build the LTC3890 schematic revision from the routed-review power stage."""
from pathlib import Path
import json
import re
import shutil
import uuid

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'layout_review'
PROJECT = 'buck_integrated'
ROOT = json.loads((BASE / 'design_map.json').read_text())['root_uuid']
CHILDREN = {sheet['file']: sheet for sheet in json.loads((BASE / 'design_map.json').read_text())['children']}
QFN = 'Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm'
RES = 'Resistor_SMD:R_0603_1608Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C1206 = 'Capacitor_SMD:C_1206_3216Metric'
DIODE = 'Diode_SMD:Nexperia_CFP3_SOD-123W'
LOGIC = 'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm'
TITLES = {
    'controllers': 'LTC3890 six-phase control',
    'clock_reset': '125 kHz clock and fixture interlock',
    'aux_bias': 'Sequenced 5.5 V bias and logic supply',
}
PIN_NAMES = (
    'SENSE1-', 'FREQ', 'PHASMD', 'CLKOUT', 'PLLIN/MODE', 'SGND', 'RUN1', 'RUN2',
    'SENSE2-', 'SENSE2+', 'VFB2', 'ITH2', 'TRACK/SS2', 'PGOOD2', 'TG2', 'SW2',
    'BOOST2', 'BG2', 'INTVCC', 'EXTVCC', 'PGND', 'VIN', 'BG1', 'BOOST1', 'SW1',
    'TG1', 'PGOOD1', 'ILIM', 'TRACK/SS1', 'ITH1', 'VFB1', 'SENSE1+', 'EP/SGND',
)
PIN_TYPES = {**dict.fromkeys((1, 2, 3, 5, 7, 8, 9, 10, 11, 28, 31, 32), 'input'),
             **dict.fromkeys((6, 20, 21, 22), 'power_in'),
             **dict.fromkeys((4, 15, 18, 23, 26), 'output'),
             **dict.fromkeys((14, 27), 'open_collector'), 19: 'power_out'}
CONTROLLER_LEFT = (22, 20, 19, 21, 6, 33, 7, 8, 2, 3, 5, 4, 28, 31, 11, 30, 12, 29, 13)
CONTROLLER_RIGHT = (32, 1, 26, 25, 24, 23, 27, 10, 9, 15, 16, 17, 18, 14)

old_instances = {}
for file in BASE.glob('*.kicad_sch'):
    for line in file.read_text().splitlines():
        if line.startswith('(symbol(lib_id'):
            ref = re.search(r'\(property "Reference" "([^"]+)"', line)[1]
            old_instances[ref] = re.search(r'\(uuid ([^)]+)\)', line)[1]


def q(value):
    return json.dumps(str(value))


def snap(value):
    return round(round(value / 1.27) * 1.27, 4)


def pin_rows(left, right):
    return {n: (side * 20.32, (j - (len(numbers) - 1) / 2) * 2.54)
            for side, numbers in ((-1, left), (1, right))
            for j, n in enumerate(numbers)}


PINS = {
    'LTC3890': pin_rows(CONTROLLER_LEFT, CONTROLLER_RIGHT),
    'XO4': pin_rows((4, 1, 2), (3,)),
    'HC393': pin_rows((1, 2, 13, 12, 14, 7), (3, 4, 5, 6, 11, 10, 9, 8)),
    'LVC74': pin_rows((1, 2, 3, 4, 13, 12, 11, 10, 14, 7), (5, 6, 9, 8)),
    'TPS3808': pin_rows((6, 5, 3, 2), (1, 4)),
    'HC11': pin_rows((1, 2, 13, 3, 4, 5, 9, 10, 11, 14, 7), (12, 6, 8)),
    'HEADER10': pin_rows((1, 2, 3, 4, 5), (6, 7, 8, 9, 10)),
    'TPS7A20': pin_rows((1, 3, 2), (5, 4)),
    'R': {1: (-5.08, 0), 2: (5.08, 0)},
    'C': {1: (0, -5.08), 2: (0, 5.08)},
    'D': {2: (-5.08, 0), 1: (5.08, 0)},
    'PWR_FLAG': {1: (0, 0)},
}


def ltc_symbol():
    lines = []
    for n, (x, y) in PINS['LTC3890'].items():
        lines.append(f'(pin {PIN_TYPES.get(n, "passive")} line (at {x} {-y:.4f} {0 if x<0 else 180})'
                     f'(length 2.54)(name "{PIN_NAMES[n-1]}"(effects(font(size 1 1))))'
                     f'(number "{n}"(effects(font(size 1 1)))))')
    return ('(symbol "Selected:LTC3890"(pin_names(offset .508))(in_bom yes)(on_board yes)'
            '(property "Reference" "U"(at 0 28 0)(effects(font(size 1.27 1.27))))'
            '(property "Value" "LTC3890"(at 0 -28 0)(effects(font(size 1.27 1.27))))'
            '(symbol "LTC3890_0_1"(rectangle(start -17.78 25.4)(end 17.78 -25.4)'
            '(stroke(width .254)(type default))(fill(type background))))'
            '(symbol "LTC3890_1_1"' + ''.join(lines) + '))')


class Sheet:
    def __init__(self, name):
        self.name = name
        self.meta = CHILDREN[name]
        self.lines = []
        self.serial = 0

    def uid(self, ref=None):
        if ref and ref in old_instances:
            return old_instances[ref]
        self.serial += 1
        return str(uuid.uuid5(uuid.UUID(self.meta['uuid']), ref or str(self.serial)))

    def note(self, value, x, y, size=1.35):
        self.lines.append(f'(text {q(value)}(at {snap(x)} {snap(y)} 0)'
                          f'(effects(font(size {size} {size}))(justify left top))(uuid {self.uid()}))')

    def wire(self, net, x, y, left):
        x, y = snap(x), snap(y)
        end = snap(x + (-5.08 if left else 5.08))
        self.lines.append(f'(wire(pts(xy {x} {y})(xy {end} {y}))(stroke(width 0)(type default))(uuid {self.uid()}))')
        angle = 0
        justify = 'right' if left else 'left'
        self.lines.append(f'(global_label {q(net)}(shape bidirectional)(at {end} {y} {angle})'
                          f'(effects(font(size 1 1))(justify {justify}))(uuid {self.uid()})'
                          f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}"(at {end} {y} 0)'
                          '(effects(font(size 1 1))(hide yes))))')

    def add(self, kind, ref, value, x, y, nets, fp, mpn='', mf=''):
        x, y = snap(x), snap(y)
        offset = 29.21 if kind == 'LTC3890' else 3.81 if kind in ('R', 'D') else 7.62 if kind == 'C' else max(abs(dy) for _, dy in PINS[kind].values()) + 7.62
        inventory = 'no' if kind == 'PWR_FLAG' else 'yes'
        fields = [('Reference', ref, y-offset, kind == 'PWR_FLAG'),
                  ('Value', value, y+offset, kind == 'PWR_FLAG'),
                  ('Footprint', fp, y, True), ('MPN', mpn, y, True),
                  ('Manufacturer', mf, y, True)]
        properties = ''.join(
            f'(property {q(key)} {q(val)}(at {x} {snap(py)} 0)(effects(font(size 1.1 1.1))'
            f'{"(hide yes)" if hide else ""}))' for key, val, py, hide in fields)
        self.lines.append(f'(symbol(lib_id "Selected:{kind}")(at {x} {y} 0)(unit 1)'
                          f'(in_bom {inventory})(on_board {inventory})(dnp no)(uuid {self.uid(ref)})'
                          f'{properties}(instances(project "{PROJECT}"(path "/{ROOT}/{self.meta["sheet_uuid"]}"'
                          f'(reference "{ref}")(unit 1)))))')
        assert set(nets) <= set(PINS[kind])
        for n, (dx, dy) in PINS[kind].items():
            if nets.get(n):
                self.wire(nets[n], x+dx, y+dy, dx < 0 or (kind == 'C' and n == 2))
            else:
                self.lines.append(f'(no_connect(at {snap(x+dx)} {snap(y+dy)})(uuid {self.uid()}))')

    def r(self, ref, value, x, y, left, right):
        self.add('R', ref, value, x, y, {1: left, 2: right}, RES)

    def c(self, ref, value, x, y, upper, lower, fp=C0603):
        self.add('C', ref, value, x, y, {1: upper, 2: lower}, fp)

    def write(self, library):
        header = (f'(kicad_sch(version 20250114)(generator "eeschema")(uuid {self.meta["uuid"]})'
                  f'(paper "A3")(title_block(title {q(TITLES[self.name])})(rev "LTC3890 REVIEW"))'
                  f'(lib_symbols {library})')
        (HERE / f'{self.name}.kicad_sch').write_text(header + '\n' + '\n'.join(self.lines) + '\n)\n')


def controller_sheet():
    sh = Sheet('controllers')
    sh.note('LTC3890 | THREE DUAL CONTROLLERS, ONE 125 kHz MASTER', 15, 17, 2.65)
    sh.note('Ground PHASMD on each IC. Phase order by channel: 0 / 180 / 60 / 240 / 120 / 300 degrees.', 15, 24)
    sh.note('ILIM intentionally floats. Provisional phase matching targets: L within 3% and total shunt R within 0.75% of the set means.', 15, 32)
    for ic in range(1, 4):
        a, b = 2*ic-1, 2*ic
        x = 72+132*(ic-1)
        nets = {1:f'VOUTSNS{a}', 2:f'RT{ic}', 3:'AGND', 4:f'CLK_LINK{ic}' if ic<3 else None,
                5:'CLK_MASTER' if ic==1 else f'CLK_LINK{ic-1}', 6:'AGND', 7:'ENABLE6', 8:'ENABLE6',
                9:f'VOUTSNS{b}', 10:f'CSF{b}', 11:'FB6', 12:'COMP_SHARED', 13:'SS_SHARED',
                14:f'PG{b}', 15:f'TG{b}', 16:f'SW{b}', 17:f'BOOST{b}', 18:f'BG{b}',
                19:f'VCC{ic}', 20:'AUX5V5', 21:'PGND', 22:'VIN_PROTECTED', 23:f'BG{a}',
                24:f'BOOST{a}', 25:f'SW{a}', 26:f'TG{a}', 27:f'PG{a}', 29:'SS_SHARED',
                30:'COMP_SHARED', 31:'FB6', 32:f'CSF{a}', 33:'AGND'}
        sh.add('LTC3890', f'U{ic}', 'LTC3890IUH#PBF', x, 83, nets, QFN, 'LTC3890IUH#PBF', 'Analog Devices')
        sh.r(f'RRT{ic}', '27.4k 1%', x-28, 131, f'RT{ic}', 'AGND')
        sh.r(f'RVCB{ic}', '4.7k PROV', x+33, 131, f'VCC{ic}', 'PGND')
        sh.add('D', f'DVCC{ic}', 'PMEG2010ER', x-26, 149, {2:'AUX5V5', 1:f'VCC{ic}'},
               DIODE, 'PMEG2010ER', 'Nexperia')
        sh.c(f'CVCCA{ic}', '10u Ceff>=4.7u', x+11, 153, f'VCC{ic}', 'PGND', C1206)
        sh.c(f'CVCCB{ic}', '1u', x+38, 153, f'VCC{ic}', 'PGND')
        sh.c(f'CVCCX{ic}', '10u', x+10, 183, 'AUX5V5', 'PGND', C1206)
        sh.c(f'CVIN{ic}', '100n/50V', x+38, 183, 'VIN_PROTECTED', 'AGND')
        for j,n in enumerate((a,b)):
            sh.r(f'RCS{n}', '10R', x-25, 207+18*j, f'CS{n}_KELVIN',f'CSF{n}')
            sh.c(f'CCS{n}', '1n C0G', x+27, 210+25*j, f'CSF{n}',f'VOUTSNS{n}')
            sh.r(f'RPG{n}', '10k', x-25, 236+10*j, 'LOGIC3V3', f'PG{n}')
    sh.r('RFBT1','6.81k 0.05%',38,269,'VOUT_FB','FB6')
    sh.r('RFBB1','1.00k 0.05%',85,269,'FB6','AGND')
    sh.r('RCOMP1','15k',134,269,'COMP_SHARED','COMP_Z')
    sh.c('CCOMP1','4.7n',177,270,'COMP_Z','AGND')
    sh.c('CHF1','100p',224,270,'COMP_SHARED','AGND')
    sh.c('CSS1','33n 5% PROV',261,270,'SS_SHARED','AGND',C1206)
    return sh


def clock_sheet():
    sh = Sheet('clock_reset')
    sh.note('125 kHz MASTER / LOGIC POWER-ON RESET / FIXTURE RUN PERMIT', 15, 17, 2.5)
    sh.note('Fixture asserts RUN_CMD only after input precharge and sequenced bias. FAULT_CMD high indicates healthy.',15,24)
    sh.note('PG1-PG6 are monitors. Independently verify output voltage at the output terminals before applying CPL.',15,32)
    sh.add('XO4','X1','4 MHz / 3.3 V',60,67,{4:'LOGIC3V3',1:'LOGIC3V3',2:'PGND',3:'XO4M'},
           'Oscillator:Oscillator_SMD_Abracon_ASV-4Pin_7.0x5.1mm','ASV-4.000MHZ-EJ-T','Abracon')
    sh.add('HC393','U10','SN74HC393D /32',184,73,{1:'XO4M',2:'PGND',13:'CLK250K',12:'PGND',
           14:'LOGIC3V3',7:'PGND',6:'CLK250K',11:'CLK_MASTER'}, LOGIC,'SN74HC393D','Texas Instruments')
    sh.add('LVC74','U11','SN74LVC74AD',319,76,{1:'POR_N',2:'LOGIC3V3',3:'CLK_MASTER',4:'LOGIC3V3',
           13:'POR_N',12:'POR_SYNC1',11:'CLK_MASTER',10:'LOGIC3V3',14:'LOGIC3V3',7:'PGND',
           5:'POR_SYNC1',9:'CLOCK_STARTED'}, LOGIC,'SN74LVC74AD','Texas Instruments')
    sh.add('TPS3808','U14','TPS3808G33DBVR',66,147,{6:'LOGIC3V3',5:'LOGIC3V3',3:'LOGIC3V3',
           2:'PGND',1:'POR_N',4:'POR_CT'},'Package_TO_SOT_SMD:SOT-23-6','TPS3808G33DBVR','Texas Instruments')
    sh.r('RPOR1','10k',54,188,'LOGIC3V3','POR_N')
    sh.c('CPOR1','10n',105,192,'POR_CT','PGND')
    sh.add('HC11','U16','SN74HC11D RUN AND',188,160,{1:'CLOCK_STARTED',2:'RUN_ENABLE',13:'FAULT_OK',
           3:'PGND',4:'PGND',5:'PGND',9:'PGND',10:'PGND',11:'PGND',14:'LOGIC3V3',7:'PGND',12:'ENABLE6'},
           LOGIC,'SN74HC11D','Texas Instruments')
    sh.add('HEADER10','JCTRL1','FIXTURE CONTROL / MONITORS',345,151,{1:'RUN_CMD',2:'FAULT_CMD',
           3:'PG1',4:'PG2',5:'PG3',6:'PG4',7:'PG5',8:'PG6',9:'LOGIC3V3',10:'PGND'},
           'Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical')
    sh.r('RRUN1','1k',63,218,'RUN_CMD','RUN_ENABLE')
    sh.r('RRUNPD1','47k',183,218,'RUN_ENABLE','PGND')
    sh.r('RFAULT1','1k',63,231,'FAULT_CMD','FAULT_OK')
    sh.r('RFAULTPD1','47k',183,231,'FAULT_OK','PGND')
    sh.r('RENPD1','4.7k',304,231,'ENABLE6','PGND')
    for i,ref in enumerate(('X1','U10','U11','U14','U16')):
        sh.c(f'CDEC{ref}','100n',45+55*i,261,'LOGIC3V3','PGND')
    sh.note('Clock edge qualification is startup-only. The fixture owns ongoing fault detection and shutdown.',15,277)
    return sh


def bias_sheet():
    sh = Sheet('aux_bias')
    sh.note('EXTERNAL SEQUENCED 5.5 V GATE BIAS AND LOCAL 3.3 V LOGIC',15,17,2.6)
    sh.note('JAUX1/2 require a controlled-rise fixture supply. Keep EXTVCC <= VIN during power-down and faults.',15,24)
    sh.note('Start with RUN and FAULT permits low. Precharge JIN1 before AUX, and release RUN only after bias is stable.',15,34)
    sh.note('Design target: at least 0.6 A available after controlled rise. Limit bias including excursions to 6 V.',15,44)
    for i, net in enumerate(('VIN_PROTECTED','PGND','AUX5V5','AGND'),1):
        sh.add('PWR_FLAG',f'#FLG{i}','PWR_FLAG',45+88*(i-1),71,{1:net},'')
    sh.add('TPS7A20','U21','TPS7A2033PDBVR',189,120,{1:'AUX5V5',3:'AUX5V5',2:'PGND',5:'LOGIC3V3'},
           'Package_TO_SOT_SMD:SOT-23-5','TPS7A2033PDBVR','Texas Instruments')
    sh.c('CAUXBK1','100u/10V +1 PROV',48,126,'AUX5V5','PGND','Review:CP_D10_P5_H21p5')
    sh.c('CLDOIN1','2.2u Ceff>=1u',111,155,'AUX5V5','PGND')
    sh.c('CLDOOUT1','2.2u Ceff>=1u',270,155,'LOGIC3V3','PGND')
    sh.r('RAG1','0R KELVIN STAR',190,190,'AGND','PGND')
    return sh


def build():
    for name in ('fp-lib-table','sym-lib-table',f'{PROJECT}.kicad_dru'):
        shutil.copy2(BASE / name, HERE / name)
    for name in ('Review.pretty','Review.3dshapes'):
        shutil.copytree(BASE / name, HERE / name, dirs_exist_ok=True)
    project = json.loads((BASE / f'{PROJECT}.kicad_pro').read_text())
    project['board']['design_settings']['drc_exclusions'] = []
    (HERE / f'{PROJECT}.kicad_pro').write_text(json.dumps(project, indent=2)+'\n')

    root_file = f'{PROJECT}.kicad_sch'
    source = (BASE / root_file).read_text()
    output = []
    skip = 0
    for line in source.splitlines():
        if skip:
            assert line.startswith(('(wire','(global_label'))
            skip -= 1
            continue
        if line.startswith('(symbol(lib_id') and re.search(r'\(property "Reference" "RGOFF(?:H|LA|LB)[1-6]"',line):
            skip = 4
            continue
        if line.startswith('(symbol(lib_id') and re.search(r'\(property "Reference" "RGH[26]"',line):
            line = line.replace(RES, 'Resistor_SMD:R_0402_1005Metric')
        if line.startswith('(text "HO/HOL'):
            line = line.replace('HO/HOL and LO/LOL use independent pull-up / pull-down resistors.',
                                'TG uses 1 ohm. Each low-side gate uses its own 1 ohm resistor from the common BG output.')
        for key, title in TITLES.items():
            old = CHILDREN[key]['title']
            line = line.replace(q(old),q(title))
        output.append(line.replace('0.6 LAYOUT REVIEW','LTC3890 REVIEW'))
    (HERE / root_file).write_text('\n'.join(output)+'\n')

    bulk = (BASE / 'bulk_interfaces.kicad_sch').read_text()
    bulk = bulk.replace('"VIN_RAW"','"AUX5V5"').replace('"AUX ONLY"','"SEQ AUX / RETURN"')
    bulk = bulk.replace('Main input fault isolation/clamping is external and not implemented here.',
                        'Fixture supplies protected input, sequenced 5.5 V bias and hardware fault isolation.')
    (HERE / 'bulk_interfaces.kicad_sch').write_text(bulk)
    local = (BASE / 'Selected.kicad_sym').read_text()
    lib_start = local.index('(symbol "')
    lib = local[lib_start:local.rfind(')')].strip()
    lib = re.sub(r'\(symbol "([^"]+)"',lambda m: m[0] if re.search(r'_[01]_1$',m[1]) else f'(symbol "Selected:{m[1]}"',lib)
    new_symbol = ltc_symbol()
    (HERE / 'Selected.kicad_sym').write_text(local[:local.rfind(')')]+new_symbol.replace('Selected:','')+')\n')
    for sh in (controller_sheet(),clock_sheet(),bias_sheet()):
        sh.write(lib + new_symbol)


if __name__ == '__main__':
    build()
