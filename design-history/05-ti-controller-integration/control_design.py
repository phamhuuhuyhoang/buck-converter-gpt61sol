"""TI-gain-anchored averaged screen; inner loop/delay assumptions are unqualified."""
from pathlib import Path
import itertools,json,math
import numpy as np
from scipy import signal
R=Path(__file__).resolve().parent
f=np.geomspace(10,62500,1800);s=2j*np.pi*f

def loop(rc,cc,cf,cff,C,esr,power,gm,gain,rs,fi,delay):
 g=power/6.25**2;Z=(1+s*C*esr)/(s*C*(1-g*esr)-g)
 zc=(rc+1/(s*cc))/(1+s*cf*(rc+1/(s*cc)))
 beta=.096*(1+s*(9417+100)*cff)/(1+s*(9417*1000/(9417+1000)+100)*cff)
 return gm*beta*6/(gain*rs)*zc*Z/(1+s/(2*np.pi*fi))*np.exp(-s*delay)

def metrics(z):
 db=20*np.log10(abs(z));phase=np.unwrap(np.angle(z))*180/np.pi
 if phase[0]>0:phase-=360
 crossings=np.where((db[:-1]>=0)&(db[1:]<0))[0]
 if len(crossings)!=1:return -999,0
 j=crossings[0];a=db[j]/(db[j]-db[j+1]);fc=math.exp(math.log(f[j])*(1-a)+math.log(f[j+1])*a)
 pm=180+phase[j]*(1-a)+phase[j+1]*a
 return float(pm),fc
# gm min1020uS from vendor; max1380uS is a screening assumption.
corners=list(itertools.product([.08,.12],[100e-6,600e-6],[200,2000],[.00102,.00138],[11.25,12.6],[.0006*.97,.0006*1.03],[12500,25000],[2e-6,6e-6]))
rows=[]
for rc,cc,cf,cff in itertools.product([100,470,1000],[100e-12,220e-12,470e-12,1e-9],[6.8e-9,8.2e-9,10e-9,12e-9,15e-9],[47e-9,100e-9,220e-9]):
 ms=[metrics(loop(rc,cc,cf,cff,*c))for c in corners];pm=min(x[0]for x in ms);fcmax=max(x[1]for x in ms);fcmin=min(x[1]for x in ms)
 rows.append({'Rcomp_ohm':rc,'Ccomp_F':cc,'Chf_F':cf,'Cfeedforward_F':cff,'minimum_PM_deg':pm,'fc_min_Hz':fcmin,'fc_max_Hz':fcmax,'conditional_screen_pass':pm>=45 and fcmax<=11250 and fcmin>=2500,'rank':(pm>=45 and fcmax<=11250 and fcmin>=2500)*100000+min(pm,65)*20+fcmin/10})
rows.sort(key=lambda x:x['rank'],reverse=True)
(R/'results/compensation_screen.json').write_text(json.dumps({'scope':'Gain anchored to TI; first-order inner12.5/25kHz,2/6us delay,gm upper bound are assumptions. No vendor switching-model or sampled-data stability proof. No actual R/C tolerances or reference/static uncertainty incorporated here.','corner_count':len(corners),'pass_count':sum(x['conditional_screen_pass']for x in rows),'top':rows[:8]},indent=2)+'\n')
print(json.dumps(rows[:3],indent=2))
