"""Record the user's nominal load OVP behavior without inventing tolerances."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];p=R/'docs/requirements.json';d=json.loads(p.read_text())
assert d['revision'] in ['0.8','0.9']
d.update(revision='0.9',revision_date='2026-11-24')
d['load_profile']['overvoltage_protection']={
    'rising_trip_nominal_V':7.0,'trip_condition':'rising above7V',
    'activation_delay_nominal_s':1e-6,'activation_delay_user_qualifier':'approximately',
    'activation_delay_guaranteed_max_s':None,'trip_threshold_tolerance_V':None,
    'post_activation_behavior':'Complete interruption of power delivery is allowed. Analysis removes load current; physical input isolation topology is unspecified.',
    'restart_falling_below_V':6.25,'restart_method':'automatic when OVP clears below6.25V',
    'restart_delay_s':None,'restart_ramp_or_inrush':None,
    'withstand_point':{'component_scope':'load OVP circuit','voltage_V':8.0,'duration_s':1.0,
                       'complete_voltage_time_SOA_provided':False},
    'load_input_capacitance_F':None,
    'status':'User-defined nominal behavior and one withstand point; not a converter-protection qualification.'}
d['load_profile']['startup_and_fault_load_behavior']='User-defined OVP: rising>7V, approximately1us to complete power interruption, automatic restart below6.25V. OVP circuit withstand8V for1s. Startup, input capacitance, threshold/delay maxima and restart ramp remain open.'
d['requirement_status']['load_profile.overvoltage_protection']='User specified nominal trip/delay, complete interruption,8V/1s OVP-circuit withstand and falling6.25V automatic restart.'
d['simulation_requirements']={'controller':'Use manufacturer-provided controller SPICE model for time-domain transient analysis.',
                             'ideal_MOSFET_models_permitted':True,
                             'interpretation':'Ideal power switches may simplify the MOSFET stage; an authored controller/averaged servo cannot satisfy the manufacturer-controller requirement.'}
for q in d['open_decisions']:
    if q['id']=='O05':q['needed']='Service life/EMC/environmental targets; load OVP threshold tolerances, guaranteed maximum trip delay, complete withstand envelope, load input isolation/capacitance and restart delay/ramp. Nominal7V rise/1us activation,8V for1s withstand and6.25V falling restart are now specified.'
p.write_text(json.dumps(d,indent=2)+'\n')
print('Recorded requirements revision0.9; nominal load OVP behavior is defined, qualification bounds remain explicit.')
