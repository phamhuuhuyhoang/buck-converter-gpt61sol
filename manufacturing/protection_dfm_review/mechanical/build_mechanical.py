"""Build and audit review STEP solids for the current LTC3890 protection PCB.

Run beside bare_board.step and probe_access.csv with cadquery-ocp installed.
The PCB argument is the KiCad native board. Dimensions are millimetres.
"""
import argparse
import csv
from dataclasses import dataclass
from itertools import combinations
import json
import math
from pathlib import Path
import re

from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Trsf, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopoDS import TopoDS_Compound

DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Footprint:
    x: float
    y: float
    side: str
    name: str
    rotation: float


def footprint_positions(board):
    footprints = {}
    for item in board.read_text().split('\n\t(footprint ')[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', item)[1]
        side = re.search(r'\(layer "([^"]+)"', item)[1]
        x, y, *rotation = map(float, re.search(r'\(at ([^)]*)', item)[1].split())
        footprints[ref] = Footprint(x, y, side, item.splitlines()[0].strip('"'), rotation[0] if rotation else 0)
    return footprints


def box(x0, x1, y0, y1, bottom, top):
    # KiCad Y increases down the board. STEP Y increases in the opposite direction.
    return BRepPrimAPI_MakeBox(
        gp_Pnt(x0, -y1, bottom), x1-x0, y1-y0, top-bottom
    ).Shape()


def cylinder(x, y, radius, bottom, top):
    axis = gp_Ax2(gp_Pnt(x, -y, bottom), gp_Dir(0, 0, 1))
    return BRepPrimAPI_MakeCylinder(axis, radius, top-bottom).Shape()


def compound(shapes):
    builder = BRep_Builder()
    result = TopoDS_Compound()
    builder.MakeCompound(result)
    for shape in shapes:
        builder.Add(result, shape)
    return result


def joined(shapes):
    shape, *remaining = shapes
    for other in remaining:
        operation = BRepAlgoAPI_Fuse(shape, other)
        assert operation.IsDone()
        shape = operation.Shape()
    return shape


def drill(shape, holes, bottom, top):
    for x, y, diameter in holes:
        operation = BRepAlgoAPI_Cut(shape, cylinder(x, y, diameter/2, bottom-1, top+1))
        assert operation.IsDone()
        shape = operation.Shape()
    return shape


def volume(shape):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return props.Mass()


def bounds(shape):
    area = Bnd_Box()
    BRepBndLib.Add_s(shape, area)
    return [tuple(getattr(p, c)() for c in ('X','Y','Z')) for p in (area.CornerMin(), area.CornerMax())]


def intersection_volume(first, second):
    operation = BRepAlgoAPI_Common(first, second)
    assert operation.IsDone()
    return volume(operation.Shape())


def write_step(name, shape):
    assert BRepCheck_Analyzer(shape).IsValid(), name
    writer = STEPControl_Writer()
    assert writer.Transfer(shape, STEPControl_AsIs) == IFSelect_RetDone
    assert writer.Write(str(DIR/name)) == IFSelect_RetDone


def read_step(path):
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(path)) == IFSelect_RetDone
    assert reader.TransferRoots() > 0
    return reader.OneShape()


def output_bar(feet, takeoff_y, bottom):
    top = bottom+6
    y_start, y_end = feet[0].y-7, feet[1].y+7
    rail = box(204, 228, y_start, y_end, bottom, top)
    branches = [box(pt.x-7, 205, pt.y-7, pt.y+7, bottom, top) for pt in feet]
    wing = box(227, 256, takeoff_y-12, takeoff_y+12, bottom, top)
    holes = [(pt.x, pt.y, 5.5) for pt in feet] + [(244, takeoff_y, 8.5)]
    return drill(joined([rail, *branches, wing]), holes, bottom, top)


def input_bar(foot):
    bottom, top = 6, 11
    blank = box(-22, 16, foot.y-7, foot.y+7, bottom, top)
    return drill(blank, [(foot.x, foot.y, 5.5), (-12, foot.y, 6.6)], bottom, top)


