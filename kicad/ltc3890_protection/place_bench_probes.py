"""Add rear probe pads to existing traces without creating sensing stubs."""
import argparse
from collections import defaultdict
from functools import lru_cache
from heapq import heappop, heappush
import csv
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import pcbnew as pcb


HERE = Path(__file__).resolve().parent
BOARD = 'buck_integrated'
LIBRARY = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/TestPoint.pretty')
REAR = pcb.B_Cu
GRID = 4
COURTYARD = 1.045
LAND = .5


def mm(v):
    return v.x / 1e6, v.y / 1e6


def vec(p):
    return pcb.VECTOR2I(*(round(i * 1e6) for i in p))


def bounds(box):
    x, y = mm(box.GetOrigin())
    a, b = mm(box.GetEnd())
    return x, y, a, b


def point_to_rect(p, b):
    return math.hypot(max(b[0] - p[0], 0, p[0] - b[2]),
                      max(b[1] - p[1], 0, p[1] - b[3]))


def point_to_segment(p, a, b):
    x, y = b[0] - a[0], b[1] - a[1]
    den = x*x + y*y
    if not den:
        return math.dist(p, a)
    u = max(0, min(1, ((p[0]-a[0])*x + (p[1]-a[1])*y)/den))
    return math.hypot(p[0]-a[0]-u*x, p[1]-a[1]-u*y)


def cells(box):
    x0, y0, x1, y1 = (math.floor(v / GRID) for v in box)
    for x in range(x0, x1+1):
        for y in range(y0, y1+1):
            yield x, y


def add_item(index, box, item, margin=0):
    x0, y0, x1, y1 = box
    for key in cells((x0-margin, y0-margin, x1+margin, y1+margin)):
        index[key].append(item)


def pad_named(footprint, pin):
    return next(q for q in footprint.Pads() if q.GetNumber() == pin)


def point_candidates(a, b):
    length = math.dist(a, b)
    n = max(1, math.ceil(length / .27))
    for j in range(n+1):
        p = tuple(a[k]+(b[k]-a[k])*j/n for k in (0,1))
        for dx,dy in ((0,0),(.24,0),(-.24,0),(0,.24),(0,-.24),(.36,0),(-.36,0),(0,.36),(0,-.36)):
            yield round(p[0]+dx,4),round(p[1]+dy,4)


