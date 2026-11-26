from pathlib import Path
import json
R=Path(__file__).resolve().parent;root=R.parents[1]
s=(root/'design-history/02-power-stage-and-control-screen/optimize.py').read_text();ns={'__file__':str(root/'design-history/02-power-stage-and-control-screen/optimize.py')};exec(s[:s.index('\nrows=[]')],ns)
cfg=json.loads((root/'design-history/03-pre-placement-validation/inputs.json').read_text());ns['CFG']=cfg;ns['A']=cfg['screen_assumptions'];ns['A']['sense_shunt_ohm']=.0006
mag=cfg['inductors'][0]
rows=[]
for frac,target in [(.1,.90),(.2,.94),(.5,.96),(1,.91)]:
 r=max((ns['losses'](6,125e3,mag,'TI60','TI40',1,2,frac*2000,v,'bounding')for v in [20.925,22.5,24.075]),key=lambda r:r['loss_W'])
 rows.append({'load_fraction':frac,'efficiency_target':target,**r})
protection={}
for k,th in [('ADI_LTC3890_float',[.064,.085]),('TI_LM5143A',[.066,.082])]:
 protection[k]={'earliest_A':th[0]/(.0006*1.03),'latest_A':th[1]/(.0006*.97),'latest_plus_assumed250ns_A':th[1]/(.0006*.97)+24.075/(1.2e-6*.56)*250e-9,'hot_inductance_SOA_filter_delay_verified':False}
gate_per_dual=2*(26e-9+2*75e-9)*1.2*137500
result={'selected_stage':{'phases':6,'fs_nominal_Hz':125000,'inductor':'74437625200122','HS':'CSD18540Q5B','HS_per_phase':1,'LS':'CSD18510Q5B','LS_per_phase':2,'sense_ohm':.0006,'sense_implementation':'Two CSS2H-3920R-L300F in series per phase'},'authorization':'User reviewed reports and requested proceeding with best-ranked candidate; schematic development authorized, no relaxed performance or manufacturing release inferred','historical_best_ranked_eta50':.955392740258458,'updated_conditional_loss_screen':rows,'protection':protection,'driver_charge_current_bound_per_dual_A':gate_per_dual,'ADI_LDO_50mA_screen_pass':gate_per_dual+.002<=.05,'driver_status':'TI LM5143A-Q1 preferred bias-capacity path; LTC3890 functional model only until gate-bias shortfall and accuracy are resolved','manufacturing_status':'HOLD'}
(R/'results/selection.json').write_text(json.dumps(result,indent=2)+'\n')
print('Updated half-load eta',rows[2]['eta'],'loss',rows[2]['loss_W'],'gate current per dual',gate_per_dual)
