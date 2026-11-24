"""Nonlinear aggregate TI-gain proxy; no vendor-controller or transistor qualification."""
from pathlib import Path
import json,itertools
import numpy as np
from scipy.integrate import solve_ivp
R=Path(__file__).resolve().parent;rows=[]
# 32 component/gain/actuator combinations, both directions; full controller sweeps remain open.
corners=list(itertools.product([.08,.19],[100e-6,600e-6],[.00102,.00138],[12500,25000],[2e-6,6e-6]))
for C,esr,gm,fi,delay in corners:
 for P0,P1 in [(200,1800),(1800,200)]:
  K=6/(12*.0006);rc=15000;cc=22e-9;cf=470e-12;I0=P0/6.25
  def rhs(t,x):
   lag,cur,comp,z,vc,iload=x;v=vc+esr*(cur-iload);p=P0+(P1-P0)*np.clip((t-.0002)/.000073142857,0,1)
   dload=np.clip((p/max(v,.5)-iload)/1e-7,-3.5e6,3.5e6)
   tgt=np.clip(K*comp,-60,720)
   return [(tgt-lag)/delay,2*np.pi*fi*(lag-cur),(gm*(.6-.096*v)-(comp-z)/rc)/cf,(comp-z)/(rc*cc),(cur-iload)/C,dload]
  ts=np.arange(0,.0012000001,1e-6);sol=solve_ivp(rhs,[0,.0012],[I0,I0,I0/K,I0/K,6.25,I0],method='LSODA',t_eval=ts,rtol=1e-7,atol=1e-8,max_step=2e-6)
  assert sol.success and np.isfinite(sol.y).all()
  v=sol.y[4]+esr*(sol.y[1]-sol.y[5]);start=ts>=.0002;end=.000273142857;bad=np.where((ts>=end)&(np.abs(v-6.25)>.03125))[0];settle=0 if not len(bad)else None if bad[-1]==len(ts)-1 else max(0,(ts[bad[-1]+1]-end)*1e6)
  actual_power=v*sol.y[5];pending=np.where((ts>=end)&(np.abs(actual_power-P1)>.001*P1))[0]
  actual_end=end if not len(pending)else None if pending[-1]==len(ts)-1 else float(ts[pending[-1]+1])
  actual_settle=None if actual_end is None or settle is None else max(0.,settle-(actual_end-end)*1e6)
  rows.append({'actual_endpoint_definition':'Power remains within0.1% of target after commanded ramp; sampled proxy only','actual_endpoint_s':actual_end,'settling_us_after_actual_endpoint_with1p5pct_reserve':actual_settle,'C_F':C,'ESR_ohm':esr,'gm_A_per_V':gm,'inner_Hz':fi,'lag_s':delay,'direction':'up'if P1>P0 else'down','vmin_V':float(min(v[start])),'vmax_V':float(max(v[start])),'settling_us_with1p5pct_reserve':settle,'pass100us':bool(settle is not None and settle<=100),'transient3pct_with1p5pct_reserve':bool(np.max(np.abs(v[start]-6.25))<=.09375)})
(R/'results/bank_transient_screen.json').write_text(json.dumps({'scope':'Aggregate affine current-programming proxy with assumed inner pole/lag,normalized control voltage,ideal output bank,nominal Rsense/Gcs,100ns CPL tracker,3.5A/us limiter. No actual TI startup,clamp,oscillator/phase,source or switching behavior. Settling_us_with1p5pct_reserve uses commanded ramp end; additional field uses sampled0.1% actual-power endpoint. Isolated1.2ms events, not1s repetition qualification. Sampling1us; bounds not guaranteed between samples.','count':len(rows),'settling_failures':sum(not x['pass100us']for x in rows),'voltage_failures':sum(not x['transient3pct_with1p5pct_reserve']for x in rows),'rows':rows},indent=2)+'\n')
print('Proxy cases',len(rows),'settling failures',sum(not x['pass100us']for x in rows),'voltage failures',sum(not x['transient3pct_with1p5pct_reserve']for x in rows))
