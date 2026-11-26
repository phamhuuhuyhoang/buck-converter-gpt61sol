"""Audit the exported schematic, placed pads, phase pinout and inherited power artwork."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import xml.etree.ElementTree as ET

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'layout_review'
NAME = 'buck_integrated'
QFN = 'Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm'
ROOT = json.loads((BASE/'design_map.json').read_text())['root_uuid']


def read(path):
    return json.loads(path.read_text())


def report_checks():
    design = ET.parse(HERE/f'{NAME}.net')
    components = {c.attrib['ref']:c for c in design.findall('./components/comp')}
    pins = {(n.attrib['ref'],n.attrib['pin']):net.attrib['name']
            for net in design.findall('./nets/net') for n in net.findall('node')}
    board = pcb.LoadBoard(str(HERE/f'{NAME}.kicad_pcb'))
    footprints = {f.GetReference():f for f in board.GetFootprints()}
    assert set(footprints) == set(components) | {'MH1','MH2','MH3','MH4'}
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
        assert fp.GetPath().AsString() == '/' + ROOT + part.find('sheetpath').attrib['tstamps'] + part.findtext('tstamps'), ref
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
    expect('U11',{3:'CLK_MASTER',11:'CLK_MASTER',9:'CLOCK_STARTED'})
    expect('U16',{1:'CLOCK_STARTED',2:'RUN_ENABLE',13:'FAULT_OK',12:'ENABLE6'})
    expect('JIN1',{1:'VIN_PROTECTED'})
    expect('JAUX1',{1:'AUX5V5'})
    expect('JAUX2',{1:'PGND'})
    expect('RAG1',{1:'AGND',2:'PGND'})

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
            'board_sha256':digest,
            'electrical_pad_net_checks':pad_count,'copper_layers':board.GetCopperLayerCount(),
            'conventional_through_vias':len(vias),'controller_pinout_ok':True,
            'erc_findings':sum(len(s['violations']) for s in erc['sheets']),
            'drc_findings':dict(Counter(x['type'] for x in drc['violations'])),
            'unconnected_items':len(drc['unconnected_items']),
            'schematic_pcb_parity_findings':len(drc['schematic_parity']),
            'extended_geometry_pass':geometry['pass'],
            'inherited_zone_outlines_checked':len(before),'changed_inherited_zone_outlines':changed_power,
            'vias_without_explicit_double_tenting':untented_vias,
            'fabrication_release':'HOLD'}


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
