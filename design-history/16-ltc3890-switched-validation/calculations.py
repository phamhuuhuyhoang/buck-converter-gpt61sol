"""Independent arithmetic screens; these are not hidden model assertions."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parent
v=6.25;fs=125e3;inductance=1.2e-6
cases=[]
for vin in [20.925,22.5,24.075]:
    duty=v/vin
    ripple=(vin-v)*duty/(fs*inductance)
    cases.append(dict(vin_V=vin,duty=duty,on_time_us=duty/fs*1e6,
                      phase_ripple_A_pp=ripple,phase_mean_A_at_2kW=2000/v/6,
                      phase_peak_A=2000/v/6+ripple/2))
vmin=6.125;vinmax=24.075;lmin=.96e-6
ripple=(vinmax-vmin)*(vmin/vinmax)/(fs*lmin)
static=.015+.0001*2*(1-.8/6.25)+6*50e-9*6812.5/6.25+.001+.0002*1.575
result=dict(voltage_headroom_V=dict(steady=.125,transient=.1875),cases=cases,
 ideal_CPL_negative_incremental_resistance_ohm=-v*v/2000,
 gate_current_bound_per_dual_A=2*(26e-9+2*75e-9)*1.2*137500,
 internal_LDO_capability_A=.05,
 aux_proposal=dict(nominal_V=5.5,tolerance_fraction=.02,maximum_V=5.61,
                   minimum_V=5.39,rail_capacity_target_A=.5,
                   schottky_bypass_required=True,qualified=False,
                   inrush_soft_start_required=True),
 Cboot_min_100x_nominal_gatecap_F=100*6.24e-9,
 combined_SS_nominal_s=.8*15e-9/6e-6,
 revised_soft_start_proposal=dict(Css_F=33e-9,Css_tolerance_fraction=.05,
   total_charge_current_min_A=6*.7e-6,total_charge_current_max_A=6*1.4e-6,
   time_min_s=.8*33e-9*.95/(6*1.4e-6),
   time_max_s=.8*33e-9*1.05/(6*.7e-6),
   macro_Css_fast_corner_emulation_F=33e-9*.95/1.4,
   lossless_source_current_at_ramp_end_A=(.15552*6.25**2/(.8*33e-9*.95/(6*1.4e-6))+200)/20.925,
   qualification='Analytical charge-current bound plus explicit macro timing emulation; not manufacturer process-corner coverage. Require PGOOD-qualified load engagement.'),
 static_error_screen=dict(reference_fraction=.015,
   divider_fraction=.0001*2*(1-.8/6.25),feedback_six_pin_bias_V=6*50e-9*6812.5,
   load_regulation_fraction=.001,line_variation_fraction=.0002*1.575,
   sum_fraction=static,
   caveat='Screen only; reference/load-reg/line-reg limits may overlap. Six correlated worst-sign FB currents conservative. Controller junction grade, real sense filters and layout offsets need separate qualification.'),
 conditional_normal_current_extreme=dict(Vout_V=vmin,Vin_V=vinmax,L_H=lmin,
   Iout_A=2000/vmin,phase_mean_A=2000/vmin/6,phase_ripple_A_pp=ripple,
   matched_phase_peak_A=2000/vmin/6+ripple/2,
   minimum_static_current_limit_A=.064/.000618,
   caveat='No hot saturation, delay, current mismatch or process-corner proof.'),
 scope='Analytical screen, not manufacturer process/temperature-corner simulation or physical signoff')
(ROOT/'results/calculation_screen.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result['conditional_normal_current_extreme'],indent=2))
