#!/usr/bin/env python3
"""Compute metrics from MCP-exported CSV, never parse SPICE raw files or plot them."""
from pathlib import Path
import json,csv,math
R=Path(__file__).resolve().parent
END=.004073142857
VO=6.25

def summarize(path, direction):
 t=[];v=[];i1=[];i2=[];iload=[]
 with path.open() as f:
  for row in csv.DictReader(f):
   vals=[float(row[k]) for k in ['time_s','V(out)','I(L1)','I(L2)']]
   if not all(math.isfinite(x) for x in vals):raise ValueError('Nonfinite exported waveform')
   tt,vv,a,b=vals;t.append(tt);v.append(vv);i1.append(a);i2.append(b)
   if "I(Bload)" in row:iload.append(float(row["I(Bload)"]))
 after=[j for j,tt in enumerate(t) if tt>=END]
 ramp=[j for j,tt in enumerate(t) if .004<=tt<=.005]
 result={'source_csv':path.name,'direction':direction,'exported_samples':len(t),'window_s':[t[0],t[-1]],'all_exported_samples_finite':True,'vmin_V':min(v[j] for j in ramp),'vmax_V':max(v[j] for j in ramp),'phase_peak_A_in_window':max(max(i1),max(i2)),'phase_min_A_in_window':min(min(i1),min(i2)),'settling_us_by_additional_static_reserve':{}}
 # Last out-of-band sample + next adaptive sample; no interpolation across switching ripple.
 for reserve in [0,.01,.012,.015]:
  allowed=VO*(.02-reserve);bad=[j for j in after if abs(v[j]-VO)>allowed]
  if bad:
   last=bad[-1];st=None if last==len(t)-1 else (t[last+1]-END)*1e6
  else:st=0.
  result['settling_us_by_additional_static_reserve'][str(reserve)]={'dynamic_headroom_V':allowed,'settling_us_upper_sample':st,'pass_100us':st is not None and st<=100}
 result['transient_3pct_with_additional_1p5pct_static']=max(abs(result['vmin_V']-VO),abs(result['vmax_V']-VO))<=VO*.015
 # Actual ideal-CPL load slew includes switching ripple; this is a stress deck, not a slew-limited electronic-load model.
 p0,p1=(50,450) if direction=='up' else (450,50)
 def power(tt):return p0+(p1-p0)*min(1,max(0,(tt-.004)/(END-.004)))
 slew=[]
 for j in range(1,len(t)):
  if .004<t[j-1]<t[j]<END:
   slew.append(abs(4*(power(t[j])/v[j]-power(t[j-1])/v[j-1])/(t[j]-t[j-1]))/1e6)
 result['ideal_CPL_target_full_equivalent_max_sampled_slew_A_per_us']=max(slew)
 result['actual_slew_requirement_qualified']=False
 if iload:
  if not all(math.isfinite(x) for x in iload):raise ValueError('Nonfinite load current')
  # Uniform100ns secants avoid differentiating quantized float32 samples across tiny event steps.
  from bisect import bisect_right
  def interp(tt):
   j=min(len(t)-2,max(0,bisect_right(t,tt)-1));return iload[j]+(iload[j+1]-iload[j])*(tt-t[j])/(t[j+1]-t[j])
  grid=[.004+j*1e-7 for j in range(1001)]
  slopes=[abs(4*(interp(y)-interp(x))/(y-x))/1e6 for x,y in zip(grid,grid[1:])]
  result['slew_limited_load_model']={'full_equivalent_derivative_limit_A_per_us':3.5,'tracking_time_constant_s':1e-7,'max100ns_secant_slew_A_per_us':max(slopes),'numerical_secant_screen_pass_3p51':max(slopes)<=3.51,'actual_power_W_at_window_end':iload[-1]*v[-1],'qualification':'Enforced model derivative only; not hardware load verification. Settling referenced conservatively to power-command ramp end.'}
 return result

out={}
for name,job,direction in [('up','sim_1795483709_3444b8ce','up'),('down','sim_1795483869_f4c9e759','down'),('up_stress','sim_1795483959_f9b4811e','up'),('up_slew','sim_1795484054_e0b51c8d','up'),('down_slew','sim_1795484165_0fd221dd','down')]:
 paths=list((R/'results/waveforms').glob(job+'*.csv'))
 if paths:out[name]=summarize(sorted(paths)[-1],direction)
(R/'results/controller_transient_metrics.json').write_text(json.dumps({'scope':'Two-phase ideal-switch vendor-controller diagnostics; finite exported3.8..5ms window. Static reserves are conservative additive sensitivity, not calibrated manufacturer corners. No full2kW qualification. No guaranteed behavior beyond the checked windows.','runs':out},indent=2)+'\n')
print(json.dumps(out,indent=2))
