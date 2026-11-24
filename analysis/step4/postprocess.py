from pathlib import Path
import json,csv,math,statistics,bisect
R=Path(__file__).resolve().parent
p=sorted((R/'results/waveforms').glob('*.csv'))[-1]
with p.open()as f:rows=list(csv.DictReader(f))
t=[float(r['time_s']) for r in rows];v=[float(r['V(out)'])for r in rows];load=[float(r['I(Bload)'])for r in rows]
assert all(all(math.isfinite(float(x))for x in r.values())for r in rows)
end=.004073142857
post=[i for i,x in enumerate(t)if x>=end]
settle={}
for static in [.01,.015,.018]:
 allowed=6.25*(.02-static);bad=[i for i in post if abs(v[i]-6.25)>allowed];last=bad[-1]if bad else None
 settle[str(static)]=None if last==len(t)-1 else 0 if last is None else (t[last+1]-end)*1e6
p=sorted((R/'results/clock_waveforms').glob('*.csv'))[-1]
with p.open()as f:clock=list(csv.DictReader(f))
edges={}
for k in range(1,7):
 tt=[float(r['time_s'])for r in clock];vv=[float(r[f'V(sw{k})'])for r in clock]
 edges[k]=[tt[j-1]+(11.25-vv[j-1])*(tt[j]-tt[j-1])/(vv[j]-vv[j-1])for j in range(1,len(tt))if vv[j-1]<11.25<=vv[j]]
period=statistics.mean(b-a for a,b in zip(edges[1],edges[1][1:]));phase={}
for k in range(1,7):
 ds=[]
 for e in edges[1][:-1]:
  j=bisect.bisect_left(edges[k],e-1e-10)
  if j<len(edges[k]):ds.append(((edges[k][j]-e)/period*360)%360)
 phase[str(k)]=statistics.median(ds)
# Phase1roundoff near360 is the same zero-degree reference.
phase['1']=0
out={'finite_export_window':True,'window_s':[t[0],t[-1]],'output_min_V':min(v[i]for i,x in enumerate(t)if x>=.004),'output_max_V':max(v[i]for i,x in enumerate(t)if x>=.004),'settling_us_by_additional_static_fraction':settle,'switch_frequency_Hz':1/period,'measured_switch_phases_deg':phase,'scope':'Nominal ideal-switch functional macro only. ADI bias-current screen fails; does not qualify physical drive or TI implementation.'}
(R/'results/six_phase_metrics.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
