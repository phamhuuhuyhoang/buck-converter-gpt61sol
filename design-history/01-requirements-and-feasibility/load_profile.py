#!/usr/bin/env python3
"""Define a CPL command profile and algebraic load corners; no converter simulation."""
from pathlib import Path
import csv,json,math
root=Path(__file__).resolve().parents[2]
r=json.loads((root/'docs/requirements.json').read_text());p=r['load_profile']
v=r['output_nominal_V'];pr=r['output_maximum_W'];lo,hi=p['power_endpoints_W']
rate=p['nominal_power_ramp_W_per_s'];tr=(hi-lo)/rate;interval=p['ramp_start_interval_s'];settle=p['settling_time_s']
vlo=v*(1-r['output_transient_tolerance_fraction']);vhi=v*(1+r['output_transient_tolerance_fraction'])
events=[{'direction':direction,'start_s':k*interval,'power_start_W':a,'power_end_W':b,
         'nominal_ramp_end_s':k*interval+tr,'settling_deadline_s':k*interval+tr+settle}
        for k,(direction,a,b) in enumerate([('up',lo,hi),('down',hi,lo)])]
load_corners=[{'power_W':power,'voltage_V':voltage,'current_A':power/voltage,
               'incremental_resistance_ohm':-voltage**2/power}
              for power in [lo,hi,pr] for voltage in [vlo,v,vhi]]
def nominal_power(t):
    k=math.floor(t/interval);u=min(max((t-k*interval)/tr,0),1)
    return lo+(hi-lo)*u if k%2==0 else hi-(hi-lo)*u
samples={2*interval}
for event in events:
    samples.update(event['start_s']+tr*k/100 for k in range(101))
    samples.update([event['settling_deadline_s'],event['start_s']+interval-1e-9])
with (root/'design-history/01-requirements-and-feasibility/power_profile_nominal_reference.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['time_s','commanded_power_W','current_if_exactly_nominal_voltage_A'],lineterminator='\n');w.writeheader()
    for t in sorted(samples):w.writerow({'time_s':t,'commanded_power_W':nominal_power(t),'current_if_exactly_nominal_voltage_A':nominal_power(t)/v})
out={'requirements_revision':r['revision'],'load_type':p['type'],
     'power_endpoints_W':[lo,hi],'nominal_current_endpoints_A':[lo/v,hi/v],
     'original_actual_current_slew_limit_A_per_us':p['actual_current_slew_limit_A_per_us'],
     'proposed_nominal_power_ramp_W_per_us':rate/1e6,
     'nominal_ramp_duration_s':tr,'settling_time_from_ramp_end_s':settle,
     'ramp_start_interval_s':interval,'proposed_full_cycle_s':2*interval,
     'proposed_flat_dwell_s':interval-tr,'proposed_symmetric_average_load_W':(lo+hi)/2,
     'events':events,'CPL_load_corners':load_corners,
     'high_endpoint_current_A_at_transient_minimum_voltage':hi/vlo,
     'power_command_current_slew_A_per_us_at_fixed_Vmin':rate/vlo/1e6,
     'actual_current_slew_equation':'dI/dt = (1/V)dP/dt - (P/V^2)dV/dt',
     'qualification_status':'NOT EVALUATED: no converter dynamics, CPL bandwidth or current-slew limiter modeled; 100us settling is a requirement, not a result',
     'notes':[
       'Linear power ramp and alternating start-to-start interpretation are proposed test definitions.',
       'Nominal-equivalent 3.5A/us does not guarantee actual 3.5A/us during voltage movement; keep and check the original current limit.',
       'CPL applies within the valid output voltage range; startup/fault UVLO and load current ceiling remain to be modeled.',
       'Full 2kW continuous thermal qualification remains required despite 1kW average in this symmetric dynamic profile.',
       'CSV contains commanded power and an exact-nominal-voltage current reference, not simulated actual current or voltage.'
     ]}
(root/'design-history/01-requirements-and-feasibility/load_profile.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ['power_endpoints_W','nominal_current_endpoints_A','nominal_ramp_duration_s','settling_time_from_ramp_end_s','high_endpoint_current_A_at_transient_minimum_voltage','power_command_current_slew_A_per_us_at_fixed_Vmin']},indent=2))
