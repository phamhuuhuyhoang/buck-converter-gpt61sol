#!/usr/bin/env python3
"""Conditional accuracy improvement and simple input-RLC stability sensitivity."""
import csv,itertools,json,math,cmath
from pathlib import Path
from dataclasses import replace
from control import Case,simulate
R=Path(__file__).resolve().parent
rows=[]
for C,esr,inner,lag,vref,direction in itertools.product([.08,.12],[.0001,.0006],[15e3,40e3],[.5e-6,4e-6],[6.1875,6.3125],['up','down']):
    m,_=simulate(replace(Case(),C=C,esr=esr,inner_Hz=inner,lag_s=lag,vref=vref,vin=20.925,L=1.56e-6),'up' if direction=='up' else 'down',dt=.5e-6,end=.0008)
    rows.append(m)
worst=max(rows,key=lambda x:x['settling_after_model_ramp_s'] if x['settling_after_model_ramp_s'] is not None else 1.)
limited=[]
for direction in ['up','down']:
    m,_=simulate(replace(Case(),C=.12,esr=.0001,inner_Hz=15e3,lag_s=4e-6,vref=6.1875 if direction=='up' else 6.3125,vin=20.925,L=1.56e-6,load_mode='slew_limited_cpl'),direction,dt=.5e-6,end=.0008)
    limited.append(m)
# Ideal source -> cable R,L -> ideal input C and constant-input-power sink.
# Characteristic: L*C*s^2 + (R*C-L*g)*s + (1-R*g), g=Pin/V^2.
# Parameter envelopes are hypothetical, NOT measured 12-inch cable estimates.
source=[]
for vin,res,ind,cap in itertools.product([20.925,22.5,24.075],[.0002,.001,.005],[.25e-6,1e-6,2e-6],[.002,.01,.02]):
    pin=2000/.91;g=pin/vin**2;a=ind*cap;b=res*cap-ind*g;d=1-res*g
    root=cmath.sqrt(b*b-4*a*d);poles=[(-b+root)/(2*a),(-b-root)/(2*a)]
    source.append(dict(Vin_V=vin,loop_R_ohm=res,loop_L_H=ind,Cin_F=cap,Pin_W=pin,negative_incremental_R_ohm=-1/g,
                       required_R_for_positive_damping_ohm=ind*g/cap,max_pole_real_per_s=max(z.real for z in poles),stable=all(z.real<0 for z in poles)))
with (R/'results/source_RLC_sensitivity.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=source[0],lineterminator='\n');w.writeheader();w.writerows(source)
result={'status':'conditional targets only; original +/-1.2% static-allocation corner results remain failures',
 'static_accuracy_fraction':.01,'ideal_CPL_cases':len(rows),'band_failures':sum(not x['transient_band_model_pass'] for x in rows),
 'settling_failures':sum(not x['settling_model_pass'] for x in rows),'worst_settling':worst,'limited_CPL_slow_corners':limited,
 'input_RLC_scope':'hypothetical component ranges, ideal source and ideal input capacitor, fixed input CPL, no PSU loop or capacitor ESR',
 'input_RLC_cases':len(source),'input_RLC_unstable_cases':sum(not x['stable'] for x in source)}
(R/'results/accuracy_source_sensitivity.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
