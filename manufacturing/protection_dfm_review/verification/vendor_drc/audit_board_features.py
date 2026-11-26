"""Audit physical geometry and flag separate parallel same-net trace gaps for CAM."""
import argparse
import collections
import hashlib
import json
import math
from pathlib import Path

import pcbnew as pcb

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('board', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
board = pcb.LoadBoard(str(args.board))


def mm(value):
    return round(pcb.ToMM(value), 6)


def point(vector):
    return [mm(vector.x), mm(vector.y)]


graphics = list(board.GetDrawings())
for footprint in board.GetFootprints():
    graphics += [footprint.Reference(), footprint.Value(), *footprint.GraphicalItems()]
silkscreen = (pcb.F_SilkS, pcb.B_SilkS)
text_sizes = []
strokes = []
for item in graphics:
    if item.GetLayer() not in silkscreen:
        continue
    if hasattr(item, 'GetText'):
        if item.IsVisible():
            text_sizes.append([mm(item.GetTextHeight()), mm(item.GetTextThickness())])
    elif hasattr(item, 'GetWidth'):
        strokes.append(mm(item.GetWidth()))

vias = [t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)]
pads = [pad for f in board.GetFootprints() for pad in f.Pads()]
pth = [p for p in pads if p.GetAttribute() == pcb.PAD_ATTRIB_PTH]
npth = [p for p in pads if p.GetAttribute() == pcb.PAD_ATTRIB_NPTH]
tracks = [t for t in board.GetTracks() if not isinstance(t, pcb.PCB_VIA)]
hole_sizes = [mm(p.GetDrillSize().x) for p in pth]
min_via = min(mm(t.GetDrill()) for t in vias)
# This board's rectangular perimeter consists of straight Edge.Cuts segments.
edges = [d for d in board.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts]
assert len(edges) == 4 and all(d.GetShape() == pcb.SHAPE_T_SEGMENT for d in edges)
corners = [point(p) for d in edges for p in (d.GetStart(), d.GetEnd())]
xs, ys = zip(*corners)

# JLCPCB illustrates spacing between parallel same-net traces. Sweep parallel
# primitives with overlapping run lengths. Do not flag physically touching
# copper at intended joins. A reviewer can inspect the listed gap coordinates.
by_direction = collections.defaultdict(list)
for t in tracks:
    if isinstance(t, pcb.PCB_ARC):
        continue
    a, b = point(t.GetStart()), point(t.GetEnd())
    dx,dy = b[0]-a[0],b[1]-a[1]
    if dx < 0 or dx == 0 and dy < 0:
        dx,dy=-dx,-dy
    length=math.hypot(dx,dy)
    if not length:
        continue
    u,v=dx/length,dy/length
    s1,s2 = sorted((a[0]*u+a[1]*v,b[0]*u+b[1]*v))
    perp = a[1]*u-a[0]*v
    by_direction[(t.GetNetname(),board.GetLayerName(t.GetLayer()),round(math.atan2(v,u),5))].append(
        (perp,s1,s2,mm(t.GetWidth())/2,a,b))

zone_fills = collections.defaultdict(list)
layer_by_name = {board.GetLayerName(t.GetLayer()): t.GetLayer() for t in tracks}
for zone in board.Zones():
    if zone.GetIsRuleArea():
        continue
    for layer_name, layer_id in layer_by_name.items():
        if zone.IsOnLayer(layer_id):
            zone_fills[(zone.GetNetname(), layer_name)].append(zone.GetFilledPolysList(layer_id))

gaps = []
for (net,layer,angle), group in by_direction.items():
    group.sort()
    max_half_width = max(row[3] for row in group)
    for i,(p1,s1,e1,w1,a1,b1) in enumerate(group):
        for j in range(i+1,len(group)):
            p2,s2,e2,w2,a2,b2=group[j]
            if p2-p1-w1-max_half_width >= .25:
                break
            gap=p2-p1-w1-w2
            overlap=min(e1,e2)-max(s1,s2)
            if 0.00001 < gap < .24999 and overlap > .00001:
                u, v = math.cos(angle), math.sin(angle)
                start = max(s1, s2)
                samples = []
                for along in (.05, .25, .5, .75, .95):
                    for across in (.10, .50, .90):
                        s = start + along * overlap
                        p = p1 + w1 + across * gap
                        samples.append(pcb.VECTOR2I(pcb.FromMM(s*u-p*v), pcb.FromMM(s*v+p*u)))
                fills = zone_fills[(net, layer)]
                in_fill = sum(any(poly.Contains(sample) for poly in fills) for sample in samples)
                gaps.append({'net':net,'layer':layer,'gap_mm':round(gap,6),
                             'parallel_overlap_mm':round(overlap,6),
                             'samples_inside_same_net_zone_fill':in_fill,'total_samples':len(samples),
                             'track_a_mm':[a1,b1],'track_b_mm':[a2,b2]})
gaps.sort(key=lambda a:a['gap_mm'])
settings=board.GetDesignSettings()
report={
    'board_sha256':hashlib.sha256(args.board.read_bytes()).hexdigest(),
    'outline_mm':[round(max(xs)-min(xs),6),round(max(ys)-min(ys),6)],
    'copper_layers':board.GetCopperLayerCount(),
    'board_thickness_mm':mm(settings.GetBoardThickness()),
    'minimum_track_width_mm':min(mm(t.GetWidth()) for t in tracks),
    'via_drill_histogram_mm':dict(collections.Counter(mm(v.GetDrill()) for v in vias)),
    'plated_component_hole_histogram_mm':dict(collections.Counter(hole_sizes)),
    'npth_histogram_mm':dict(collections.Counter(mm(p.GetDrillSize().x) for p in npth)),
    'via_min_land_mm':min(mm(v.GetWidth(pcb.F_Cu)) for v in vias),
    'minimum_nominal_via_annulus_mm':round(min(mm(v.GetWidth(pcb.F_Cu)-v.GetDrill())/2 for v in vias),6),
    'nominal_thickness_to_minimum_via_drill':mm(settings.GetBoardThickness())/min_via,
    'both_side_tented_via_count':sum(
        v.GetFrontTentingMode()==pcb.TENTING_MODE_TENTED and v.GetBackTentingMode()==pcb.TENTING_MODE_TENTED for v in vias),
    'green_mask_web_mm':mm(settings.m_SolderMaskMinWidth),
    'drawn_mask_expansion_mm':mm(settings.m_SolderMaskExpansion),
    'visible_silkscreen_text_count':len(text_sizes),
    'minimum_visible_silkscreen_text_height_mm':min(h for h,w in text_sizes),
    'minimum_visible_silkscreen_text_stroke_mm':min(w for h,w in text_sizes),
    'minimum_silkscreen_graphic_stroke_mm':min(strokes),
    'jlcpcb_parallel_same_net_gaps_under_0p25_mm':gaps,
}
args.output.write_text(json.dumps(report,indent=2)+'\n')
assert report['minimum_visible_silkscreen_text_height_mm'] >= 1
assert min(report['minimum_visible_silkscreen_text_stroke_mm'],min(strokes)) >= .15
assert report['green_mask_web_mm'] >= .127
assert report['both_side_tented_via_count']==len(vias)
print('Board geometry, drills, mask and silkscreen audited.')
print(len(gaps),'parallel same-net trace-pair flags below 0.25 mm.')
