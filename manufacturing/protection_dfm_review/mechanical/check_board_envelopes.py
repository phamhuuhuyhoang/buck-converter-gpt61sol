"""Check prototype access against the native KiCad footprint courtyards."""
import argparse
import csv
import json
from pathlib import Path
import re

import pcbnew

DIR = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('pcb', type=Path)
pcb = pcbnew.LoadBoard(str(parser.parse_args().pcb))


def point(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def courtyard(footprint):
    layer = pcbnew.B_CrtYd if footprint.GetLayer() == pcbnew.B_Cu else pcbnew.F_CrtYd
    return footprint.GetCourtyard(layer)


def coordinates(footprint):
    pos = footprint.GetPosition()
    return pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)


back = {}
front = {}
for footprint in pcb.GetFootprints():
    reference = footprint.GetReference()
    if not reference.startswith('TP'):
        (back if footprint.GetLayer() == pcbnew.B_Cu else front)[reference] = footprint

with (DIR/'probe_access.csv').open(newline='') as stream:
    probes = {
        row['reference']: point(float(row['x_mm']), float(row['y_mm']))
        for row in csv.DictReader(stream)
    }

rear_courts = {ref:courtyard(fp) for ref,fp in back.items()}
rear_courts = {ref:shape for ref,shape in rear_courts.items() if shape.OutlineCount()}
nearest = {
    test: min(
        ((pcbnew.ToMM(shape.Distance(pos)), ref) for ref,shape in rear_courts.items()),
        key=lambda item:item[0],
    ) for test,pos in probes.items()
}
probe_clearances = [(test,*value) for test,value in nearest.items()]
probe_clearances.sort(key=lambda row: row[1])
jctrl = rear_courts['JCTRL1']
jctrl_hits = [
    ref for ref,shape in rear_courts.items()
    if ref != 'JCTRL1' and jctrl.Collide(shape, pcbnew.FromMM(2))
]

mosfets = {ref:fp for ref,fp in front.items() if re.fullmatch(r'Q(H|LA|LB)[1-6]',ref)}
tall_front = {
    ref:courtyard(fp) for ref,fp in front.items()
    if re.fullmatch(r'(CIN|COUT|L|JIN|JOUTP|JOUTN)\d+',ref)
    and any(pad.GetDrillSize().x > 0 for pad in fp.Pads())
}
front_terminal_hits = {}
for ref in ('JIN1','JIN2','JOUTP1','JOUTP2','JOUTN1','JOUTN2'):
    center = point(*coordinates(front[ref]))
    front_terminal_hits[ref] = [
        other for other,shape in tall_front.items()
        if ref != other and shape.OutlineCount() and shape.Collide(center, pcbnew.FromMM(8))
    ]
shoe_shaft_hits = {}
for ref,fp in mosfets.items():
    x,y=coordinates(fp)
    offset = (1 if y < 70 else -1) if ref.startswith('QLB') else 0
    shaft_y = y+1.8*offset
    tip_y = y+.70*offset
    shaft_half = 1.8 if offset else 3
    shaft = pcbnew.SHAPE_RECT(point(x-3.5, shaft_y-shaft_half),point(x+3.5,shaft_y+shaft_half))
    tip = pcbnew.SHAPE_RECT(point(x-1.75,tip_y-1.75),point(x+1.75,tip_y+1.75))
    hits = [
        other for other,shape in tall_front.items() if shape.OutlineCount()
        and any(shape.Collide(test,pcbnew.FromMM(.2)) for test in (shaft,tip))
    ]
    if hits:
        shoe_shaft_hits[ref]=hits

report = {
    'probe_count': len(probes),
    'mechanical_rear_approach_radius_mm': 1,
    'closest_rear_courtyard': probe_clearances[0],
    'rear_probe_courtyard_interference': [row for row in probe_clearances if row[1] < 1],
    'rear_probe_nearest_courtyard_mm': probe_clearances,
    'rear_footprints_without_courtyard': sorted(set(back)-set(rear_courts)),
    'jctrl_dist_to_other_rear_courtyard_passes_2_mm': not jctrl_hits,
    'jctrl_nearby_at_2_mm': jctrl_hits,
    'front_8_mm_socket_radius_courtyard_hits': front_terminal_hits,
    'front_thermal_shoe_tall_courtyard_hits': shoe_shaft_hits,
}
(DIR/'board_courtyard_checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['closest_rear_courtyard'], report['rear_probe_courtyard_interference'])
print('JCTRL1',jctrl_hits,'front socket',front_terminal_hits,'shoes',shoe_shaft_hits)
