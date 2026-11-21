#!/usr/bin/env python3
"""Power/current arithmetic and cable-R sensitivity; not a source or fault model."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
r=json.loads((root/'docs/requirements.json').read_text())
pout=r['output_continuous_W_at_40C']; eta=r['efficiency_targets']['1.0']
pin=pout/eta; vmax=max(r['input_V']);vmin=min(r['input_V']);vn=r['input_V'][1]
ps=r['bench_supply']['power_limit_W'];i=pin/vmin
rows=[]
for loop_r in [0,.001,.002,.005]:
    drop=i*loop_r;loss=i*i*loop_r
    rows.append({'assumed_total_loop_resistance_ohm':loop_r,
      'input_current_A':i,'cable_and_contact_drop_V':drop,'cable_and_contact_loss_W':loss,
      'required_supply_terminal_voltage_V':vmin+drop,
      'required_supply_output_W':pin+loss,'power_headroom_before_other_loads_W':ps-pin-loss})
out={'requirements_revision':r['revision'],'source_power_limit_W':ps,
 'source_to_converter_distance_in':r['input_cable']['source_to_converter_length_in'],
 'one_way_cable_length_interpretation':'proposed, not separately confirmed',
 'converter_output_W':pout,'assumed_full_load_efficiency':eta,
 'converter_input_power_before_external_cable_W':pin,
 'required_current_A_at_min_input':i,'required_current_A_at_nominal_input':pin/vn,
 'power_headroom_before_cable_and_other_loads_W':ps-pin,
 'theoretical_power_only_current_ceiling_A':[{'voltage_V':v,'P_over_V_A':ps/v} for v in [vmin,vn,vmax]],
 'cable_loop_R_sensitivity':rows,
 'qualification_status':'CONDITIONAL: the source voltage-current envelope, fault behavior, R/L and thermal cable rating are unverified',
 'interpretation_notes':[
   'P/V current ceilings are arithmetic only, not an actual current-limit characteristic or short-circuit rating.',
   'R values are sensitivity cases, not a selected wire gauge, connector specification or ampacity approval.',
   'Board input voltage is held at its minimum operating value; required supply setpoint includes cable drop.',
   'Other loads on the shared supply consume the same calculated headroom.',
   'Do not infer cable inductance, hot-plug peak, inrush peak or capacitor discharge current from power and distance.'
 ]}
(root/'analysis/input_source_budget.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ['converter_input_power_before_external_cable_W','required_current_A_at_min_input','required_current_A_at_nominal_input','power_headroom_before_cable_and_other_loads_W']},indent=2))
