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


def threshold_excursion(t, values, threshold):
    crossing = t[0] if values[0] > threshold else None
    longest = 0.0
    for t0,t1,v0,v1 in zip(t,t[1:],values,values[1:]):
        if v0<=threshold<v1:
            crossing=t0+(t1-t0)*(threshold-v0)/(v1-v0)
        elif v1<=threshold<v0:
            end=t0+(t1-t0)*(threshold-v0)/(v1-v0)
            longest=max(longest,end-crossing)
            crossing=None
    return max(longest,t[-1]-crossing if crossing is not None else 0.0)


def analyze_startup(path, vin, load_enable):
    d=read(path)
    t=d['time_s']
    if t[0]>0 or t[-1]<load_enable:
        raise ValueError('Startup waveform does not cover rail energization through CPL enable')
    a,b=bisect.bisect_left(t,.00010001),bisect.bisect_right(t,load_enable)
    supply=[-i for i in d['I(Vinput)'][:b]]
    enabled=supply[a:]
    v=d['V(out)'][:b]
    ready=next((i for i in range(b-1,-1,-1) if not 6.125<=v[i]<=6.375),-1)+1
    current_after_run=1e6*threshold_excursion(t[a:b],enabled,150)
    power_after_run=1e6*threshold_excursion(t[a:b],enabled,3000/vin)
    current_with_inrush=1e6*threshold_excursion(t[:b],supply,150)
    power_with_inrush=1e6*threshold_excursion(t[:b],supply,3000/vin)
    later=bisect.bisect_left(t,.0005)
    late_current=supply[later:]
    late_time=t[later:b]
    return {'source_csv':str(path),'cpl_enable_s':load_enable,
            'startup_output_peak_V':max(v),
            'entered_and_stayed_in_settled_band_s':t[ready] if ready<b else None,
            'input_peak_A_after_run':max(enabled),
            'input_reverse_peak_A_after_run':max(0,-min(enabled)),
            'aux_peak_A_after_run':max(-i for i in d['I(Vaux)'][a:b]),
            'input_peak_A_including_rail_energization':max(supply),
            'aux_peak_A_including_rail_energization':max(-i for i in d['I(Vaux)'][:b]),
            'longest_over_150A_us_after_run':current_after_run,
            'longest_over_3kW_us_after_run':power_after_run,
            'longest_over_150A_us_including_rail_energization':current_with_inrush,
            'longest_over_3kW_us_including_rail_energization':power_with_inrush,
            'source_10us_screen_pass_after_run':max(current_after_run,power_after_run)<10,
            'source_10us_screen_pass_including_rail_energization':max(current_with_inrush,power_with_inrush)<10,
            'after_first_0p5ms_until_cpl_enable':{
                'input_peak_A':max(late_current),
                'longest_over_150A_us':1e6*threshold_excursion(late_time,late_current,150),
                'longest_over_3kW_us':1e6*threshold_excursion(late_time,late_current,3000/vin)}}


def analyze_sequence(path, startup_corner=False):
    d = read(path)
    t, v, load = d['time_s'],d['V(out)'],d['I(Bload)']
    events = []
    profile=[(.0056,.007,2000,1)] if startup_corner else [(.0032,.0043,1800,1),(.0044,.0055,200,-1),(.0056,.007,2000,1)]
    for start, stop, power, direction in profile:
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
            'startup_peak_V':max(v[:bisect.bisect_right(t,.0036 if startup_corner else .0027)]),
            'events':events}


