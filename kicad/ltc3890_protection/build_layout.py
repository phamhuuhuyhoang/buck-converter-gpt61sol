"""Overlay the protection ECO on the routed LTC3890 board at a new path."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as pcb

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1] / 'design-history/kicad/ltc3890_review'
LIB=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
NAME='buck_integrated'


def point(x,y):
    return pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))


def rectangle(box):
    return tuple(pcb.ToMM(v) for v in (box.GetX(),box.GetY(),box.GetRight(),box.GetBottom()))


def courtyard(fp):
    fp.BuildCourtyardCaches()
    layer=pcb.B_CrtYd if fp.IsFlipped() else pcb.F_CrtYd
    poly=fp.GetCourtyard(layer)
    return rectangle(poly.BBox() if poly.OutlineCount() else fp.GetBoundingBox(False,False))


def overlaps(a,b,gap):
    return a[0]<b[2]+gap and a[2]>b[0]-gap and a[1]<b[3]+gap and a[3]>b[1]-gap


def legalize(board, targets, report):
    footprints={f.GetReference():f for f in board.GetFootprints()}
    fixed={False:[],True:[]}
    for ref,fp in footprints.items():
        if ref not in targets:
            fixed[fp.IsFlipped()].append(courtyard(fp))
            for pad in fp.Pads():
                if pad.GetDrillSize().x:
                    fixed[not fp.IsFlipped()].append(rectangle(pad.GetBoundingBox()))
    vias=[rectangle(t.GetBoundingBox()) for t in board.GetTracks() if isinstance(t,pcb.PCB_VIA)]
    ordered=sorted(targets,key=lambda r: tuple(courtyard(footprints[r])[j+2]-courtyard(footprints[r])[j] for j in (0,1)),reverse=True)
    shifts=sorted(((i/4,j/4) for i in range(-34,35) for j in range(-34,35)),key=lambda p:p[0]*p[0]+p[1]*p[1])
    actual={}
    for ref in ordered:
        fp=footprints[ref]
        x,y,angle,back=targets[ref]
        bounds=courtyard(fp)
        pads=[rectangle(p.GetBoundingBox()) for p in fp.Pads() if p.GetNumber()]
        obstacles=[b for b in fixed[back] if overlaps(bounds,b,9)]
        nearby_vias=[b for b in vias if overlaps(bounds,b,9)]
        choices=[]
        for dx,dy in shifts:
            box=(bounds[0]+dx,bounds[1]+dy,bounds[2]+dx,bounds[3]+dy)
            if not (1<box[0]<box[2]<199 and 1<box[1]<box[3]<139) or any(overlaps(box,b,.22) for b in obstacles):
                continue
            hits=0
            for u in nearby_vias:
                if overlaps(box,u,.15):
                    hits+=sum(overlaps((v[0]+dx,v[1]+dy,v[2]+dx,v[3]+dy),u,.17) for v in pads)
            score=dx*dx+dy*dy+hits*4
            choices.append((score,dx,dy,box))
            if not hits:
                break
        if not choices:
            raise ValueError(f'No local legal placement for {ref}')
        _,dx,dy,box=min(choices)
        fp.SetPosition(point(x+dx,y+dy))
        fp.Reference().SetPosition(point(x+dx,y+dy-1.4))
        fixed[back].append(box)
        actual[ref]=[x+dx,y+dy,angle,back]
    report.write_text(json.dumps(actual,indent=2)+'\n')


def build(output):
    board=pcb.LoadBoard(str(BASE/f'{NAME}.kicad_pcb'))
    doc=ET.parse(HERE/f'{NAME}.net')
    components={c.attrib['ref']:c for c in doc.findall('./components/comp')}
    desired={(q.attrib['ref'],q.attrib['pin']):net.attrib['name']
             for net in doc.findall('./nets/net') for q in net.findall('node')}
    nets={n.GetNetname():n for n in board.GetNetInfo().NetsByNetcode().values() if n.GetNetname()}
    old={fp.GetReference():fp for fp in board.GetFootprints()}
    placed=json.loads((HERE/'placement.json').read_text())
    root=ET.parse(HERE/f'{NAME}.net').find('./design/sheet[@number="1"]').get('tstamps')
    if root=='/':
        from build_schematic import ROOT
        root='/'+ROOT
    for name in sorted(set(desired.values())-nets.keys()):
        nets[name]=pcb.NETINFO_ITEM(board,name)
        board.Add(nets[name])

    board.BuildConnectivity()
    cn=board.GetConnectivity()
    drop=set()
    for ref,fp in old.items():
        if ref.startswith('MH'):
            continue
        for pad in fp.Pads():
            if ref in placed or desired.get((ref,pad.GetNumber()))!=pad.GetNetname():
                drop.update(t.m_Uuid.AsString() for t in cn.GetConnectedTracks(pad) if t.GetNetCode()==pad.GetNetCode())
    retired=set(nets)-set(desired.values())
    for t in list(board.GetTracks()):
        if t.m_Uuid.AsString() in drop or t.GetNetname() in retired:
            board.Delete(t)
    for ref,fp in old.items():
        if ref not in components and not ref.startswith('MH'):
            board.Delete(fp)

    for ref,c in components.items():
        label=c.findtext('footprint')
        f=old.get(ref)
        if f is None or f.GetFPIDAsString()!=label:
            lib,name=label.split(':')
            f=pcb.FootprintLoad(str(HERE/'Review.pretty' if lib=='Review' else LIB/(lib+'.pretty')),name)
            if f is None:
                raise ValueError(label)
            board.Add(f)
            f.SetFPID(pcb.LIB_ID(lib,name))
            f.SetReference(ref)
            f.Reference().SetTextSize(point(.85,.85))
            f.Reference().SetTextThickness(pcb.FromMM(.12))
            f.Value().SetVisible(False)
            if ref in old:
                board.Delete(old[ref])
            assert ref in placed,ref
        if ref in placed:
            x,y,angle,back=placed[ref]
            origin=point(x,y)
            f.SetPosition(origin)
            if f.IsFlipped()!=back:
                f.Flip(origin,pcb.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetOrientationDegrees(angle)
            f.Reference().SetLayer(pcb.B_Fab if back else pcb.F_Fab)
            f.Reference().SetPosition(point(x,y-1.4))
        f.SetValue(c.findtext('value'))
        f.SetPath(pcb.KIID_PATH(root+c.find('sheetpath').get('tstamps')+c.findtext('tstamps')))
        for key in ('MPN','Manufacturer','Qualification'):
            x=c.find(f'./fields/field[@name="{key}"]')
            if x is not None:
                f.SetField(key,x.text or '')
                f.GetField(key).SetVisible(False)
        for a in f.Pads():
            if a.GetNumber():
                a.SetNet(nets[desired[(ref,a.GetNumber())]])
    for g in board.GetDrawings():
        if isinstance(g,pcb.PCB_TEXT) and 'JAUX' in g.GetText():
            g.SetText('VIN-DERIVED BIAS')
    legalize(board,placed,output.with_suffix(".placements.json"))
    for z in board.Zones():
        z.UnFill()
    board.BuildConnectivity()
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(output),board)
    print(len(components),'electrical footprints in ECO placement')


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('output',type=Path)
    cmd=cli.parse_args()
    if cmd.output.exists():
        cli.error('Choose a new path for the ECO placement seed')
    build(cmd.output)
