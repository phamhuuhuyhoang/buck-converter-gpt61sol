#!/usr/bin/env python3
"""Power/current arithmetic and cable-R sensitivity; not a source or fault model."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[2]
r=json.loads((root/'docs/requirements.json').read_text())
pout=r['output_continuous_W_at_40C']; eta=r['efficiency_targets']['1.0']
pin=pout/eta; vmax=max(r['input_V']);vmin=min(r['input_V']);vn=r['input_V'][1]
ps=r['bench_supply']['power_limit_W'];ilim=r['bench_supply']['current_limit_A'];i=pin/vmin
fault=r['bench_supply']['fault_behavior'];delay=fault['trip_delay_s'];wait=fault['retry_delay_s']
attempts=1+fault['automatic_retries']
# These are post-fault pulse scenarios; stored energy and current overshoot are excluded.
fault_scenarios={
 'active_source_shutdown_delay_s':delay,
 'number_of_faulted_energizations':attempts,
 'flat_150A_pulse':{'charge_per_pulse_C':ilim*delay,'I2t_per_pulse_A2s':ilim**2*delay,
   'I2t_all_pulses_A2s':attempts*ilim**2*delay,
   'assumed_voltage_for_energy_V':vmax,
   'energy_per_pulse_J_at_steady_Vmax':vmax*ilim*delay,
   'energy_all_pulses_J_at_steady_Vmax':attempts*vmax*ilim*delay},
 'if_3kW_limit_is_instantaneous':{'energy_per_pulse_J':ps*delay,'energy_all_pulses_J':attempts*ps*delay},
 'persistent_fault_timeline':[{'attempt':k+1,'retry_number':k,
   'energize_or_initial_fault_time_s':k*(wait+delay),
   'commanded_shutdown_time_s':k*(wait+delay)+delay,
   'latched_after_this_attempt':k==attempts-1} for k in range(attempts)],
 'limitations':'No dynamic 3kW clamping, flat 150A pulse, steady-Vmax bound, full capacitor discharge interruption, or complete cooling between retries is established. These are conditional scenarios, not total fault-energy or fuse/SOA qualification.'
}
rows=[]
for loop_r in [0,.001,.002,.005]:
    drop=i*loop_r;loss=i*i*loop_r
    rows.append({'assumed_total_loop_resistance_ohm':loop_r,
      'input_current_A':i,'cable_and_contact_drop_V':drop,'cable_and_contact_loss_W':loss,
      'required_supply_terminal_voltage_V':vmin+drop,
      'required_supply_output_W':pin+loss,'power_headroom_before_other_loads_W':ps-pin-loss,
      'continuous_source_envelope_current_A':min(ilim,ps/(vmin+drop)),
      'margin_to_continuous_envelope_A':min(ilim,ps/(vmin+drop))-i})
out={'requirements_revision':r['revision'],'source_power_limit_W':ps,
 'source_current_limit_A':ilim,
 'supply_fault_policy':fault,
 'fault_pulse_scenarios':fault_scenarios,
 'source_power_current_crossover_V':ps/ilim,
 'margin_to_current_limit_A_at_max_normal_input':ilim-i,
 'continuous_source_envelope':[{
   'source_terminal_voltage_V':v,'continuous_current_upper_bound_A':min(ilim,ps/v),
   'active_algebraic_constraint':'power' if ps/v<ilim else 'current'
 } for v in [vmin,vn,vmax]],
 'source_to_converter_distance_in':r['input_cable']['source_to_converter_length_in'],
 'one_way_cable_length_interpretation':'proposed, not separately confirmed',
 'converter_output_W':pout,'assumed_full_load_efficiency':eta,
 'converter_input_power_before_external_cable_W':pin,
 'required_current_A_at_min_input':i,'required_current_A_at_nominal_input':pin/vn,
 'power_headroom_before_cable_and_other_loads_W':ps-pin,
 'theoretical_power_only_current_ceiling_A':[{'voltage_V':v,'P_over_V_A':ps/v} for v in [vmin,vn,vmax]],
 'cable_loop_R_sensitivity':rows,
 'qualification_status':'CONDITIONAL: 3kW/150A limits and retry/latch behavior are specified assumptions; 10us/60s/power-cycle settings are assumed; actual interruption waveform, stored energy, R/L and thermal cable rating remain unverified',
 'interpretation_notes':[
   'Continuous current is bounded algebraically by min(150A,3000W/Vsource); this is not a CV/CC/CP control or short-circuit model.',
   '150A is the assumed source current-limit setting, not a bound on capacitive discharge or inductive current overshoot.',
   'The active-source shutdown delay is assumed 10us; shutdown is not assumed to instantaneously remove stored capacitor charge or terminal voltage. Total fault-energy bounds remain unverified.',
   'R values are sensitivity cases, not a selected wire gauge, connector specification or ampacity approval.',
   'Board input voltage is held at its minimum operating value; required supply setpoint includes cable drop.',
   'Other loads on the shared supply consume the same calculated headroom.',
   'Do not infer cable inductance, hot-plug peak, inrush peak or capacitor discharge current from power and distance.'
 ]}
(root/'design-history/01-requirements-and-feasibility/input_source_budget.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ['converter_input_power_before_external_cable_W','required_current_A_at_min_input','required_current_A_at_nominal_input','power_headroom_before_cable_and_other_loads_W']},indent=2))
