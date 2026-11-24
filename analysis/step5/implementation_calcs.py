from pathlib import Path
import json,numpy as np
R=Path(__file__).resolve().parent
src=(R/'control_design.py').read_text();ns={'__file__':str(R/'control_design.py')};exec(src[:src.index('\nrows=[]')],ns)
rc,cc,cf,cff=15000,22e-9,470e-12,0
ms=[ns['metrics'](ns['loop'](rc,cc,cf,cff,*c))for c in ns['corners']]
# Closed-loop poles with first-order Pade delay, same explicitly assumed actuator model.
roots=[]
for C,esr,p,gm,gain,rs,fi,delay in ns['corners']:
 g=p/6.25**2;w=2*np.pi*fi;K=gm*.096*6/(gain*rs)
 n=np.polymul(np.polymul([rc*cc,1],[C*esr,1]),[-delay/2,1])*K*w
 d=np.polymul(np.polymul(np.polymul([rc*cc*cf,cc+cf,0],[C*(1-g*esr),-g]),[1,w]),[delay/2,1])
 roots.append(float(max(np.roots(np.polyadd(d,n)).real)))
# Aux FPWM regulator reference bounds and conditional precision resistor envelope.
e=.0001+.0002+.0004;rt=41500;rb=10000
lo=.985*(1+rt*(1-e)/(rb*(1+e)))-110e-9*rt*(1+e)
hi=1.01*(1+rt*(1+e)/(rb*(1-e)))+110e-9*rt*(1+e)
charge=50e-9;cbmin=2e-6;dynamic=.020;vcc_drop=.120;vcc_ripple=.020;drive_drop=.050
boot={}
for vf in [.30,.45]:
 val=lo-dynamic-vcc_drop-vf-charge/cbmin-vcc_ripple-drive_drop
 boot[str(vf)]={'HS_on_gate_lower_bound_V':val,'margin_over4v5_V':val-4.5,'passes_assumed_4v5':val>=4.5}
auxI=3*(2*(26e-9+150e-9)*1.2*137500+.002)+.032+.001
vin=24.075;vout=5.15;lmin=47e-6*.8;fmin=340000;dr=vout*(1-vout/vin)/(lmin*fmin)
out={'status':'Before-placement calculation screen; assumptions and unqualified components remain explicit','controller':{'primary':'LM5143QRHARQ1','pins':40,'EP_pin':41,'configuration':'U1 MODE=VDDA1,FB2=AGND,FB1=divider;U2/U3 MODE/FB1/FB2=ownVDDA;allCOMP andSS shared;three externalSYNC clocks','RRT_ohm':178000,'approx_free_frequency_Hz':22e9/178000,'external_clock_Hz':125000,'pullup_gate_R_ohm':1,'pulldown_gate_R_ohm':.47},'compensation':{'Rcomp_ohm':rc,'Ccomp_F':cc,'Chf_F':cf,'Cff_F':cff,'conditional_corners':len(ms),'minimum_PM_deg':min(x[0]for x in ms),'fc_min_Hz':min(x[1]for x in ms),'fc_max_Hz':max(x[1]for x in ms),'max_real_pole_pade_per_s':max(roots),'all_pade_stable':max(roots)<0,'meets_original_2p5kHz_minimum_goal':min(x[1]for x in ms)>=2500,'qualified':False,'limits':'gm upper bound,first-order inner12.5/25kHz and2/6us delay are assumptions; no R/C tolerance, actual sampled-data or transient proof. Values are provisional.'},'auxiliary':{'primary':'LMR36506RFRPER,adjustable FPWM','Vnom_V':vout,'Rtop_ohm':rt,'Rbottom_ohm':rb,'conditional_Vmin_V':lo,'conditional_Vmax_V':hi,'including20mV_positive_transient_V':hi+dynamic,'max_recommended_controller_bias_V':5.25,'reference_bounds_V':[.985,1.01],'assumed_divider_fraction_each':e,'divider_life_drift_not_guaranteed':True,'design_load_A':.25,'calculated_gate_logic_allowance_A':auxI,'Lnom_H':47e-6,'Lmin_H':lmin,'fmin_Hz':fmin,'worst_ripple_A':dr,'inductor_peak_A':.25+dr/2,'inductor_required_Isat_A':1.0,'Cin_F':4.7e-6,'Cout_nominal_F':44e-6,'Cout_effective_minimum_target_F':20e-6,'Cauxboot_F':100e-9,'Cr_VCC_F':1e-6,'RRT_ohm':39200,'implementation_not_transient_or_thermal_qualified':True},'bootstrap':{'Cnom_F':4.7e-6,'Ceff_minimum_target_F':cbmin,'Q_assumed_max_C':charge,'Vcc_switch_drop_assumed_max_V':vcc_drop,'Vcc_ripple_assumed_max_V':vcc_ripple,'driver_drop_assumed_max_V':drive_drop,'bias_dynamic_assumed_V':dynamic,'diode_drop_cases':boot,'cold_pulse_Vf_maximum_qualification_target_V':.30,'all_parameters_guaranteed':False},'softstart':{'CSS_F':2.2e-6,'all6_SS_typical_current_A':120e-6,'nominal_time_s':2.2e-6*.6/120e-6,'assumed_cap_and_current_corner_time_s':[2.2e-6*.8*.6/(6*23e-6),2.2e-6*1.2*.6/(6*17e-6)],'startup_CPL_behavior_requires_separate_verification':True},'enable':{'common_pulldown_ohm':4700,'assumed_six_pin_source_leakage_A':6*14e-6,'undriven_node_upper_V':4700*6*14e-6,'logic_condition':'CLOCK_STARTED and RUN_ENABLE and FAULT_OK; external permits defaultlow','clock_loss_after_start_not_detected':True},'reset':{'supervisor':'TPS3808G33DBVR','threshold_nominal_V':3.07,'CT_F':10e-9,'typ_delay_s':10/175+.0005,'release':'Two750kHz flip-flops before Johnson counter release','logic_LDO':'TPS7A2033PDBVR,3.3V;exact ordering code audit remains'},'clock':{'oscillator_Hz':6000000,'binary_divide':8,'Johnson_divide':6,'result_Hz':125000,'output_phases_deg':[0,60,120],'after_reset_ILLEGAL_states_excluded_by_logic_plan':True,'clock_started_flag_not_a_clock_watchdog':True}}
(R/'results/implementation_calcs.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'compensation':out['compensation'],'aux_range':[lo,hi],'boot':boot,'aux_load_A':auxI,'aux_inductor_peak_A':out['auxiliary']['inductor_peak_A']},indent=2))