def apply(source, output):
    design = ET.parse(HERE / f'{BOARD}.net')
    parts = {c.attrib['ref']: c for c in design.findall('./components/comp')}
    root = re.search(r'\(uuid\s+([0-9a-f-]+)\)', (HERE / f'{BOARD}.kicad_sch').read_text())[1]
    board = pcb.LoadBoard(str(source))
    footprints = {f.GetReference():f for f in board.GetFootprints()}
    config = json.loads((HERE / 'probe_points.json').read_text())
    assert not set(footprints).intersection(r[0] for r in config), 'Use the pre-probe board as the input'
    obstacles = defaultdict(list)
    tracks = defaultdict(list)
    centers = {}
    antennas = []
    net_pads = defaultdict(list)

    for f in board.GetFootprints():
        if f.IsFlipped() or f.GetReference().startswith(('JIN','JOUT','MH')):
            f.BuildCourtyardCaches()
            layer = pcb.B_CrtYd if f.IsFlipped() else pcb.F_CrtYd
            poly = f.GetCourtyard(layer)
            if poly.OutlineCount():
                box = bounds(poly.BBox())
                add_item(obstacles, box, ('body', box), COURTYARD+.18)
            else:
                box = bounds(f.GetBoundingBox(False,False))
                add_item(obstacles, box, ('body',box), COURTYARD+.18)
        if f.GetReference().startswith(('MH','JIN','JOUT')) or f.GetReference()=='JCTRL1':
            antennas.append((mm(f.GetPosition()), 8.0 if f.GetReference()=='JCTRL1' else 5.5))
        for q in f.Pads():
            if q.GetLayerSet().Contains(REAR) or q.GetDrillSize().x:
                box = bounds(q.GetBoundingBox())
                add_item(obstacles,box,('pad',box,q.GetNetname()),.77)
                if q.GetLayerSet().Contains(REAR) and q.GetNetname():
                    net_pads[q.GetNetname()].append((mm(q.GetPosition()),box))

    for t in board.GetTracks():
        name = t.GetNetname()
        if isinstance(t,pcb.PCB_VIA):
            p = mm(t.GetPosition())
            r = t.GetWidth(REAR)/2e6
            add_item(obstacles, (p[0],p[1],p[0],p[1]), ('via',p,r,name), LAND+r+.21)
            if name:
                net_pads[name].append((p,(p[0]-.20,p[1]-.20,p[0]+.20,p[1]+.20)))
        elif t.GetLayer()==REAR:
            a,b = mm(t.GetStart()),mm(t.GetEnd())
            width = t.GetWidth()/1e6
            box = min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])
            add_item(obstacles,box,('track',name,a,b,width/2),LAND+.24+width/2)
            tracks[name].append((a,b,width/2))

    def available(p, name):
        if not (3 < p[0] < 197 and 3 < p[1] < 137):
            return False
        if any(math.dist(p, c) < radius for c,radius in antennas):
            return False
        for obj in obstacles[math.floor(p[0]/GRID), math.floor(p[1]/GRID)]:
            kind = obj[0]
            if kind=='body' and point_to_rect(p,obj[1])<COURTYARD+.035:
                return False
            if kind=='pad' and point_to_rect(p,obj[1])<land+.195:
                return False
            if kind=='via' and math.dist(p,obj[1])<land+obj[2]+.175:
                return False
            if kind=='probe' and math.dist(p,obj[1])<2.16:
                return False
            if kind=='track' and obj[1]!=name and point_to_segment(p,obj[2],obj[3])<land+obj[4]+.18:
                return False
        return True

    def route_probe(target, name):
        # Work on a 0.10 mm grid and connect to an existing copper trace or land.
        # Wires are 0.15 mm wide. The native parity and clearance reports remain mandatory.
        step = .10
        tx, ty = (round(v/step) for v in target)
        limit = 240
        candidates = set()
        for a,b,_width in tracks[name]:
            if point_to_segment(target,a,b)>24:
                continue
            for px,py in point_candidates(a,b):
                u = round(px/step),round(py/step)
                if point_to_segment((u[0]*step,u[1]*step),a,b)<.05:
                    candidates.add(u)
        for center,box in net_pads[name]:
            if math.dist(target,center)>24:
                continue
            for m in range(math.ceil((box[0]+.055)/step),math.floor((box[2]-.055)/step)+1):
                for n in range(math.ceil((box[1]+.055)/step),math.floor((box[3]-.055)/step)+1):
                    candidates.add((m,n))

        @lru_cache(None)
        def traversable(x,y):
            p=(x*step,y*step)
            if not (1<p[0]<199 and 1<p[1]<139):
                return False
            if abs(x-tx)>limit or abs(y-ty)>limit:
                return False
            for obj in obstacles[math.floor(p[0]/GRID),math.floor(p[1]/GRID)]:
                kind=obj[0]
                if kind=='pad' and obj[2]!=name and point_to_rect(p,obj[1])<.264:
                    return False
                if kind=='via' and obj[3]!=name and math.dist(p,obj[1])<obj[2]+.264:
                    return False
                if kind=='track' and obj[1]!=name and point_to_segment(p,obj[2],obj[3])<obj[4]+.264:
                    return False
                if kind=='probe' and obj[2]!=name and math.dist(p,obj[1])<LAND+.264:
                    return False
            return True

        heap=[]
        scores={}
        parent={}
        for u in candidates:
            if traversable(*u):
                score=math.dist(u,(tx,ty))*step*.60
                scores[u]=(score,0)
                heappush(heap,(score,u))
        while heap:
            val, u = heappop(heap)
            if val!=scores[u][0]:
                continue
            length=scores[u][1]
            x,y=u
            p=(x*step,y*step)
            if length>0 and x%2==0 and y%2==0 and available(p,name):
                route=[u]
                while u in parent:
                    u=parent[u]
                    route.append(u)
                route.reverse()
                corners=[route[0]]
                previous=None
                for a,b in zip(route,route[1:]):
                    direction=(b[0]-a[0],b[1]-a[1])
                    if direction!=previous and a!=corners[-1]:
                        corners.append(a)
                    previous=direction
                corners.append(route[-1])
                return tuple((a*step,b*step) for a,b in corners)
            if length>=14:
                continue
            for dx,dy in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)):
                nxt=(x+dx,y+dy)
                if not traversable(*nxt):
                    continue
                if dx and dy and (not traversable(x+dx,y) or not traversable(x,y+dy)):
                    continue
                delta=step*(1.41421356 if dx and dy else 1)
                nxtval=val+delta
                if nxtval<scores.get(nxt,(math.inf,0))[0]:
                    scores[nxt]=(nxtval,length+delta)
                    parent[nxt]=u
                    heappush(heap,(nxtval,nxt))
        return None

    def score(target,p,a,b):
        return math.dist(target,p)+5*point_to_segment(p,a,b)

    pairs = [row for row in config if 133 <= int(row[0][2:]) <= 138 or int(row[0][2:]) >= 151]
    order = sorted((row for row in config if row not in pairs),
                   key=lambda q:(len(tracks[q[1]]),q[0])) + pairs
    report = []
    for ref, name, anchor_ref, pin, purpose in order:
        land = .4 if ref=='TP131' else LAND
        t = pad_named(footprints[anchor_ref],pin)
        if t.GetNetname()!=name:
            raise ValueError(f'{ref}: {anchor_ref}.{pin} is {t.GetNetname()}, expected {name}')
        anchor = mm(t.GetPosition())
        target = anchor
        if ref in ('TP134','TP136','TP138','TP152','TP154','TP156','TP158','TP160','TP162'):
            mate = 'TP'+str(int(ref[2:])-1)
            target = centers.get(mate, anchor)
        candidates = {(score(target,p,a,b),p,a,b)
                      for a,b,r in tracks[name]
                      if point_to_segment(target,a,b)<50
                      for p in point_candidates(a,b)
                      if point_to_segment(p,a,b)<land+r-.17}
        choice = next((p for _,p,a,b in sorted(candidates) if available(p,name)),None)
        path = ()
        if choice is None or (target != anchor and math.dist(choice,target)>7):
            candidate = route_probe(target,name)
            if candidate is not None and (choice is None or
                    math.dist(candidate[-1],target)+.5 < math.dist(choice,target)):
                path = candidate
                choice = path[-1]
        if choice is None:
            raise ValueError(f'No rear probe placement for {ref} ({name})')
        # The controller rail pairs need local takeoffs for the fast collapse capture.
        if 133 <= int(ref[2:]) <= 138 and math.dist(choice,anchor)>12:
            local = route_probe(anchor,name)
            if local and math.dist(local[-1],anchor)<math.dist(choice,anchor):
                path,choice=local,local[-1]
        centers[ref] = choice
        for a,z in zip(path,path[1:]):
            track=pcb.PCB_TRACK(board)
            track.SetLayer(REAR)
            track.SetNet(t.GetNet())
            track.SetWidth(150000)
            track.SetStart(vec(a))
            track.SetEnd(vec(z))
            board.Add(track)
            box=min(a[0],z[0]),min(a[1],z[1]),max(a[0],z[0]),max(a[1],z[1])
            add_item(obstacles,box,('track',name,a,z,.075),.815)
        lib_name, part_name = parts[ref].findtext('footprint').split(':',1)
        path_lib = LIBRARY if lib_name=='TestPoint' else HERE/'Review.pretty'
        fp = pcb.FootprintLoad(str(path_lib),part_name)
        board.Add(fp)
        fp.SetPosition(vec(choice))
        fp.Flip(vec(choice),pcb.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetFPID(pcb.LIB_ID(lib_name,part_name))
        fp.SetReference(ref)
        for field in parts[ref].findall('./fields/field'):
            name_field=field.attrib['name']
            if name_field not in ('MPN','Manufacturer'):
                continue
            fp.SetField(name_field,field.text or '')
            fp.GetField(name_field).SetVisible(False)
        fp.SetValue(parts[ref].findtext('value'))
        fp.SetPath(pcb.KIID_PATH('/'+root+parts[ref].find('sheetpath').get('tstamps')+parts[ref].findtext('tstamps')))
        fp.Reference().SetLayer(pcb.B_Fab)
        fp.Reference().SetPosition(vec((choice[0],choice[1]-1.48)))
        fp.Reference().SetTextSize(vec((.65,.65)))
        fp.Value().SetVisible(False)
        pad = pad_named(fp,'1')
        pad.SetNet(t.GetNet())
        fp.SetExcludedFromBOM(True)
        fp.SetExcludedFromPosFiles(True)
        x,y = choice
        add_item(obstacles,(x,y,x,y),('probe',choice,name),2.16)
        report.append((ref,name,*[round(q,4) for q in choice],'B.Cu',anchor_ref,pin,round(math.dist(anchor,choice),3),2*land,round(sum(math.dist(a,z) for a,z in zip(path,path[1:])),3),purpose))
        print(f'{ref:5s} {name:16s} {x:8.3f} {y:8.3f} {math.dist(anchor,choice):6.2f} mm from anchor',flush=True)

    for ref, p in centers.items():
        ring = pcb.PCB_SHAPE(board)
        ring.SetShape(pcb.SHAPE_T_CIRCLE)
        ring.SetStart(vec(p))
        ring.SetEnd(vec((p[0]+1.0,p[1])))
        ring.SetWidth(100000)
        ring.SetLayer(pcb.User_1)
        board.Add(ring)
    text = pcb.PCB_TEXT(board)
    text.SetText('REAR PROBE ACCESS - KEEP APPROACH VOLUME CLEAR')
    text.SetPosition(vec((100,137)))
    text.SetTextSize(vec((1.15,1.15)))
    text.SetTextThickness(160000)
    text.SetLayer(pcb.User_1)
    board.Add(text)
    for z in board.Zones():
        z.UnFill()
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(output),board)
    with (HERE/'probe_access.csv').open('w',newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('reference','net','x_mm','y_mm','side','anchor','anchor_pin','anchor_distance_mm','probe_diameter_mm','added_trace_mm','purpose'))
        writer.writerows(sorted(report))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    apply(args.source,args.output)
