#!/usr/bin/env python3
"""Cross-check numerical fidelity and report open implementation limits."""
from pathlib import Path
from dataclasses import asdict,replace
import contextlib,io,json,math,csv
import numpy as np
import scipy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from control import Case,simulate,loop,linear_metrics
R=Path(__file__).resolve().parent
c=Case();(R/'results/control_baseline.json').write_text(json.dumps(asdict(c),indent=2)+'\n')
x=json.loads((R/'results/control_summary.json').read_text())
rows=list(csv.DictReader((R/'results/transient_corners.csv').open()))
w=max(rows,key=lambda r:float(r['settling_after_model_ramp_s'] or 0))
cw=replace(c,C=float(w['C_F']),esr=float(w['ESR_ohm']),vin=float(w['Vin_V']),vref=float(w['vref_V']),inner_Hz=float(w['inner_Hz']),lag_s=float(w['lag_s']),L=1.56e-6,load_mode=w['load_mode'])
fine,_=simulate(cw,w['direction'],dt=.125e-6,end=.0008)
m,_=simulate(replace(c,load_mode='slew_limited_cpl'),'up',dt=.0625e-6)
with contextlib.redirect_stdout(io.StringIO()):import optimize as opt
accounting=[]
for row in [opt.rows[0],opt.common[0]]:
    mag=next(z for z in opt.CFG['inductors'] if z['mpn']==row['inductor'])
    for power in [200,400,1000,2000]:
        for vin in opt.VS:
            loss=opt.losses(row['phases'],row['fs_Hz'],mag,row['HS'],row['LS'],row['parallel_HS'],row['parallel_LS'],power,vin,'bounding')
            err=abs(loss['loss_W']-sum(loss['terms'].values()))
            assert err<1e-9 and all(z>=0 for z in loss['terms'].values())
            accounting.append(err)
maxI=max(float(r['max_total_inductor_current_A']) for r in rows)
ripple=max(v*(1-v/vin)/(.56*c.L*.9*c.fs) for v in [6.0625,6.4375] for vin in [20.925,24.075])
result={'loss_accounting_cases':len(accounting),'loss_accounting_max_error_W':max(accounting),
 'worst_settling_refined':fine,'limited_CPL_nominal_refined':m,
 'max_total_current_in_corner_grid_A':maxI,'combined_phase_peak_screen_A':1.1*maxI/8+ripple/2,
 'combined_peak_scope':'Combines maximum aggregate current with worst ripple/sharing endpoints; not a simultaneous corner, hot OCP qualification or phase-current simulation.',
 'spice_crosscheck':{'status':'NOT_RUN','connector':'Repository paths rejected: server allows only /Users/hoangpham/Documents/LTspice','local_batch_fallback':'LTspice batch process exited 134 without a simulation log. No numerical SPICE result is claimed.','netlists':'spice/aggregate_up.cir and aggregate_down.cir; averaged surrogates, not device-level simulations'},
 'package_versions':{'numpy':np.__version__,'scipy':scipy.__version__,'matplotlib':matplotlib.__version__}}
if (R/'results/spice_crosscheck.json').exists():
    cross=json.loads((R/'results/spice_crosscheck.json').read_text())
    result['spice_crosscheck']={'status':cross['status'],'details':'spice_crosscheck.json','scope':cross['scope']}
(R/'results/verification.json').write_text(json.dumps(result,indent=2)+'\n')
# Bode from the analytic Python model; not from SPICE data.
f=np.logspace(1,6,1500);w=2*np.pi*f
fig,ax=plt.subplots(2,1,figsize=(8,6),sharex=True)
for label,cc in [('Nominal',c),('Minimum-PM corner',replace(c,C=.08,esr=.0001,inner_Hz=15e3,lag_s=4e-6,vref=6.175)),('Maximum-bandwidth corner',replace(c,C=.08,esr=.0006,inner_Hz=40e3,lag_s=.5e-6,vref=6.175))]:
    t=loop(1j*w,cc,2000);phase=np.unwrap(np.angle(t))*180/np.pi
    # At low frequency the integrator plus CPL RHP pole starts near -270 degrees.
    if phase[0]>0:phase-=360
    ax[0].semilogx(f,20*np.log10(abs(t)),label=label);ax[1].semilogx(f,phase)
ax[0].axhline(0,color='gray',ls=':');ax[1].axhline(-180,color='gray',ls=':')
for a in ax:a.axvline(27000,color='red',ls=':',lw=.8);a.grid(alpha=.25);a.set_xlim(10,1e6)
ax[0].legend(fontsize=8);ax[0].set_ylabel('Loop magnitude (dB)');ax[1].set_ylabel('Phase (degrees)');ax[1].set_xlabel('Frequency (Hz)');ax[0].set_title('Aggregate CPL loop; vertical line = minimum switching frequency / 10')
fig.tight_layout();fig.savefig(R/'plots/control_bode.png',dpi=160);plt.close(fig)
print(json.dumps(result,indent=2))
