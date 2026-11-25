"""Analyze MCP-exported CSVs only; never parse simulator raw files or draw plots."""
from pathlib import Path
import bisect
import csv
import json
import math
import statistics
import sys

ROOT = Path(__file__).resolve().parent


def read(path):
    with Path(path).open() as f:
        r = csv.DictReader(f)
        columns = {k: [] for k in r.fieldnames}
        for row in r:
            for k, value in row.items():
                x = float(value)
                if not math.isfinite(x):
                    raise ValueError(f'Nonfinite {k}')
                columns[k].append(x)
    return columns


def interp(t, y, x):
    j = bisect.bisect_left(t, x)
    if j == 0:
        return y[0]
    if j >= len(t):
        return y[-1]
    return y[j-1]+(y[j]-y[j-1])*(x-t[j-1])/(t[j]-t[j-1])


def settle(t, v, end, band, until):
    a, b = bisect.bisect_left(t,end), bisect.bisect_right(t,until)
    bad = [i for i in range(a,b) if abs(v[i]-6.25)>band]
    if not bad:
        return 0.0
    if bad[-1] == b-1:
        return None
    return (t[bad[-1]+1]-end)*1e6


def analyze_sequence(path):
    d = read(path)
    t, v, load = d['time_s'],d['V(out)'],d['I(Bload)']
    events = []
    for start, stop, power, direction in [(.0032,.0043,1800,1),(.0044,.0055,200,-1),(.0056,.007,2000,1)]:
        a,b=bisect.bisect_left(t,start),bisect.bisect_right(t,stop)
        errors=[abs(load[i]-power/max(v[i],2)) for i in range(a,b)]
        # Actual load ramp ends at the first sustained approach to its CPL target
        # within0.1A, rather than assuming deltaP/6.25 /slew exactly.
        ramp_end=None
        for i in range(a,b):
            if errors[i-a]<.1:
                ramp_end=t[i]
                break
        # LTspice stores single-precision currents. Differencing adjacent
        # femtosecond event samples amplifies quantization into bogus slew.
        # Measure on1us intervals well inside the actual ramp instead.
        slews=[]
        if ramp_end:
            x=start+1e-6
            while x+1e-6 < ramp_end-1e-6:
                slews.append((interp(t,load,x+1e-6)-interp(t,load,x))/1e-6/1e6)
                x+=1e-6
        record={'start_s':start,'target_W':power,'ramp_end_s':ramp_end,
                'V_min':min(v[a:b]),'V_max':max(v[a:b]),
                'dynamic_band_pass':min(v[a:b])>=6.0625 and max(v[a:b])<=6.4375,
                'slew_A_per_us_min':min(slews) if slews else None,
                'slew_A_per_us_max':max(slews) if slews else None,
                'slew_measurement_interval_s':1e-6,
                'slew_screen_pass':bool(slews) and max(abs(x) for x in slews)<=3.502}
        if ramp_end:
            record['settling_us_by_static_reserve_fraction']={
                str(r):settle(t,v,ramp_end,6.25*(.02-r),stop)
                for r in [0,.01,.015,.018]}
            x,y=bisect.bisect_left(t,ramp_end+.0001),b
            record['post100us_min_V']=min(v[x:y]) if x<y else None
            record['post100us_max_V']=max(v[x:y]) if x<y else None
            record['settled_100us_pass']=(x<y and min(v[x:y])>=6.125 and max(v[x:y])<=6.375)
        events.append(record)
    return {'source_csv':str(path),'all_exported_values_finite':True,
            'startup_peak_V':max(v[:bisect.bisect_right(t,.0027)]),
            'events':events}


def analyze_clock(path, vin):
    d=read(path);t=d['time_s'];edges={}
    for k in range(1,7):
        v=d[f'V(sw{k})'];th=vin/2
        edges[k]=[t[i-1]+(th-v[i-1])*(t[i]-t[i-1])/(v[i]-v[i-1])
                  for i in range(1,len(t)) if v[i-1]<th<=v[i]]
    period=statistics.median(b-a for a,b in zip(edges[1],edges[1][1:]))
    phase={}; expected=[0,180,60,240,120,300]
    for k in range(1,7):
        vals=[]
        for e in edges[1][:-1]:
            j=bisect.bisect_left(edges[k],e-1e-10)
            if j<len(edges[k]):
                vals.append(((edges[k][j]-e)/period*360)%360)
        phase[str(k)]=0 if k==1 else statistics.median(vals)
    deviation=max(abs((phase[str(k)]-expected[k-1]+180)%360-180) for k in range(1,7))
    return {'all_exported_values_finite':True,'frequency_Hz':1/period,
            'phase_deg_by_physical_phase':phase,'max_phase_error_deg':deviation,
            'six_phase_5degree_screen_pass':deviation<5}


def analyze_drive(path, vin):
    d=read(path);t=d['time_s'];out={}
    for k in range(1,7):
        if f'V(gh{k})' not in d:
            continue
        sw=d[f'V(sw{k})'];gh=d[f'V(gh{k})'];gl=d[f'V(gl{k})']
        vgs=[a-b for a,b in zip(gh,sw)]
        edges=[t[i] for i in range(1,len(t)) if (sw[i]>=vin/2)!=(sw[i-1]>=vin/2)]
        hs=[];ls=[]
        for i,x in enumerate(t):
            j=bisect.bisect_left(edges,x)
            # Middle half of each SW-high/low interval excludes deadtime,
            # bootstrap refresh and finite gate charging at the transitions.
            if j==0 or j==len(edges) or min(x-edges[j-1],edges[j]-x)<.25*(edges[j]-edges[j-1]):
                continue
            (hs if sw[i]>vin/2 else ls).append(vgs[i] if sw[i]>vin/2 else gl[i])
        out[str(k)]={'HS_Vgs_on_plateau_min_V':min(hs),
                     'LS_Vgs_on_plateau_min_V':min(ls),
                     'HS_Vgs_overall_max_V':max(vgs),
                     'HS_Vgs_overall_min_V':min(vgs),
                     'LS_Vgs_overall_max_V':max(gl),
                     'both_on_plateaus_above_4p5V':min(hs)>=4.5 and min(ls)>=4.5}
    return {'all_exported_values_finite':True,'plateau_definition':'Middle50% of each SW-high/low interval','phases':out,
            'scope':'Linear Cgs / generic diode plateau check, not guaranteed real-MOSFET drive.'}


if __name__=='__main__':
    mode,name,path=sys.argv[1:4]
    result=analyze_sequence(path) if mode=='sequence' else (analyze_drive(path,float(sys.argv[4])) if mode=='drive' else analyze_clock(path,float(sys.argv[4])))
    dest=ROOT/'results'/f'{name}_{mode}_metrics.json'
    dest.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
