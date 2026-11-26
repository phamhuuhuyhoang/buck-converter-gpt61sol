#!/usr/bin/env python3
"""Continuous-state, 1-second-spaced alternating ramps; stiff solver checks plateau recovery."""
import json,math
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
from control import Case,make_rhs,output,simulate
R=Path(__file__).resolve().parent

def run():
    rows=[];c=Case();tr=1600/21.875e6
    for mode in ['ideal_cpl','slew_limited_cpl']:
        cc=replace(c,load_mode=mode);limited=mode=='slew_limited_cpl'
        def profile(t):
            if t<.0002:return 200.
            if t<.0002+tr:return 200+21.875e6*(t-.0002)
            if t<1.0002:return 1800.
            if t<1.0002+tr:return 1800-21.875e6*(t-1.0002)
            if t<2.0002:return 200.
            return min(1800.,200+21.875e6*(t-2.0002))
        rhs,ix=make_rhs(cc,profile)
        state=np.array([32.,6.25,32.,32.,0.,32.]+([32.] if limited else []));samples=[];nfev=0
        breaks=[0,.0002,.0002+tr,.002,1.0002,1.0002+tr,1.002,2.0002,2.0002+tr,2.002]
        for a,b in zip(breaks,breaks[1:]):
            near=b-a<.01
            sol=solve_ivp(rhs,[a,b],state,method='Radau',rtol=2e-8,atol=2e-9,max_step=2e-6 if near else .05,dense_output=True)
            if not sol.success:raise RuntimeError(sol.message)
            tt=np.linspace(a,b,1000 if near else 50);yy=sol.sol(tt).T
            vv=np.array([output(cc,y[0],y[1],profile(float(t)),y[ix] if limited else None) for t,y in zip(tt,yy)])
            samples.extend(zip(tt,vv));state=sol.y[:,-1];nfev+=sol.nfev
        arr=np.array(samples)
        # Compare independently integrated Radau first-ramp samples to RK45 baseline.
        _,(t0,v0,*_)=simulate(cc,'up',dt=.125e-6,end=.001)
        use=(arr[:,0]>=.0002)&(arr[:,0]<=.001)
        difference=float(max(abs(arr[use,1]-np.interp(arr[use,0],t0,v0))))
        row={'mode':mode,'duration_s':2.002,'solver':'Radau','ramp_starts_s':[.0002,1.0002,2.0002],
             'min_V':float(arr[:,1].min()),'max_V':float(arr[:,1].max()),'final_V':float(arr[-1,1]),
             'Radau_RK45_max_V_difference':difference,'function_evaluations':nfev}
        assert difference<.001
        assert abs(row['final_V']-6.25)<.001
        rows.append(row)
    (R/'results/cycle_summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows,indent=2))
if __name__=='__main__':run()
