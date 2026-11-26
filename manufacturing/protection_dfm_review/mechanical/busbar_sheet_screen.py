"""Solve the DC copper sheet model of the prototype rails. Input geometry is mm."""
import json
from pathlib import Path

import numpy as np

RHO_HOT = 2.12e-8
OUTPUT_AMPS = 2000/6.125
INPUT_AMPS = 150
REPORT_PATH = Path(__file__).resolve().with_name('busbar_sheet_results.json')


def dc_sheet(bounds, holes, feeds, sink, thickness, cell):
    x0, y0 = np.min(np.array(bounds)[:,[0,2]], axis=0) - cell
    x1, y1 = np.max(np.array(bounds)[:,[1,3]], axis=0) + cell
    x, y = np.meshgrid(np.arange(x0+cell/2,x1,cell),np.arange(y0+cell/2,y1,cell))
    mask = np.zeros(x.shape,dtype=bool)
    for xa,xb,ya,yb in bounds:
        mask |= (x>=xa)&(x<xb)&(y>=ya)&(y<yb)
    for hx,hy,r in holes:
        mask &= (x-hx)**2+(y-hy)**2>=r*r

    def contact(cx,cy,r):
        return mask&((x-cx)**2+(y-cy)**2<=r*r)

    ground = contact(*sink)
    assert np.any(ground)
    active = mask&~ground
    drive = np.zeros(mask.shape)
    feed_masks = []
    for fx,fy,fr,amps in feeds:
        fm=contact(fx,fy,fr)
        assert np.any(fm) and not np.any(fm&ground)
        drive[fm] = amps / np.count_nonzero(fm)
        feed_masks.append(fm)

    conductance = (thickness*1e-3)/RHO_HOT
    neighbors = [(1,0),(-1,0),(1,1),(-1,1)]
    masks = [np.roll(mask,shift,axis) for shift,axis in neighbors]
    degree = sum(adjacent.astype(int) for adjacent in masks)

    def matvec(potentials):
        v = np.zeros(mask.shape)
        v[active] = potentials
        y = degree*v
        for (shift,axis),adjacent in zip(neighbors,masks):
            y -= np.roll(v,shift,axis)*adjacent
        return y[active]*conductance

    # Conjugate-gradient solve of the grounded sheet conductance matrix.
    solution = np.zeros(np.count_nonzero(active))
    residual = drive[active].copy()
    direction = residual.copy()
    scale = np.dot(residual,residual)
    goal = scale*1e-18
    for iteration in range(6000):
        change = matvec(direction)
        step = scale/np.dot(direction,change)
        solution += step*direction
        residual -= step*change
        next_scale = np.dot(residual,residual)
        if next_scale < goal:
            break
        direction = residual + (next_scale/scale)*direction
        scale = next_scale
    else:
        raise RuntimeError('Copper sheet solver did not converge')

    v = np.zeros(mask.shape)
    v[active] = solution
    power = float(np.sum(v*drive))
    return {
        'copper_loss_w':power,
        'mean_feeds_millivolts': [float(v[fm].mean()*1e3) for fm in feed_masks],
        'pin_count_cells': [int(np.count_nonzero(fm)) for fm in feed_masks],
        'active_grid_cells': int(np.count_nonzero(active)),
        'iterations': iteration+1,
    }


def output_polarity(feet_y,takeoff_y,cell,balance):
    arms = [(182,205,y-7,y+7) for y in feet_y]
    rail = (204,228,feet_y[0]-7,feet_y[1]+7)
    wing = (227,256,takeoff_y-12,takeoff_y+12)
    holes = [(189,y,2.75) for y in feet_y]+[(244,takeoff_y,4.25)]
    feeds=[(189,y,5.5,OUTPUT_AMPS*fraction) for y,fraction in zip(feet_y,balance)]
    return dc_sheet([rail, *arms, wing], holes, feeds, (244,takeoff_y,8),6,cell)


def input_polarity(cell):
    return dc_sheet([(-22,16,-7,7)], [(9,0,2.75),(-12,0,3.3)],
                    [(9,0,5.5,INPUT_AMPS)], (-12,0,5.75),5,cell)


def main():
    report={
        'scope':'Hot DC copper sheets only. Source is uniformly distributed over each collector ring. Output lug ring is equipotential. Joint, spacer and external cable resistance are excluded.',
        'hot_copper_resistivity_ohm_m':RHO_HOT,
        'output_current_a':OUTPUT_AMPS,
        'input_current_a':INPUT_AMPS,
        'runs':[],
    }
    for cell in (1,.5):
        case={'grid_mm':cell,'input_single_rail': input_polarity(cell),'output':{}}
        for name,feet,takeoff in [('positive',(11,129),49),('return',(29,111),91)]:
            case['output'][name]={
                'balanced':output_polarity(feet,takeoff,cell,(.5,.5)),
                'all_current_first':output_polarity(feet,takeoff,cell,(1,0)),
                'all_current_second':output_polarity(feet,takeoff,cell,(0,1)),
            }
        report['runs'].append(case)
    REPORT_PATH.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
