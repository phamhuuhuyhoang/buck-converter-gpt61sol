#!/usr/bin/env python3
"""Datasheet-anchored loss/phase screen; model assumptions remain explicit in inputs.json."""
from pathlib import Path
import csv,itertools,json,math
R=Path(__file__).resolve().parent;REQ=json.loads((R.parents[1]/'docs/requirements.json').read_text());CFG=json.loads((R/'inputs.json').read_text())
A=CFG['screen_assumptions'];VOUT=REQ['output_nominal_V'];PO=REQ['output_maximum_W'];VS=REQ['input_V'];TARGETS={float(k):v for k,v in REQ['efficiency_targets'].items()}

def losses(n,fs,mag,hskey,lskey,mh,ml,power,vin,temp_case):
    k=A[temp_case];H=CFG['mosfets'][hskey];L=CFG['mosfets'][lskey]
    vo=VOUT*(1-REQ['output_tolerance_fraction']);i=power/vo;ip=i/n;d=vo/vin
    lmin=mag['L_H']*A['L_min_fraction'];f=fs*(1+A['fs_tolerance_fraction'])
    ripple=vo*(1-d)/(lmin*f)
    i2=ip*ip*(1+A['phase_current_imbalance']**2)+ripple*ripple/12
    rds=k['rds_hot_multiplier'];hotcu=1+.00393*(k['device_C']-25)
    qgH=H['Qg_4v5_max_C'] or 1.3*H['Qg_4v5_typ_C'];qgL=L['Qg_4v5_max_C'] or 1.3*L['Qg_4v5_typ_C']
    # Gate charge is specified at 4.5V; 1.2 is an assumed bound to use it at a 5V bias.
    gate=n*(mh*qgH+ml*qgL)*1.2*5*f/A['aux_efficiency']
    # No unqualified recovery advantage from reducing load current is credited.
    qrr=(L.get('Qrr_typ_C') or A['missing_Qrr_assumption_C'][lskey])*k['Qrr_multiplier']
    qossH=H.get('Qoss_typ_C') or A['missing_Qoss_assumption_C'][hskey]
    qossL=L.get('Qoss_typ_C') or A['missing_Qoss_assumption_C'][lskey]
    # Charge-vs-voltage and commutation allocation are approximations. See warnings.
    qossH*=max(1.,vin/H.get('Qoss_test_V',vin));qossL*=max(1.,vin/L.get('Qoss_test_V',vin))
    terms={
      'fet_conduction_W':n*i2*(d*H['rds_4v5_max_ohm']*rds/mh+(1-d)*L['rds_4v5_max_ohm']*rds/ml),
      'switching_overlap_W':.5*vin*i*k['HS_overlap_s_for_one_device']*(1+.5*(mh-1))*f,
      'gate_drive_and_bias_conversion_W':gate,
      'reverse_recovery_W':n*ml*qrr*vin*f,
      'Coss_screen_W':n*k['Qoss_energy_factor']*vin*(mh*qossH+ml*qossL)*f,
      'inductor_copper_W':n*i2*mag['DCR_max_25C_ohm']*hotcu,
      'sense_shunts_W':n*i2*A['sense_shunt_ohm'],
      # Core-loss scaling is a sensitivity surrogate, not a manufacturer loss fit.
      'core_loss_screen_W':n*k['core_W_per_phase_at_1uH_250k']*(fs/250e3)**1.3*(1e-6/mag['L_H'])**.7,
      'output_distribution_W':i*i*A['output_distribution_ohm'],
      'controller_auxiliary_W':math.ceil(n/2)*A['controller_overhead_W_per_dual']+A['supervisor_bias_overhead_W'],
      'capacitor_screen_W':k['capacitor_loss_W']}
    subtotal=sum(terms.values());terms['input_distribution_W']=((power+subtotal)/vin)**2*A['input_distribution_ohm']
    total=sum(terms.values());return {'loss_W':total,'eta':power/(power+total),'terms':terms}

