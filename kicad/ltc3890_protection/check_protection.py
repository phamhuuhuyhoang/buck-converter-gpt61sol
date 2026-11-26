"""Audit protection topology, board pad parity, and the inherited power artwork."""
from collections import Counter
from pathlib import Path
import argparse
import csv
import math
import hashlib
import json
import xml.etree.ElementTree as ET

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / 'design-history/kicad/ltc3890_review'
NAME = 'buck_integrated'
QFN = 'Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm'
def root_uuid():
    import re
    return re.search(r'\(uuid\s+([0-9a-f-]+)\)', (HERE/f'{NAME}.kicad_sch').read_text())[1]


def read(path):
    return json.loads(path.read_text())


def report_checks():
    root = root_uuid()
    design = ET.parse(HERE/f'{NAME}.net')
    components = {c.attrib['ref']:c for c in design.findall('./components/comp')}
    pins = {(n.attrib['ref'],n.attrib['pin']):net.attrib['name']
            for net in design.findall('./nets/net') for n in net.findall('node')}
    board = pcb.LoadBoard(str(HERE/f'{NAME}.kicad_pcb'))
    footprints = {f.GetReference():f for f in board.GetFootprints()}
    mechanical_refs = {f'MECH{index}' for index in range(1, 7)}
    assert set(footprints) == set(components) | {'MH1','MH2','MH3','MH4'} | mechanical_refs
    mechanical_flags = pcb.FP_BOARD_ONLY | pcb.FP_EXCLUDE_FROM_POS_FILES | pcb.FP_EXCLUDE_FROM_BOM
    mechanical_models = []
    for ref in sorted(mechanical_refs):
        fp = footprints[ref]
        assert fp.GetAttributes() == mechanical_flags and fp.IsLocked() and not list(fp.Pads()), ref
        models = list(fp.Models())
        assert models, ref
        for model in models:
            prefix = '${KIPRJMOD}/Review.3dshapes/'
            assert model.m_Filename.startswith(prefix), (ref, model.m_Filename)
            assert (HERE/'Review.3dshapes'/Path(model.m_Filename).name).is_file(), ref
            mechanical_models.append(model.m_Filename)
    assert len(mechanical_models) == len(set(mechanical_models)) == 8
    assert board.GetCopperLayerCount() == 8
    assert not any(ref.startswith('RGOFF') for ref in components)
    pad_count = 0

    def expect(ref, expected):
        for number, net in expected.items():
            assert pins[ref,str(number)] == net, (ref,number,pins[ref,str(number)],net)

    for ref, part in components.items():
        fp = footprints[ref]
        assert fp.GetFPIDAsString() == part.findtext('footprint'), ref
        assert fp.GetValue() == part.findtext('value'), ref
        assert fp.GetPath().AsString() == '/' + root + part.find('sheetpath').attrib['tstamps'] + part.findtext('tstamps'), ref
        pads = [pad for pad in fp.Pads() if pad.GetNumber()]
        assert {p.GetNumber() for p in pads} == {n.attrib['num'] for n in part.findall('./units/unit/pins/pin')}, ref
        for pad in pads:
            assert pad.GetNetname() == pins[ref,pad.GetNumber()], (ref,pad.GetNumber())
        pad_count += len(pads)

    for i in (1,2,3):
        ref = f'U{i}'
        assert components[ref].findtext('footprint') == QFN
        assert components[ref].findtext('value') == 'LTC3890IUH#PBF'
        a, b = 2*i-1, 2*i
        expect(ref, {1:f'VOUTSNS{a}',2:f'RT{i}',3:'AGND',
                     5:('CLK_MASTER','CLK_LINK1','CLK_LINK2')[i-1],
                     6:'AGND',7:'ENABLE6',8:'ENABLE6',9:f'VOUTSNS{b}',10:f'CSF{b}',
                     11:'FB6',12:'COMP_SHARED',13:'SS_SHARED',14:f'PG{b}',15:f'TG{b}',
                     16:f'SW{b}',17:f'BOOST{b}',18:f'BG{b}',19:f'VCC{i}',20:'AUX5V5',
                     21:'PGND',22:'VIN_PROTECTED',23:f'BG{a}',24:f'BOOST{a}',25:f'SW{a}',
                     26:f'TG{a}',27:f'PG{a}',29:'SS_SHARED',30:'COMP_SHARED',31:'FB6',
                     32:f'CSF{a}',33:'AGND'})
        assert pins[ref,'28'].startswith('unconnected-')
        if i < 3:
            expect(ref,{4:f'CLK_LINK{i}'})
        else:
            assert pins[ref,'4'].startswith('unconnected-')
        expect(f'DVCC{i}',{1:f'VCC{i}',2:'AUX5V5'})

    for n in range(1,7):
        expect(f'CBOOT{n}',{1:f'BOOST{n}',2:f'SW{n}'})
        expect(f'DBOOT{n}',{1:f'BOOST{n}',2:f'VCC{(n+1)//2}'})
        expect(f'CCS{n}',{1:f'CSF{n}',2:f'VOUTSNS{n}'})
        expect(f'RCS{n}',{1:f'CS{n}_KELVIN',2:f'CSF{n}'})
        expect(f'RVS{n}',{1:'VOUT',2:f'VOUTSNS{n}'})
        expect(f'RGH{n}',{1:f'TG{n}',2:f'GH{n}'})
        for suffix in ('A','B'):
            expect(f'RGL{suffix}{n}',{1:f'BG{n}',2:f'GL{n}{suffix}'})
    expect('U10',{1:'XO4M',6:'CLK250K',13:'CLK250K',11:'CLK_MASTER'})
    expect('U11',{1:'POR_N',3:'CLK_MASTER',5:'CLOCK_STARTED',
                  8:'LATCH_N',11:'CTRL_LATCH',13:'POR_N'})
    expect('U16',{1:'CLOCK_STARTED',2:'CTRL_RUN',3:'VIN_UV_OK',4:'VIN_OV_OK',
                  5:'BIAS_OK',6:'INPUT_READY',8:'RUN_PERMIT',9:'INPUT_READY',
                  10:'LATCH_N',11:'POR_N',12:'ENABLE6',13:'RUN_PERMIT'})
    expect('JIN1',{1:'VIN_PROTECTED'})
    expect('U20',{1:'PGND',2:'VIN_PROTECTED',3:'VIN_PROTECTED',4:'BIAS_OK',
                  5:'AUX_FB',6:'AUX_VCC',7:'AUX_BOOT',8:'AUX_SW',9:'PGND'})
    expect('LAUX1',{1:'AUX_SW',2:'AUX5V5'})
    expect('U21',{1:'AUX5V5',3:'AUX5V5',5:'LOGIC3V3'})
    expect('U30',{1:'VIN_UV_OK',2:'REF1V25',3:'UV_SENSE',5:'OV_REF',
                  6:'OV_SENSE',7:'VIN_OV_OK',8:'AUX5V5'})
    expect('U31',{7:'OUT_ADC',8:'REF2V5',9:'RUN_PERMIT',10:'LATCH_N',11:'CTRL_RUN',
                  12:'CTRL_LATCH',13:'SS_PWM',14:'LOAD_READY',15:'POR_N'})
    expect('Q20',{1:'CC_GATE',2:'CC_ISRC',3:'COMP_SHARED'})
    expect('Q21',{1:'SS_GATE',2:'AGND',3:'SS_SHARED'})
    expect('RAG1',{1:'AGND',2:'PGND'})
    assert not any(ref.startswith('JAUX') for ref in components)
    for phase in range(1,7):
        expect(f'U{40+phase}',{2:f'CS{phase}_KELVIN',3:f'VOUTSNS{phase}',
                               5:'LOGIC3V3',6:'CS_REF',7:'CS_REF',8:f'IMON{phase}'})
        expect(f'RAVG{phase}',{1:f'IMON{phase}',2:'IAVG'})
    for ref,value in {'RILTOP1':'9.72k 0.1%','RILBOT1':'10.0k 0.1%',
                      'CSS1':'10n TRACK clamp','RUVH1':'294k 0.1%',
                      'ROVH1':'604k 0.1%'}.items():
        assert components[ref].findtext('value') == value, ref

    ith_values = {'RCOMP1': '7.50k', 'CCOMP1': '9.4n', 'CHF1': '200p'}
    for ref, value in ith_values.items():
        assert components[ref].findtext('value') == value, ref

    with (HERE/'probe_access.csv').open() as f:
        access = {r['reference']:r for r in csv.DictReader(f)}
    probes = read(HERE/'probe_points.json')
    assert set(access)=={p[0] for p in probes}
    board.BuildConnectivity()
    connectivity = board.GetConnectivity()
    positions = {}
    for ref, net, anchor, pin, _ in probes:
        expect(ref,{1:net})
        expect(anchor,{pin:net})
        fp = footprints[ref]
        assert fp.IsFlipped()
        pad = next(p for p in fp.Pads() if p.GetNumber()=='1')
        assert pad.GetAttribute()==pcb.PAD_ATTRIB_SMD
        layer = pad.GetLayerSet()
        assert layer.Contains(pcb.B_Cu) and layer.Contains(pcb.B_Mask)
        assert not layer.Contains(pcb.F_Cu) and not layer.Contains(pcb.B_Paste)
        assert any(x.GetNetCode()==pad.GetNetCode() for x in connectivity.GetConnectedTracks(pad))
        assert pad.GetSize().x==pad.GetSize().y==round(float(access[ref]['probe_diameter_mm'])*1e6)
        xy = tuple(pcb.ToMM(i) for i in tuple(pad.GetPosition()))
        assert math.dist(xy,(float(access[ref]['x_mm']),float(access[ref]['y_mm'])))<=0.0001
        positions[ref]=xy
    nearest = math.inf
    for ref, fp in footprints.items():
        if ref in positions or not fp.IsFlipped():
            continue
        fp.BuildCourtyardCaches()
        c=fp.GetCourtyard(pcb.B_CrtYd)
        box=c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False,False)
        x0,y0=map(pcb.ToMM,tuple(box.GetOrigin()))
        x1,y1=map(pcb.ToMM,tuple(box.GetEnd()))
        nearest=min(nearest,*(math.hypot(max(x0-x,0,x-x1),max(y0-y,0,y-y1))
                              for x,y in positions.values()))
    minimum_pitch=min(math.dist(a,b) for r,a in positions.items() for t,b in positions.items() if r<t)
    assert nearest>=1.0 and minimum_pitch>=2.0
    approach={'rear_probe_pads':len(probes),'minimum_center_pitch_mm':round(minimum_pitch,3),
              'minimum_rear_courtyard_distance_mm':round(nearest,3),
              'specified_probe_approach_diameter_mm':2.0,'specified_rear_clear_height_mm':25,
              'fitted_heatsink_interference_check':'PENDING_ASSEMBLY_GEOMETRY'}

    def zone_outlines(b):
        outlines = {}
        for zone in b.Zones():
            poly = zone.Outline()
            contours = []
            for i in range(poly.OutlineCount()):
                paths = [poly.COutline(i)] + [poly.CHole(i,j) for j in range(poly.HoleCount(i))]
                contours.append(tuple(tuple(tuple(path.CPoint(k)) for k in range(path.PointCount())) for path in paths))
            outlines[zone.m_Uuid.AsString()] = (zone.GetNetname(),int(zone.GetLayer()),tuple(contours))
        return outlines

    old = pcb.LoadBoard(str(BASE/f'{NAME}.kicad_pcb'))
    before, after = zone_outlines(old), zone_outlines(board)
    changed_power = [{'uuid':u,'net':x[0]} for u,x in before.items() if after.get(u)!=x]
    assert not changed_power, changed_power
    vias = [t for t in board.GetTracks() if isinstance(t,pcb.PCB_VIA)]
    assert all(v.GetViaType()==pcb.VIATYPE_THROUGH and v.GetDrill()>=pcb.FromMM(.25) for v in vias)
    untented_vias = sum(v.GetFrontTentingMode()!=pcb.TENTING_MODE_TENTED or
                       v.GetBackTentingMode()!=pcb.TENTING_MODE_TENTED for v in vias)
    assert not read(HERE/f'{NAME}.kicad_pro')['board']['design_settings'].get('drc_exclusions',[])
    erc = read(HERE/'erc.json')
    drc = read(HERE/'drc.json')
    geometry = read(HERE/'geometry_drc.json')
    digest = hashlib.sha256((HERE/f'{NAME}.kicad_pcb').read_bytes()).hexdigest()
    assert geometry['board_sha256'] == digest
    return {'schematic_components':len(components),'schematic_sheets':len(erc['sheets']),
            'mechanical_3d_footprints':len(mechanical_refs),'mechanical_step_models':len(mechanical_models),
            'board_sha256':digest,
            'electrical_pad_net_checks':pad_count,'copper_layers':board.GetCopperLayerCount(),
            'conventional_through_vias':len(vias),'controller_pinout_ok':True,'protection_topology_ok':True,
            'ith_compensation':ith_values,
            'erc_findings':sum(len(s['violations']) for s in erc['sheets']),
            'drc_findings':dict(Counter(x['type'] for x in drc['violations'])),
            'unconnected_items':len(drc['unconnected_items']),
            'schematic_pcb_parity_findings':len(drc['schematic_parity']),
            'extended_geometry_pass':geometry['pass'],
            'inherited_zone_outlines_checked':len(before),'changed_inherited_zone_outlines':changed_power,
            'vias_without_explicit_double_tenting':untented_vias,
            'prototype_probe_access':approach,'fabrication_release':'HOLD'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--require-clean',action='store_true')
    args = parser.parse_args()
    result = report_checks()
    (HERE/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    if args.require_clean and (not result['extended_geometry_pass'] or any(result[k] for k in
            ('erc_findings','drc_findings','unconnected_items','schematic_pcb_parity_findings'))):
        raise SystemExit(1)