def power_posts(feet, height):
    return [
        drill(cylinder(p.x, p.y, 5.5, 0, height), [(p.x, p.y, 5.5)], 0, height)
        for p in feet
    ]


def cooler(mounts):
    base_bottom, base_top, fin_top = 26, 34, 184
    base = box(20, 174, 6, 134, base_bottom, base_top)
    fin_x = [21.55+i*10.6 for i in range(15)]
    fins = [box(x, x+2.5, 6, 134, base_top, fin_top) for x in fin_x]
    blank_fin = box(0, 2.5, 0, 128, 0, 152)
    ears = []
    for pt in mounts:
        inner_x = 22 if pt.x < 100 else 173
        outer_x = pt.x-5 if pt.x < 100 else pt.x+5
        ear = box(min(inner_x, outer_x), max(inner_x, outer_x), pt.y-5, pt.y+5, base_bottom, base_top)
        ears.append(drill(ear, [(pt.x, pt.y, 3.4)], base_bottom, base_top))
    plate_blank = joined([base, *ears])
    sink = joined([plate_blank, *fins])
    plate_slots = plate_blank
    for x in fin_x:
        slot = box(x-.05, x+2.55,5,135,32,35)
        operation = BRepAlgoAPI_Cut(plate_slots, slot)
        assert operation.IsDone()
        plate_slots = operation.Shape()
    sleeves = [
        drill(cylinder(pt.x, pt.y, 4, 0, base_bottom), [(pt.x, pt.y, 3.4)], 0, base_bottom)
        for pt in mounts
    ]
    return sink, sleeves, plate_slots, blank_fin


def contact_shoe(reference, point):
    x, y = point.x, point.y
    # Offset the six shoes beside the tall inductor courtyards toward the PCB center.
    offset = (1 if y < 70 else -1) if reference.startswith('QLB') else 0
    shaft_y = y+1.8*offset
    tip_y = y+.70*offset
    shaft_half = 1.8 if offset else 3
    shaft = box(x-3.5, x+3.5, shaft_y-shaft_half, shaft_y+shaft_half, 4.5, 26)
    tip = box(x-1.75, x+1.75, tip_y-1.75, tip_y+1.75, 1.3, 4.5)
    return joined([shaft, tip])


def component_envelopes(footprints):
    # Body dimensions from the current project's review VRML envelope models.
    boxes = {
        'Review:TI_Q5B_5x6': (6.1,5.1,.05,1.10),
        'Review:WE_HCFT_2520_74437625200122': (26,21.6,.05,22.80),
        'Review:CSS2H_3920_Kelvin': (10.3,5.5,.05,1.87),
    }
    front, back = [], []
    for fp in footprints.values():
        if fp.name == 'Review:CP_D10_P5_H21p5':
            body = cylinder(fp.x,fp.y,5.25,.05,21.55) if fp.side == 'F.Cu' else cylinder(fp.x,fp.y,5.25,-23.55,-2.05)
        elif fp.name in boxes:
            w,h,z0,z1 = boxes[fp.name]
            if round(fp.rotation)%180:
                assert round(fp.rotation)%180 == 90
                w,h=h,w
            body = box(fp.x-w/2,fp.x+w/2,fp.y-h/2,fp.y+h/2,z0,z1)
        else:
            continue
        (front if fp.side == 'F.Cu' else back).append(body)
    return compound(front),compound(back)


def thermal_screen():
    # One-dimensional straight-fin efficiency with adiabatic tips.
    area = 2*15*0.128*0.150
    exposed_base = (0.154-15*0.0025)*0.128
    cases = []
    for h in (3, 5, 7):
        ml = math.sqrt(2*h/(167*0.0025))*0.150
        efficiency = math.tanh(ml)/ml
        conductance = h*(area*efficiency+exposed_base)
        cases.append({
            'h_w_per_m2k': h,
            'fin_efficiency': efficiency,
            'sink_air_k_per_w': 1/conductance,
            'sink_c_at_118_662w_40c_ambient': 40+118.662/conductance,
            'heat_at_50k_rise_w': 50*conductance,
        })
    return cases


