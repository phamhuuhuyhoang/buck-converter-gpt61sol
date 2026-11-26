#!/usr/bin/env python3
"""Deterministic bounding study, not a validated device or feedback-loop model."""
from pathlib import Path
import csv, itertools, json, math
ROOT = Path(__file__).resolve().parents[2]
REQ = json.loads((ROOT/'docs/requirements.json').read_text())
IS_CPL = REQ.get('load_profile',{}).get('type') == 'constant_power'
N=8; VN=REQ['output_nominal_V']; P=REQ['output_maximum_W']
VLO=VN*(1-REQ['output_tolerance_fraction']); VHI=VN*(1+REQ['output_tolerance_fraction'])
TRANSIENT_ERROR=VN*REQ['output_transient_tolerance_fraction']
TRANSIENT_VHI=VN+TRANSIENT_ERROR
VINS=REQ['input_V']; FS=[270e3,300e3,330e3]
# 1uH +/-20%, and as much as 30% extra DC-bias/temperature reduction.
LS=[0.56e-6,1e-6,1.2e-6]
IMAX=P/VLO; DI=.8*IMAX; S=REQ['load_slew_A_per_us']*1e6; STEP_TIME=DI/S
rows=[]
for vin,vo,f,l,sharing in itertools.product(VINS,[VLO,VN,VHI],FS,LS,[1,1.10]):
    current=P/vo/N*sharing
    ripple=vo*(1-vo/vin)/(l*f)
    rows.append(dict(vin_V=vin,vout_V=vo,frequency_Hz=f,L_effective_H=l,
        sharing_multiplier=sharing,duty=vo/vin,Iphase_average_A=current,
        ripple_pp_A=ripple,Iphase_peak_A=current+ripple/2,
        Iphase_rms_A=math.sqrt(current*current+ripple*ripple/12),
        sum_rising_slew_A_per_us=N*(vin-vo)/l/1e6,
        sum_falling_slew_A_per_us=N*vo/l/1e6,
        per_phase_input_cap_rms_A=math.sqrt((P/vo/N)**2*(vo/vin)*(1-vo/vin)+(vo/vin)*ripple*ripple/12)))
