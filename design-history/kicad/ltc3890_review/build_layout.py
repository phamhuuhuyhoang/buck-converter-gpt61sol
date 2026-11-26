"""Generate a placement seed without overwriting the routed LTC3890 board."""
import argparse
from collections import Counter
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET

import pcbnew as pcb

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'layout_review'
LIB = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
NAME = 'buck_integrated'
ROOT = json.loads((BASE/'design_map.json').read_text())['root_uuid']


def xy(x, y):
    return pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))


def positions():
    placed = {'CAUXBK1': (17, 45, 0, True)}
    for ic in range(1, 4):
        x = 44 + 55*(ic-1)
        a, b = 2*ic-1, 2*ic
        local = {
            f'U{ic}': (0, 70, 90),
            f'CVCCA{ic}': (7.15, 67.05, 180),
            f'CVCCB{ic}': (6.75, 69.85, 180),
            f'CVCCX{ic}': (7.1, 73.3, 180),
            f'CVIN{ic}': (4.9, 62.4, 90),
            f'RRT{ic}': (3.7, 77.15, 180),
            f'RVCB{ic}': (10.95, 68.7, 180),
            f'DVCC{ic}': (12.15, 73.3, 180),
            f'CBOOT{a}': (-.9, 62.9, 180),
            f'DBOOT{a}': (-.9, 59.3, 180),
            f'CBOOT{b}': (-1.6, 77.1, 180),
            f'DBOOT{b}': (-5.65, 80.4, 180),
            f'CCS{a}': (-6.7, 67.0, 180),
            f'RCS{a}': (-9.8, 67.0, 180),
            f'CCS{b}': (-6.7, 70.3, 180),
            f'RCS{b}': (-9.8, 70.3, 180),
        }
        placed.update({r:(x+dx,y,angle,True) for r,(dx,y,angle) in local.items()})
    placed.update({'RGH2': (48.5,76.72,90,False), 'RGH6': (158.5,76.72,90,False),
                   'CCS1': (50.9,78.15,180,True), 'RCS1': (54.3,78.15,180,True)})
    return placed


def footprint_id(fp):
    return fp.GetFPIDAsString()


def load_fp(identifier):
    lib, name = identifier.split(':')
    path = HERE/'Review.pretty' if lib == 'Review' else LIB/(lib+'.pretty')
    fp = pcb.FootprintLoad(str(path), name)
    assert fp is not None, identifier
    fp.SetFPID(pcb.LIB_ID(lib,name))
    return fp


def build(output):
    board = pcb.LoadBoard(str(BASE/f'{NAME}.kicad_pcb'))
    doc = ET.parse(HERE/f'{NAME}.net')
    components = {c.attrib['ref']:c for c in doc.findall('./components/comp')}
    pin_net = {(p.attrib['ref'],p.attrib['pin']):n.attrib['name']
               for n in doc.findall('./nets/net') for p in n.findall('node')}
    expected_nets = set(pin_net.values())
    nets = {n.GetNetname():n for n in board.GetNetInfo().NetsByNetcode().values() if n.GetNetname()}
    for net in sorted(expected_nets-nets.keys()):
        nets[net] = pcb.NETINFO_ITEM(board,net)
        board.Add(nets[net])

    placement = positions()
    original = {fp.GetReference():fp for fp in board.GetFootprints()}
    board.BuildConnectivity()
    connectivity = board.GetConnectivity()
    ripup = set()
    discard_nets = {n for n in nets if n not in expected_nets}
    discard_nets.update(n for n in nets if re.fullmatch(r'(TG|BG|BOOST|VCC|RT)\d+',n))
    # Start fresh at replaced pin escapes. Shared power and sense runs are retained beyond the changed pads.
    for ref, fp in original.items():
        if ref.startswith('MH'):
            continue
        for pad in fp.Pads():
            new_net = pin_net.get((ref,pad.GetNumber()))
            moves = ref in placement or ref not in components
            if moves or new_net != pad.GetNetname():
                for track in connectivity.GetConnectedTracks(pad):
                    if track.GetNetCode() != pad.GetNetCode():
                        continue
                    # A shunt tap may use artwork under its pad. Only change tracks on affected footprints.
                    ripup.add(track.m_Uuid.AsString())

    removed = Counter()
    for track in list(board.GetTracks()):
        name = track.GetNetname()
        if (name in discard_nets or track.m_Uuid.AsString() in ripup):
            removed[name] += 1
            board.Delete(track)

    for ref, fp in original.items():
        if ref not in components and not ref.startswith('MH'):
            board.Delete(fp)

    for ref, component in components.items():
        identifier = component.findtext('footprint')
        fp = original.get(ref)
        if fp is None or footprint_id(fp) != identifier:
            new = load_fp(identifier)
            board.Add(new)
            if fp is not None:
                new.SetPosition(fp.GetPosition())
                if fp.IsFlipped():
                    new.Flip(fp.GetPosition(),pcb.FLIP_DIRECTION_LEFT_RIGHT)
                new.SetOrientationDegrees(fp.GetOrientationDegrees())
                board.Delete(fp)
            fp = new
            fp.SetReference(ref)
            fp.Reference().SetTextSize(xy(.85,.85))
            fp.Reference().SetTextThickness(pcb.FromMM(.12))
        if ref in placement:
            x,y,angle,back = placement[ref]
            point = xy(x,y)
            fp.SetPosition(point)
            if back != fp.IsFlipped():
                fp.Flip(point,pcb.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetOrientationDegrees(angle)
            fp.Reference().SetLayer(pcb.B_Fab if back else pcb.F_Fab)
            fp.Reference().SetPosition(xy(x,y-1.8))
            fp.Value().SetVisible(False)
        fp.SetValue(component.findtext('value'))
        fp.SetPath(pcb.KIID_PATH('/'+ROOT+component.find('sheetpath').attrib['tstamps']+component.findtext('tstamps')))
        for key in ('MPN','Manufacturer'):
            field = component.find(f'./fields/field[@name="{key}"]')
            if field is not None:
                fp.SetField(key, field.text or '')
                fp.GetField(key).SetVisible(False)
        for pad in fp.Pads():
            num = pad.GetNumber()
            if num:
                pad.SetNet(nets[pin_net[(ref,num)]])

    for zone in list(board.Zones()):
        if zone.GetNetname() in discard_nets and zone.GetNetname() not in expected_nets:
            board.Delete(zone)
        else:
            zone.UnFill()
    for drawing in board.GetDrawings():
        if not isinstance(drawing,pcb.PCB_TEXT):
            continue
        if 'VIN_RAW' in drawing.GetText():
            drawing.SetText('JAUX 5.5 V SEQUENCED')
        if 'LAYOUT REVIEW ONLY' in drawing.GetText():
            drawing.SetText('2 kW / LTC3890 - REVIEW ONLY')

    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(output),board)
    print(f'{len(components)} electrical footprints. Removed {sum(removed.values())} obsolete copper items.')
    print(dict(sorted(removed.items())))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path, help='New location for the unrouted PCB seed')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output exists; choose a new seed path')
    build(args.output)