def analyze_load_source(path, vin, startup_corner=False):
    d=read(path)
    t=d['time_s']
    draw=[-i for i in d['I(Vinput)']]
    if startup_corner:
        schedule=(.0036,.0056,.007)
    else:
        schedule=(.0027,.0032,.0044,.0056,.007)
    windows=[]
    for start,stop in zip(schedule,schedule[1:]):
        a,b=bisect.bisect_left(t,start),bisect.bisect_right(t,stop)
        axis=t[a:b]
        current=draw[a:b]
        over_current=1e6*threshold_excursion(axis,current,150)
        over_power=1e6*threshold_excursion(axis,current,3000/vin)
        windows.append({'from_s':start,'to_s':stop,'input_peak_A':max(current),
                        'input_reverse_peak_A':max(0,-min(current)),'power_peak_W':max(current)*vin,
                        'longest_over_150A_us':over_current,'longest_over_3kW_us':over_power,
                        'source_10us_screen_pass':max(over_current,over_power)<10})
    over_current=1e6*threshold_excursion(t,draw,150)
    over_power=1e6*threshold_excursion(t,draw,3000/vin)
    return {'source_csv':str(path),'windows':windows,
            'longest_over_150A_us':over_current,'longest_over_3kW_us':over_power,
            'all_load_intervals_source_10us_screen_pass':max(over_current,over_power)<10}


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
    edge_counts={str(k):len(values) for k,values in edges.items()}
    complete_sequence=min(edge_counts.values())>=8 and max(edge_counts.values())-min(edge_counts.values())<=1
    return {'source_csv':str(path),'all_exported_values_finite':True,'frequency_Hz':1/period,
            'rising_edge_count_by_phase':edge_counts,
            'phase_deg_by_physical_phase':phase,'max_phase_error_deg':deviation,
            'six_phase_5degree_screen_pass':complete_sequence and deviation<5 and abs(1/period-125000)<125}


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
    return {'source_csv':str(path),'all_exported_values_finite':True,'plateau_definition':'Middle50% of each SW-high/low interval','phases':out,
            'scope':'Linear Cgs / generic diode plateau check, not guaranteed real-MOSFET drive.'}


def analyze_steady_window(path, start, stop):
    d = read(path)
    t = d['time_s']
    if t[0] > start or t[-1] < stop:
        raise ValueError(f'Capture does not span {start:g} to {stop:g} s')
    if max(abs(x-y) for x,y in zip(t,d['V(simtime)'])) > 2e-9:
        raise ValueError('LTspice time axis disagrees with the explicit simulation-time trace')
    a,b = bisect.bisect_right(t,start),bisect.bisect_left(t,stop)
    axis = [start,*t[a:b],stop]
    def window_stats(signal):
        trace=d[signal]
        values=[interp(t,trace,start),*trace[a:b],interp(t,trace,stop)]
        mean=math.fsum((v0+v1)*(t1-t0)/2 for t0,t1,v0,v1 in zip(axis,axis[1:],values,values[1:]))/(stop-start)
        return {'mean':mean,'min':min(values),'max':max(values)}
    return {signal:window_stats(signal) for signal in ['V(out)','I(Bload)',*(f'I(L{k})' for k in range(1,7))]}


if __name__=='__main__':
    mode,name,path=sys.argv[1:4]
    if mode=='sequence':
        result=analyze_sequence(path,startup_corner=len(sys.argv)>4 and sys.argv[4]=='startup_corner')
    elif mode=='drive':
        result=analyze_drive(path,float(sys.argv[4]))
    elif mode=='clock':
        result=analyze_clock(path,float(sys.argv[4]))
    elif mode=='startup':
        result=analyze_startup(path,float(sys.argv[4]),float(sys.argv[5]))
    elif mode=='load_source':
        result=analyze_load_source(path,float(sys.argv[4]),len(sys.argv)>5 and sys.argv[5]=='startup_corner')
    elif mode=='steady':
        early=analyze_steady_window(path,.004,.0048)
        late=analyze_steady_window(sys.argv[4],.0132,.014)
        drift={signal:late[signal]['mean']-early[signal]['mean'] for signal in early}
        result={'source_csv':str(path),'late_source_csv':sys.argv[4],
                'early_100_cycles':early,'late_100_cycles':late,'late_minus_early_mean':drift,
                'voltage_mean_drift_below_1mV':abs(drift['V(out)'])<.001,
                'phase_mean_drift_below_0p5A':all(abs(drift[f'I(L{k})'])<.5 for k in range(1,7))}
    else:
        raise ValueError(f'Unknown analysis: {mode}')
    dest=ROOT/'results'/f'{name}_{mode}_metrics.json'
    dest.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
