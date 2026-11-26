"""Record next electrical gates and reject unsafe bias shortcuts before layout.
These are bounding screens, not a vendor macro-model or a released bias circuit.
"""
from pathlib import Path
import json,xml.etree.ElementTree as E
R=Path(__file__).resolve().parent;root=R.parent.parent;e=E.parse(root/'design-history/kicad/layout_review/buck_integrated.net').getroot();pn={}
for n in e.findall('./nets/net'):
 for x in n.findall('node'):pn[(x.attrib['ref'],x.attrib['pin'])]=n.attrib['name']
assert all(pn[(f'U{i}','25')]=='VIN_PROTECTED' and pn[(f'U{i}','6')]=='AUX5' for i in range(1,4))
assert pn[('U20','4')]=='VIN_RAW'
aux=json.loads((root/'design-history/05-ti-controller-integration/results/implementation_calcs.json').read_text())['auxiliary'];vmin=aux['conditional_Vmin_V'];vf=.45;q=50e-9;c=2e-6;ripple=.02;driver=.10;dynamic=.02;vccx_drop=.12
screens={}
for name,vcc,drop in [('existing_external_VCCX',vmin,vccx_drop),('internal_VCC_ground_VCCX',4.7,0),('external_bootstrap_feed_from_current_AUX5',vmin,0)]:
 gate=vcc-drop-vf-q/c-ripple-driver-dynamic;screens[name]={'screened_minimum_HS_gate_V':gate,'margin_over_4p5V_V':gate-4.5,'passes_4p5V_screen':gate>=4.5,'apply_to_schematic':False}
out={'actual_sequencing_boundary':{'controller_VIN':'VIN_PROTECTED','controller_VCCX':'AUX5','AUX_regulator_VIN':'VIN_RAW','VCCX_external_bias_survives_protected_bus_shutdown':True,'sequencing_defect_closed':False},'manufacturer_inputs':{'controller_internal_VCC_min_at100mA_V':4.7,'selected_HS_FET_Rds_characterized_gate_V':4.5,'recommended_external_VCCX_max_V':5.25,'absolute_maximum_not_a_design_target':True},'screen_assumptions':{'AUX5_minimum_V':vmin,'AUX5_range_is_previous_conditional_divider_screen':True,'diode_forward_drop_V':vf,'bootstrap_charge_C':q,'bootstrap_effective_capacitance_F':c,'ripple_V':ripple,'driver_drop_V':driver,'transient_allowance_V':dynamic,'VCCX_switch_drop_V':vccx_drop,'all_drops_effective_capacitance_and_load_bounds_qualified':False},'bias_screens':screens,'decisions':['Do not ground VCCX as an unqualified quick fix: the internal-bias gate-voltage screen is worse.','Do not raise AUX5 above5.25V while it feeds VCCX; absolute maximum ratings are not operating targets.','Do not simply move three local ground ties onto the existing shared AGND/COMP/SS nets.','Retain all bias/ground circuit nets until tracked gate-bias shutdown and the shared-control ground architecture pass their own calculations.'],'next_engineering_scope':['Separate raw-powered housekeeping requirements from a gate-bias rail that tracks protected-bus availability.','Design hardware bus-undervoltage inhibit, bounded VCCX discharge and controller VIN holdup as one sequenced subsystem.','Bound IC-to-divider, divider-to-output-negative and positive-sense errors separately using the new feedback budget.','Extract drive/return parasitics and rerun compensation/CPL studies with at least1.7% conditional static reserve.'],'status':'Feedback value ECO complete; bias, grounding, dynamic control and release gates remain OPEN.'}
assert not any(v['passes_4p5V_screen'] for v in screens.values())
(R/'results/electrical_readiness.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'bias_screens':screens,'status':out['status']},indent=2))
