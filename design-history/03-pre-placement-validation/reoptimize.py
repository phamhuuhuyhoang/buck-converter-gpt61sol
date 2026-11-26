#!/usr/bin/env python3
"""Expanded component-anchored screen. Conditional assumptions, no qualification claim."""
from pathlib import Path
import json,csv,itertools,math,importlib.util
R=Path(__file__).resolve().parent
# Load the earlier function without executing its historical sweep/output writers.
s=(R.parent/'02-power-stage-and-control-screen/optimize.py').read_text();ns={'__file__':str(R.parent/'02-power-stage-and-control-screen/optimize.py')};exec(s[:s.index('\nrows=[]')],ns)
CFG=json.loads((R.parent/'02-power-stage-and-control-screen/inputs.json').read_text());ns['CFG']=CFG;A=CFG['screen_assumptions']
# New source data, kept separate from the historical input revision.
mags=[
 {'mpn':'74437625200122','manufacturer':'Wurth Elektronik','L_H':1.2e-6,'DCR_max_25C_ohm':.00021*1.1*(1+.00393*5),'Isat_typ_25C_A_at_30pct_drop':156.9,'Irms_40C_rise_A':85.7,'envelope_mm':[26,22.55,22.55],'source':'https://www.we-online.com/components/products/datasheet/74437625200122.pdf','note':'DCR is 20C +/-10%; converted to 25C. Thermal rating assumes 40mm wide, 1mm copper IEC fixture; not a PCB rating.'},
 {'mpn':'74437625200201','manufacturer':'Wurth Elektronik','L_H':2e-6,'DCR_max_25C_ohm':.00075*1.1*(1+.00393*5),'Isat_typ_25C_A_at_30pct_drop':190.2,'Irms_40C_rise_A':57.3,'envelope_mm':[26,22.55,22.55],'source':'https://www.we-online.com/components/products/datasheet/74437625200201.pdf','note':'Same IEC copper-fixture restriction; package maximum axes require drawing audit.'},
 {'mpn':'AGM2222-192ME','manufacturer':'Coilcraft','L_H':1.9e-6,'DCR_max_25C_ohm':.0008,'Isat_typ_25C_A_at_30pct_drop':110.,'Irms_40C_rise_A':54.,'envelope_mm':[23,23,23],'source':'https://www.coilcraft.com/getmedia/d4f4984d-2507-4e11-ae3d-89829a15fb28/agm2222.pdf','note':'Saturation typical25C; not a hot guarantee. Different footprint/L from Wurth; independent implementation required.'}]
CFG['mosfets']['TI40_18512']={'mpn':'CSD18512Q5B','manufacturer':'Texas Instruments','Vds_V':40,'rds_4v5_max_ohm':.0023,'Qg_4v5_typ_C':37e-9,'Qg_4v5_max_C':48e-9,'Qoss_typ_C':23e-9,'Qoss_test_V':20,'Qrr_typ_C':22e-9,'source':'https://www.ti.com/lit/ds/symlink/csd18512q5b.pdf'}
# Previously missing Infineon data now replaced by vendor values at their stated test conditions.
CFG['mosfets']['IFX40'].update(Qg_4v5_max_C=32e-9*1.3,Qoss_typ_C=73e-9,Qoss_test_V=20,Qrr_typ_C=97e-9)
CFG['mosfets']['IFX40']['charge_note']='4.5V Qg maximum still assumed 1.3x typical; Qrr datasheet design maximum194nC at10A/20V, not a hot32A maximum; 97nC typical used with historical multiplier for comparison.'
CFG['inductors']=mags
(R/'inputs.json').write_text(json.dumps(CFG,indent=2)+'\n')
rows=[]
for n,fs,mag,hs,ls,mh,ml in itertools.product([6,8,10,12,14,16],[125e3,150e3,175e3,200e3,250e3,300e3],mags,['TI60','IFX60'],['TI40','TI40_18512','IFX40','TI60'],[1,2],[1,2,3]):
 vo=6.125;ip=2000/vo/n
 ripple=max(v*(1-v/vin)/(.56*mag['L_H']*.9*fs) for v in [6.125,6.375] for vin in [20.925,24.075])
 peak=ip*1.1+ripple/2;rms=math.hypot(ip*1.1,ripple/math.sqrt(12))
 if peak>mag['Isat_typ_25C_A_at_30pct_drop'] or rms>mag['Irms_40C_rise_A']:continue
 row=dict(phases=n,fs_Hz=fs,inductor=mag['mpn'],L_H=mag['L_H'],HS=hs,LS=ls,parallel_HS=mh,parallel_LS=ml,peak_A=peak,rms_A=rms,magnetic_floor_area_mm2=n*math.prod(mag['envelope_mm'][:2]),common_controller_frequency=fs*.9>=250e3)
 ratios=[]
 for frac,target in [(0.1,.9),(.2,.94),(.5,.96),(1.,.91)]:
  p=frac*2000
  nom=ns['losses'](n,fs,mag,hs,ls,mh,ml,p,22.5,'nominal')
  bound=max((ns['losses'](n,fs,mag,hs,ls,mh,ml,p,vin,'bounding') for vin in [20.925,22.5,24.075]),key=lambda z:z['loss_W'])
  tag=str(int(frac*100));row['eta_nom_'+tag]=nom['eta'];row['eta_bound_'+tag]=bound['eta'];row['loss_bound_'+tag]=bound['loss_W']
  ratios.append(bound['loss_W']/(p*(1/target-1)))
 row['conditional_all_targets_pass']=max(ratios)<=1
 row['rank']=max(ratios)+.003*n*(mh+ml)+.005*n
 rows.append(row)
rows.sort(key=lambda x:x['rank'])
with (R/'results/loss_sweep.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
summary=dict(scope='Historical conditional dynamic/core assumptions retained; no phase shedding credited; no hardware qualification',count=len(rows),conditional_pass_count=sum(x['conditional_all_targets_pass'] for x in rows),best_ranked=rows[:5],best_common=[x for x in rows if x['common_controller_frequency']][:3],best_each_magnetic={m['mpn']:next(x for x in rows if x['inductor']==m['mpn']) for m in mags})
# A lower-bound useful for rejecting infeasible package choices: induction footprint only.
for k in ['best_ranked','best_common']:
 for x in summary[k]:x['required_sink_theta_at_90C_C_per_W']=50/x['loss_bound_100']
(R/'results/loss_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
