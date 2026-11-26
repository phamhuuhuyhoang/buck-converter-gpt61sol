"""Before-ECO LM5143 adjustable-divider and conditional output-error analysis.
Manufacturer limits and unqualified resistor/ground/parasitic assumptions remain
separate. This does not validate controller startup, the CPL plant or compensation.
"""
from pathlib import Path
import itertools,json,math,csv,xml.etree.ElementTree as E
R=Path(__file__).resolve().parent;O=R/'results';S=R/'spice';O.mkdir(parents=True,exist_ok=True);S.mkdir(exist_ok=True)
def value(s):
 t=s.split()[0].lower();return float(t[:-1])*{'k':1e3,'m':1e-3}[t[-1]] if t[-1] in 'km' else float(t)
parts={c.attrib['ref']:c.findtext('value') for c in E.parse(R.parent.parent/'design-history/kicad/layout_review/buck_integrated.net').getroot().findall('./components/comp')}
old=(9417.,1000.);new=(94200.,10000.);e=.0001+.0002+.0004
def evaluate(rt,rb):
 rows=[]
 for ref,st,sb,ib,delta,ground,sense in itertools.product([.594,.606],[-1,1],[-1,1],[-30e-9,30e-9],[-.002,.002],[-.003,.003],[-.002,.002]):
  t=rt*(1+e*st);z=rb*(1+e*sb);gain=1+t/z;ideal=ref*gain+ib*t;out=ideal+ground+gain*delta-sense
  rows.append({'reference_V':ref,'top_ohm':t,'bottom_ohm':z,'FB_bias_A':ib,'IC_minus_divider_ground_V':delta,'divider_minus_output_negative_V':ground,'positive_sense_error_V':sense,'divider_only_output_V':ideal,'terminal_output_V':out,'R_thevenin_ohm':t*z/(t+z)})
 purelo=min(q['divider_only_output_V'] for q in rows);purehi=max(q['divider_only_output_V'] for q in rows);lo=min(q['terminal_output_V'] for q in rows);hi=max(q['terminal_output_V'] for q in rows)
 margin=min(purelo-6.125,6.375-purehi)
 return {'top_nom_ohm':rt,'bottom_nom_ohm':rb,'nominal_output_V':.6*(1+rt/rb),'nominal_R_thevenin_ohm':rt*rb/(rt+rb),'minimum_R_thevenin_ohm':min(q['R_thevenin_ohm'] for q in rows),'adjustable_detection_screen_pass':min(q['R_thevenin_ohm'] for q in rows)>5000,'divider_only_output_range_V':[purelo,purehi],'with_allocated_ground_and_sense_range_V':[lo,hi],'remaining_ground_and_sense_budget_V':margin,'conditional_static_window_pass':6.125<=lo<=hi<=6.375,'corners':rows}
results={name:evaluate(*pair) for name,pair in [('old',old),('proposed',new)]};candidate=results['proposed'];assert candidate['adjustable_detection_screen_pass'] and candidate['conditional_static_window_pass']
# Ground references: VOUT=Gdiv + A*(Gic-Gdiv) + A*Vref + Ib*Rt - Vpos_error.
ground={'equation':'Vterminal=A*Vref+Ib*Rt+(Gdivider-Goutnegative)+A*(GIC-Gdivider)-Vpositive_sense_error','important':'A common shift of the IC and divider ground acts at unity gain. Their differential mismatch is multiplied by 1+Rt/Rb.','allocated_divider_to_output_negative_V':.003,'allocated_IC_to_divider_V':.002,'allocated_positive_sense_error_V':.002,'allocations_not_extracted_or_measured':True,'maximum_local_ground_mismatch_after_3mV_remote_and_2mV_positive_budget_V':(candidate['remaining_ground_and_sense_budget_V']-.005)/(1+new[0]/new[1])}
parasitics=[]
for c in [5e-12,20e-12,100e-12]:
 pole=1/(2*math.pi*c*candidate['nominal_R_thevenin_ohm']);parasitics.append({'FB_capacitance_assumed_F':c,'divider_pole_Hz':pole,'additional_phase_lag_at10kHz_deg':math.degrees(math.atan(1e4/pole)),'additional_phase_lag_at20kHz_deg':math.degrees(math.atan(2e4/pole))})
out={'scope':'Static divider/mode-recognition correction before a value-only ECO; not a full converter WCA.','manufacturer_limits':{'source':'TI LM5143A-Q1 SNVSCC1, sections8.5/9.3.9','minimum_adjustable_divider_thevenin_ohm':5000,'VFB_reference_min_max_V':[.594,.606],'FB_bias_current_max_magnitude_A':30e-9,'note':'Use the unconditional adjustable-divider guidance. The electrical-table detection row lists MODE=0 or RMODE=10k test conditions; primary interleaved behavior below5k is not inferred or simulated.'},'resistor_assumptions':{'initial_fraction_each':.0001,'temperature_fraction_each':.0002,'temperature_model':'2 ppm/C over up to100C deviation from25C is a selection target, not a qualified BOM guarantee.','aging_fraction_each':.0004,'sum_bound_fraction_each':e,'exact_manufacturer_parts_not_qualified':True},'observed_values_at_calculation_time':{k:parts[k] for k in ['RFBT1','RFBB1']},'results':{k:{a:b for a,b in v.items() if a!='corners'} for k,v in results.items()},'ground_budget':ground,'FB_parasitic_sensitivity':parasitics,'status':'PASS conditional static/mode-recognition screen for94.2k/10k; dynamic control, actual resistor lifecycle bounds and physical ground-error qualification remain OPEN.'}
out['baseline_commit']='54c57e2'
(O/'feedback_analysis.json').write_text(json.dumps(out,indent=2)+'\n')
for name,r in results.items():
 with (O/(name+'_static_corners.csv')).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=r['corners'][0],lineterminator='\n');w.writeheader();w.writerows(r['corners'])
 # Linear high-gain equilibrium servo: a circuit-level cross-check, not a TI model.
 rt,rb=(old if name=='old' else new)
 def bit(i,lo,hi):return f'if((CASE/{2**i}-2*floor(CASE/{2**(i+1)}))>=1,{hi},{lo})'
 text=f'''* {name} feedback equilibrium cross-check. NOT LM5143 controller model.
* No mode recognition, switching, CPL dynamics, sequencing or startup is modeled.
.param CASE=0 RTN={rt} RBN={rb} E={e} A0=1e9
.param ST={bit(0,-1,1)} SB={bit(1,-1,1)}
.param IB={bit(2,'-30n','30n')} DG={bit(3,'-2m','2m')}
.param GG={bit(4,'-3m','3m')} SP={bit(5,'-2m','2m')}
VG divider_return 0 {{GG}}
VD agnd_ic divider_return {{DG}}
VREF ref agnd_ic .6
EA out 0 ref fb {{A0}}
VS positive_sense out {{SP}}
RT positive_sense fb {{RTN*(1+E*ST)}}
RB fb divider_return {{RBN*(1+E*SB)}}
IBIAS fb agnd_ic {{IB}}
RL out 0 .01953125
.step param CASE 0 63 1
.dc VREF .594 .606 .012
.meas DC vout_low FIND V(out) AT=.594
.meas DC vout_high FIND V(out) AT=.606
.save V(out) V(fb) V(ref) V(agnd_ic) V(divider_return)
.end
'''
 (S/(name+'_feedback.cir')).write_text(text)
print(json.dumps({k:out[k] for k in ['results','ground_budget','status']},indent=2))