def conductor_screen():
    rho = 2.12e-8
    # R = rho * length / area, with millimetre geometry converted to metres.
    resistance = lambda length, area: 1000*rho*length/area
    output = 2000/6.125
    load_branch = output/2
    output_tab = resistance(27, 14*6)
    output_vertical = resistance(118, 24*6)
    output_wing = resistance(28, 24*6)
    input_bar_r = resistance(21, 14*5)
    contacts = 20e-6
    return {
        'hot_copper_resistivity_ohm_m_assumed': rho,
        'output_total_a_reference': output,
        'output_tab_current_density_a_mm2_at_equal_share': load_branch/(14*6),
        'output_rail_current_density_a_mm2_at_all_current': output/(24*6),
        'output_worst_path_copper_uohm': (output_tab+output_vertical+output_wing)*1e6,
        'output_pair_balanced_copper_w': 2*(load_branch**2*(2*output_tab+output_vertical)+output**2*output_wing),
        'output_pair_contact_w_at_20uohm_each_assumption': 2*(2*load_branch**2+output**2)*contacts,
        'input_pair_copper_w_at_150a': 2*150**2*input_bar_r,
        'minimum_bolt_section_output_wing_mm2': (24-8.5)*6,
        'minimum_bolt_section_output_tab_mm2': (14-5.5)*6,
        'minimum_bolt_section_input_bar_mm2': (14-6.6)*5,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pcb', type=Path)
    args = parser.parse_args()
    refs = footprint_positions(args.pcb)
    feet_p = [refs[f'JOUTP{i}'] for i in (1,2)]
    feet_n = [refs[f'JOUTN{i}'] for i in (1,2)]
    feet_in = [refs[f'JIN{i}'] for i in (1,2)]
    assert [(pt.x, pt.y) for pt in [*feet_p,*feet_n,*feet_in]] == [(189,11),(189,129),(189,29),(189,111),(9,62),(9,80)]
    mounts = [refs[f'MH{i}'] for i in range(1,5)]
    mosfets = sorted(ref for ref in refs if re.fullmatch(r'Q(H|LA|LB)[1-6]',ref))
    assert len(mosfets) == 18
    assert all(refs[ref].side == 'F.Cu' for ref in mosfets)

    op, on = output_bar(feet_p, 49, 12), output_bar(feet_n, 91, 22)
    ip, inn = map(input_bar, feet_in)
    iposts = [*power_posts(feet_p,12), *power_posts(feet_n,22), *power_posts(feet_in,6)]
    spacer = box(202, 230, 2, 138, 18, 22)
    sink, supports, plate_slots, blank_fin = cooler(mounts)
    shoes = [contact_shoe(ref, refs[ref]) for ref in mosfets]
    assert all(intersection_volume(a,b) < 1e-7 for a,b in combinations(shoes,2))
    thermal = compound([sink, *supports, *shoes])
    copper = compound([op, on, ip, inn, *iposts])

    source_board = read_step(DIR/'bare_board.step')
    top = bounds(source_board)[1][2]-1e-7
    transform = gp_Trsf()
    transform.SetTranslation(gp_Vec(0,0,-top))
    board = BRepBuilderAPI_Transform(source_board, transform, True).Shape()

    with (DIR/'probe_access.csv').open(newline='') as stream:
        probes = [(row['reference'],float(row['x_mm']),float(row['y_mm'])) for row in csv.DictReader(stream)]
    assert len(probes) == 56
    approaches = compound([cylinder(x,y,1,-27,-2) for _,x,y in probes])
    # Backside nut/standoff projection allowance. The real hardware remains to be overlaid.
    back_hardware = compound([
        *[cylinder(pt.x,pt.y,5.5,-8,-2) for pt in [*feet_p,*feet_n,*feet_in]],
        *[cylinder(pt.x,pt.y,4.5,-8,-2) for pt in mounts],
    ])
    front_bodies, back_bodies = component_envelopes(refs)
    assembly = compound([board, copper, spacer, thermal, back_hardware, front_bodies, back_bodies])

    lugs = [(244,49,18),(244,91,28),(-12,62,11),(-12,80,11)]
    lug_objects = [op,on,ip,inn]
    for index,(x,y,z) in enumerate(lugs):
        tool = cylinder(x,y,10,z,200)
        for other in [*lug_objects[:index],*lug_objects[index+1:],thermal]:
            assert intersection_volume(tool,other) < 1e-7
    # Test electrical separation between modeled conductor bodies, and against the metal cooler.
    for bar_a, bar_b in combinations([op,on,ip,inn],2):
        assert intersection_volume(bar_a,bar_b) < 1e-7
    assert intersection_volume(copper,thermal) < 1e-7
    assert intersection_volume(copper,spacer) < 1e-7
    assert intersection_volume(approaches,back_hardware) < 1e-7
    assert intersection_volume(approaches,back_bodies) < 1e-7
    assert intersection_volume(front_bodies,thermal) < 1e-7
    assert intersection_volume(front_bodies,copper) < 1e-7
    front_clearance = round(26-bounds(front_bodies)[1][2],2)
    assert front_clearance > 3

    for filename,shape in [
        ('busbar_out_positive.step',op),('busbar_out_return.step',on),
        ('busbar_in_positive.step',ip),('busbar_in_return.step',inn),
        ('busbar_insulator.step',spacer),('busbar_collector_spacers.step',compound(iposts)),
        ('heatsink_plate_and_fins.step',sink),('heatsink_base_slotted.step',plate_slots),
        ('heatsink_fin_blank.step',blank_fin),('heatsink_supports_and_shoes.step',compound([*supports,*shoes])),
        ('mechanical_assembly.step',assembly),('rear_probe_keepouts.step',approaches),
        ('power_component_envelopes.step',compound([front_bodies,back_bodies])),
    ]:
        write_step(filename,shape)
    minimum, maximum = bounds(assembly)
    extents = [round(b-a,3) for a,b in zip(minimum,maximum)]
    result = {
        'board_side_convention': 'X matches KiCad, STEP Y is the negative of KiCad Y, F.Cu surface is Z=0.',
        'assembly_bbox_mm': extents,
        'bounding_density_w_per_in3_at_2kw': 2000/(math.prod(extents)/25.4**3),
        'tested_lug_tool_diameter_mm': 20,
        'probe_approach_count': len(probes),
        'probe_approach_mm': [2,25],
        'probe_intersections_with_modeled_rear_fasteners': 0,
        'front_bank_clearance_nominal_mm': front_clearance,
        'mosfet_nominal_gap_mm': .20,
        'modeled_power_component_interference': 0,
        'fin_pitch_mm': 10.6,
        'open_channel_mm': 8.1,
        'nominal_bond_slot_mm': [2.6,2],
        'sink_basis': 'Screen uses specified h and ideal fin-base bond. Shoe, mold, TIM and spreading losses are separate.',
        'terminal_locations_kicad_mm': {ref:[refs[ref].x,refs[ref].y] for ref in
            ('JIN1','JIN2','JOUTP1','JOUTP2','JOUTN1','JOUTN2')},
        'mounting_hole_locations_kicad_mm': {f'MH{i+1}':[pt.x,pt.y] for i,pt in enumerate(mounts)},
        'sink_aluminum_mass_kg_estimate': volume(sink)*2.7e-6,
        'mosfet_shoe_locations_kicad_mm': {ref:[refs[ref].x,refs[ref].y] for ref in mosfets},
        'conductor_screen': conductor_screen(),
        'thermal_screen': thermal_screen(),
    }
    (DIR/'mechanical_checks.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    main()