rows=[]
for n,fs,mag,hs,ls,mh,ml in itertools.product([6,8,10,12],[150e3,200e3,250e3,300e3,400e3],CFG['inductors'],['TI60','IFX60'],['TI60','IFX60','TI40','IFX40'],[1,2],[1,2,3]):
    lmin=mag['L_H']*A['L_min_fraction'];vo=VOUT*(1-REQ['output_tolerance_fraction']);ip=PO/vo/n
    ripple=max(v*(1-v/vin)/(lmin*fs*(1-A['fs_tolerance_fraction'])) for v in [VOUT*.98,VOUT*1.02] for vin in VS)
    peak=ip*(1+A['phase_current_imbalance'])+ripple/2;rms=math.hypot(ip*(1+A['phase_current_imbalance']),ripple/math.sqrt(12))
    # Typical-at-25C screening only; do not rename this as component qualification.
    magnetic_screen=peak<=mag['Isat_typ_25C_A_at_30pct_drop'] and rms<=mag['Irms_40C_rise_A']
    if not magnetic_screen:continue
    record={'phases':n,'fs_Hz':fs,'L_H':mag['L_H'],'inductor':mag['mpn'],'HS':hs,'LS':ls,'parallel_HS':mh,'parallel_LS':ml,
      'FET_count':n*(mh+ml),'worst_normal_peak_A':peak,'worst_normal_rms_A':rms,
      'typical_25C_magnetic_screen':magnetic_screen,'both_controller_frequency_ranges':all(fs*(1-A['fs_tolerance_fraction'])>=v['fs_min_Hz'] and fs*(1+A['fs_tolerance_fraction'])<=v['fs_max_Hz'] for v in CFG['controller_variants'].values()),
      'needs_40V_voltage_envelope':CFG['mosfets'][ls]['Vds_V']==40}
    ratios=[];nom=[];bound=[]
    for frac,target in TARGETS.items():
        worst=max((losses(n,fs,mag,hs,ls,mh,ml,frac*PO,vin,'bounding') for vin in VS),key=lambda x:x['loss_W'])
        typical=losses(n,fs,mag,hs,ls,mh,ml,frac*PO,VS[1],'nominal')
        tag=str(int(frac*100));record['eta_nominal_'+tag]=typical['eta'];record['eta_bound_'+tag]=worst['eta']
        budget=frac*PO*(1/target-1);ratios.append(worst['loss_W']/budget);nom.append(typical['eta']>=target);bound.append(worst['eta']>=target)
        if frac==1:record['full_load_bound_loss_W']=worst['loss_W']
    record['nominal_all_points_pass']=all(nom);record['conditional_bound_all_points_pass']=all(bound)
    record['worst_loss_to_budget_ratio']=max(ratios)
    # Relative complexity is a ranking aid only; it is not mechanical density proof.
    record['rank_score']=max(ratios)+.003*record['FET_count']+.005*n
    rows.append(record)
rows.sort(key=lambda r:r['rank_score'])
with (R/'results/optimization.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
all_60=[r for r in rows if not r['needs_40V_voltage_envelope']]
common=[r for r in rows if r['both_controller_frequency_ranges']]
common60=[r for r in common if not r['needs_40V_voltage_envelope']]
summary={'study_revision':CFG['study_revision'],'candidates_screened':len(rows),
 'best_ranked':rows[:10],'best_all_60V':all_60[:5],'best_common_controller':common[:10],
 'best_common_controller_all_60V':common60[:5],
 'nominal_all_points_pass_count':sum(r['nominal_all_points_pass'] for r in rows),
 'conditional_bound_all_points_pass_count':sum(r['conditional_bound_all_points_pass'] for r in rows),
 'common_controller_conditional_pass_count':sum(r['conditional_bound_all_points_pass'] for r in common),
 'warnings':A['warnings']}
(R/'results/optimization_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for title,group in [('best',rows),('common',common),('common60',common60)]:
 print(title)
 for r in group[:3]:print({k:r[k] for k in ['phases','fs_Hz','inductor','HS','LS','parallel_HS','parallel_LS','eta_nominal_50','eta_bound_50','eta_bound_10','full_load_bound_loss_W','worst_loss_to_budget_ratio']})
print('counts',len(rows),summary['nominal_all_points_pass_count'],summary['conditional_bound_all_points_pass_count'])