with (ROOT/'design-history/01-requirements-and-feasibility/corners.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

# FET loss bounds are assumed inputs except TI's 3.3mOhm at 4.5V, 25C.
# The 1.7 multiplier, 40ns edge time, Qg, recovery and Coss are NOT guaranteed.
# Not a mathematically certified worst case; distinguish parameter study from part qualification.
def loss(load,case):
    io=load*P/VLO; ip=io/N; vin=max(VINS); f=330e3
    ripple=VHI*(1-VHI/vin)/(min(LS)*f)
    if case=='initial':
        rbank=3.3e-3*1.7/2; edges=40e-9; dcr=.5e-3; qg=60e-9
    else:
        # Procurement requirements for improved iteration, not identified qualified parts.
        rbank=1.3e-3; edges=20e-9; dcr=.35e-3; qg=50e-9
    i2=ip*ip+ripple*ripple/12
    terms={
      'fet_conduction_W':N*i2*rbank,
      'switching_overlap_W':N*.5*vin*ip*edges*f,
      'gate_drive_W':N*4*qg*5*f,
      'inductor_copper_W':N*i2*dcr,
      'sense_shunts_W':N*i2*.5e-3,
      'output_bus_W':io*io*.12e-3,
      'input_bus_W':(load*P/(min(VINS)*.90))**2*.5e-3,
      'core_loss_W':8.,'coss_and_recovery_W':8.,
      'controller_and_auxiliary_W':4.,'capacitor_loss_W':3.
    }
    total=sum(terms.values())
    return dict(load_fraction=load,output_W=load*P,loss_W=total,
                efficiency=load*P/(load*P+total),terms=terms)

# Delayed load-following reference model: iL(t)=iLoad(t-delay), with ramp slope S.
# Qdeficit(final) = DI*delay for the complete finite ramp.
# A stable compensator must independently show this current-response envelope or better.
# This model contains no integral action/restoration or closed-loop stability proof.
def transient(c,esr,esl,delay,dc=.012,ripple_peak=.005):
    q=DI*delay
    cap=q/c; res=DI*esr; ind=S*esl
    excursion=cap+res+ind+ripple_peak+VN*dc
    return dict(C_effective_F=c,ESR_total_ohm=esr,ESL_total_H=esl,response_delay_s=delay,
        charge_deficit_C=q,capacitive_V=cap,ESR_bound_V=res,ESL_bound_V=ind,
        ripple_peak_V=ripple_peak,DC_error_V=VN*dc,total_error_bound_V=excursion,
        min_output_V=VN-excursion,max_output_V=VN+excursion,
        allowed_error_V=TRANSIENT_ERROR,
        tolerance_margin_V=TRANSIENT_ERROR-excursion,
        legacy_parameter_envelope_pass=excursion<=TRANSIENT_ERROR,
        conditional_model_pass=None if IS_CPL else excursion<=TRANSIENT_ERROR,
        load_model='prescribed delayed current ramp, not CPL',
        applicable_to_current_load_type=not IS_CPL,
        settling_time_compliance='not evaluated')

# Export actual delayed-ramp waveform for scrutiny (not just the algebraic bound).
def ramp(t):return min(DI,max(0.,S*t))
wave=[]
for name,c,esr,esl,delay in [('initial',.08,.00010,2e-9,10e-6),('revised',.12,.00006,1e-9,5e-6)]:
    q=0.; dt=20e-9; end=STEP_TIME+delay+10e-6
    last=0.
    for k in range(int(end/dt)+1):
        t=k*dt; diff=ramp(t)-ramp(t-delay)
        q+=(last+diff)/2*dt;last=diff
        # ESR follows instantaneous difference, not the full step used in the envelope.
        deriv=(S if 0<t<STEP_TIME else 0)-(S if delay<t<STEP_TIME+delay else 0)
        dv=q/c+esr*diff+esl*deriv
        if k%25==0:wave.append(dict(case=name,t_s=t,load_increment_A=ramp(t),
            converter_increment_A=ramp(t-delay),capacitor_deficit_A=diff,
            charge_C=q,transient_droop_V=dv))
    assert abs(q-DI*delay)<1e-6, (name,q,DI*delay)
with (ROOT/'design-history/01-requirements-and-feasibility/transient_envelope.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=wave[0]);w.writeheader();w.writerows(wave)

eff=[]
for x,target in [(float(k),v) for k,v in REQ['efficiency_targets'].items()]:
    a=loss(x,'initial'); b=loss(x,'revised')
    eff.append(dict(load_fraction=x,target=target,loss_budget_W=x*P*(1/target-1),
       initial=a,revised=b,initial_conditional_pass=a['efficiency']>=target,
       revised_conditional_pass=b['efficiency']>=target))

# Deterministic tolerance corners. This is not a probability estimate.
ts=[]
for c,e,el,d in itertools.product([.08,.10,.12],[60e-6,100e-6,150e-6],[1e-9,2e-9],[5e-6,10e-6,20e-6]):
    ts.append(transient(c,e,el,d))
with (ROOT/'design-history/01-requirements-and-feasibility/transient_corners.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=ts[0],lineterminator="\n");w.writeheader();w.writerows(ts)
maxvol=P/REQ['density_W_per_in3']
# 1.2% DC allocation requires a separate verified manufacturer-specific budget.
# Feedback ratio sensitivity is exact at tolerance endpoints, not RSS.
ratio=VN/.6-1
fb_hi=.6*(1+.0075)*(1+ratio*(1+.001)/(1-.001))
fb_lo=.6*(1-.0075)*(1+ratio*(1-.001)/(1+.001))
thermal=[]
for eta in [.91,.94,.96,.97,.98]:
    heat=P*(1/eta-1)
    thermal.append(dict(efficiency=eta,heat_W=heat,
        max_sink_ambient_K_per_W_for_90C_sink=(90-40)/heat,
        illustrative_finned_area_m2_at_h5_and_50K=heat/(5*50)))
result=dict(
    status='HOLD: no pre-placement confidence signoff',
    requirements_revision=REQ['revision'],
    steady_state_output_range_V=[VLO,VHI],
    transient_output_range_V=[VN-TRANSIENT_ERROR,TRANSIENT_VHI],
    output_measurement_location=REQ['output_measurement_location'],
    load_transient_qualification={'load_type':REQ.get('load_profile',{}).get('type'),
      'settling_time_requirement_s':REQ.get('load_profile',{}).get('settling_time_s'),
      'status':'NOT EVALUATED: legacy current-ramp model does not implement P/V load or voltage restoration'},
    nominal_current_A=P/VN,worst_current_A=IMAX,
    nominal_load_step_A=.8*P/VN,tolerance_load_step_A=DI,
    nominal_load_ramp_us=(.8*P/VN)/S*1e6,worst_load_ramp_us=STEP_TIME*1e6,
    max_volume_in3=maxvol,max_volume_cm3=maxvol*16.387064,
    study_footprint_mm=[200,140],max_assembly_height_mm=maxvol*25.4**3/(200*140),
    duty_range=[min(r['duty'] for r in rows),max(r['duty'] for r in rows)],
    number_of_power_stage_corners=len(rows),
    worst_peak_A=max(r['Iphase_peak_A'] for r in rows),
    worst_ripple_pp_A=max(r['ripple_pp_A'] for r in rows),
    worst_phase_input_cap_rms_A=max(r['per_phase_input_cap_rms_A'] for r in rows),
    minimum_aggregate_rising_slew_A_per_us=min(r['sum_rising_slew_A_per_us'] for r in rows),
    minimum_aggregate_falling_slew_A_per_us=min(r['sum_falling_slew_A_per_us'] for r in rows),
    feedback_reference_and_resistor_corners_V=[fb_lo,fb_hi],
    efficiency=eff,initial_transient=transient(.08,.0001,2e-9,10e-6),
    revised_transient=transient(.12,.00006,1e-9,5e-6),thermal_requirements=thermal,
    required_bus_resistance_for_10mV_drop_ohm=.01/IMAX,
    total_bus_loss_at_120uohm_W=IMAX**2*120e-6,
    output_cap_energy_J=.5*.12*TRANSIENT_VHI**2,
    approximate_output_startup_current_A_for_20ms=.12*VN/.02,
    hypothesis_notes=[
       'Loss inputs include non-guaranteed assumed bounds. Efficiency is an illustrative all-phase-hot envelope, not validated worst case.',
       'Reference and resistor corner is LTC3855-like only; not valid for TI without a distinct error budget.',
       'LTC3855 internal differential amplifier cannot directly sense 6.25V; separate verified sensing circuit required.',
       'No controller compensation, phase management, protection, aging or alternate-manufacturer design has been validated.',
       'Legacy transient current endpoints are conservatively expanded to 10-90% of P/Vout_min; current requirements are a 200-1800W CPL with 100us settling, which this surrogate does not evaluate.',
       '200x140mm is only a study shape; the requirement permits shape optimization within total volume.'
    ])
(ROOT/'design-history/01-requirements-and-feasibility/results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['worst_current_A','max_volume_in3','max_assembly_height_mm','worst_peak_A','worst_ripple_pp_A','initial_transient','revised_transient']},indent=2))
for row in eff:print('load',row['load_fraction'],'initial eta',round(row['initial']['efficiency']*100,2),'revised eta',round(row['revised']['efficiency']*100,2),'budget W',round(row['loss_budget_W'],2))

summary=['# Illustrative loss envelopes\n','All values depend on unqualified engineering assumptions. These are not measured efficiencies.\n','| Load | Initial loss W | Initial eta % | Revised loss W | Revised eta % | Target % |\n|---|---:|---:|---:|---:|---:|']
for x in eff:
    summary.append(f"| {x['load_fraction']*100:.0f}% | {x['initial']['loss_W']:.3f} | {x['initial']['efficiency']*100:.3f} | {x['revised']['loss_W']:.3f} | {x['revised']['efficiency']*100:.3f} | {x['target']*100:.0f} |")
(ROOT/'design-history/01-requirements-and-feasibility/loss_summary.md').write_text('\n'.join(summary)+'\n')
