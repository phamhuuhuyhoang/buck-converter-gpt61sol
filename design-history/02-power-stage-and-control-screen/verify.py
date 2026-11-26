#!/usr/bin/env python3
"""Reproducible aggregate-model corner checks; not controller or hardware qualification."""
from pathlib import Path
from dataclasses import asdict,replace
import csv,itertools,json,math
import numpy as np
from control import Case,simulate,linear_metrics,closed_A,output
R=Path(__file__).resolve().parent

def run():
    c=Case(L=1.3e-6)
    linear=[]
    for C,esr,inner,lag,vref,p in itertools.product([.08,.1,.12],[.0001,.00025,.0006],[15e3,25e3,40e3],[.5e-6,2e-6,4e-6],[6.175,6.25,6.325],[200,1800,2000]):
        case=replace(c,C=C,esr=esr,inner_Hz=inner,lag_s=lag,vref=vref)
        m=linear_metrics(case,p);linear.append(dict(C_F=C,ESR_ohm=esr,inner_Hz=inner,lag_s=lag,vref_V=vref,power_W=p,stable=m['stable_linear_poles'],max_pole_real_per_s=m['max_closed_loop_pole_real_per_s'],PM_deg=m['minimum_descending_PM_deg'],max_crossover_Hz=max(x['Hz'] for x in m['unity_crossings'])))
    corners=[];worst=None;worst_wave=None
    for C,esr,inner,lag,vref,mode,direction in itertools.product([.08,.12],[.0001,.0006],[15e3,40e3],[.5e-6,4e-6],[6.175,6.325],['ideal_cpl','slew_limited_cpl'],['up','down']):
        case=replace(c,C=C,esr=esr,inner_Hz=inner,lag_s=lag,vref=vref,vin=20.925,L=1.56e-6,load_mode=mode)
        m,wave=simulate(case,direction,dt=.5e-6,end=.0008)
        corners.append(m)
        if worst is None or m['total_peak_error_with_reserve_V']>worst['total_peak_error_with_reserve_V']:
            worst=m;worst_wave=wave;worst_case=case
    nominal=[];waves={}
    for mode,direction in itertools.product(['ideal_cpl','slew_limited_cpl'],['up','down']):
        m,wave=simulate(replace(c,load_mode=mode),direction,save=True);nominal.append(m);waves[mode+'_'+direction]=wave
    # Time-step refinement at the largest voltage-error corner.
    fine,_=simulate(worst_case,worst['direction'],dt=.125e-6,end=.0008)
    conv={'coarse_step_s':.5e-6,'fine_step_s':.125e-6,'peak_error_difference_V':abs(fine['total_peak_error_with_reserve_V']-worst['total_peak_error_with_reserve_V']), 'fine_result':fine}
    # Exact state matrix vs direct numerical differentiation of unsaturated nonlinear equations.
    def f(y):
        I,vc,z,q,x,h=y;v=output(c,I,vc,1800);e=c.vref-v;r=c.feedback_lead_pole_ratio
        el=r*e+(1-r)*x
        return np.array([2*np.pi*c.inner_Hz*(q-I),(I-1800/v)/c.C,c.Ki*el,(h-q)/c.lag_s,2*np.pi*c.feedback_lead_zero_Hz*r*(e-x),2*np.pi*c.compensator_pole_Hz*(z+c.Kp*el-h)])
    y=np.array([1800/c.vref,c.vref,1800/c.vref,1800/c.vref,0.,1800/c.vref]);J=np.zeros((6,6))
    for k in range(6):
        h=1e-5;d=np.zeros(6);d[k]=h;J[:,k]=(f(y+d)-f(y-d))/(2*h)
    A=closed_A(c,1800);jacerr=float(np.max(abs(J-A)/np.maximum(1,abs(A))))
    pi=replace(c,Kp=2200,Ki=60e6,C=.04,feedback_lead_zero_Hz=0,compensator_pole_Hz=0)
    comparison={'PI_only_nominal':linear_metrics(pi,1800),'PI_only_low_ESR_slow_actuator':linear_metrics(replace(pi,C=.032,esr=.0001,inner_Hz=15e3,lag_s=4e-6),2000)}
    for name,rows in [('linear_corners',linear),('transient_corners',corners)]:
        with (R/'results'/f'{name}.csv').open('w',newline='') as fobj:
            w=csv.DictWriter(fobj,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
    summary={'model_scope':'aggregate current-loop surrogate, PI plus feedback lead; ideal stiff input; operating band only',
      'case':asdict(c),'linear_corner_count':len(linear),'linear_unstable_count':sum(not r['stable'] for r in linear),
      'maximum_crossover_corner':max(linear,key=lambda r:r['max_crossover_Hz']),
      'minimum_PM_corner':min(linear,key=lambda r:r['PM_deg']),'least_damped_corner':max(linear,key=lambda r:r['max_pole_real_per_s']),
      'transient_corner_count':len(corners),'transient_band_failures':sum(not r['transient_band_model_pass'] for r in corners),
      'settling_failures':sum(not r['settling_model_pass'] for r in corners),'maximum_settling_s':max((r['settling_after_model_ramp_s'] or 0) for r in corners),
      'worst_voltage_corner':worst,'nominal_transients':nominal,'nominal_linear':linear_metrics(c,1800,True),
      'time_step_convergence':conv,'jacobian_max_scaled_error':jacerr,'PI_iteration':comparison,
      'current_command_saturated_corner_count':sum(r['current_command_saturated'] for r in corners),
      'duty_saturated_corner_count':sum(r['duty_saturated'] for r in corners)}
    (R/'results/control_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(2,1,figsize=(9,7),sharex=True)
    for key,(t,v,I,il,p) in waves.items():
        axs[0].plot((t-.0002)*1e6,v,label=key.replace('_',' '),lw=1.4)
    t,v,I,il,p=worst_wave;axs[0].plot((t-.0002)*1e6,v,'k--',label='largest-error corner',lw=1.2)
    for limit in [6.0625,6.4375]:axs[0].axhline(limit,color='r',ls=':',lw=.8)
    for limit in [6.125,6.375]:axs[0].axhline(limit,color='gray',ls=':',lw=.8)
    axs[0].set_ylabel('Output voltage (V)');axs[0].legend(fontsize=8,ncol=2);axs[0].set_title('Aggregate averaged model; switching ripple excluded (15 mV reserved)')
    t,v,I,il,p=waves['ideal_cpl_up'];axs[1].plot((t-.0002)*1e6,I,label='Inductor current');axs[1].plot((t-.0002)*1e6,il,label='CPL current')
    axs[1].set_ylabel('Aggregate current (A)');axs[1].set_xlabel('Time from ramp start (µs)');axs[1].legend();axs[1].set_xlim(-50,400)
    for ax in axs:ax.grid(alpha=.2)
    fig.tight_layout();fig.savefig(R/'plots/control_transients.png',dpi=160);plt.close(fig)
    assert jacerr<1e-5
    assert conv['peak_error_difference_V']<.001
    print(json.dumps({k:summary[k] for k in ['linear_corner_count','linear_unstable_count','minimum_PM_corner','transient_corner_count','transient_band_failures','settling_failures','maximum_settling_s','worst_voltage_corner','jacobian_max_scaled_error','duty_saturated_corner_count']},indent=2))
if __name__=='__main__':run()
