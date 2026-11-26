"""Update the isolated local-energy study with the user's load OVP behavior.
These decks contain an authored LOAD model, no converter controller model.
"""
from pathlib import Path
import csv,json,math
R=Path(__file__).resolve().parents[2];D=R/'design-history/14-load-ovp-and-ti-models';O=D/'results';S=D/'spice'
O.mkdir(parents=True,exist_ok=True)
rows=list(csv.DictReader((R/'design-history/13-ti-dfm-review/results/fault_energy_cases.csv').open()))
def table(name):return 'table(CASE,'+','.join(str(q) for r in rows for q in (r['case'],r[name]))+')'
base=f'''* Local-energy fault with nominal load7V OVP/1us interruption/6.25V restart.
* Authored fault/load subsystem. NO manufacturer controller is present.
* External source is disconnected at t=0; other phases contribute zero energy.
.include load_ovp.inc
.param CASE=0
.param VIN0={table('Vin_V')}
.param CIN0={table('Cin_F')}
.param COUT0={table('Cout_F')}
.param RS={table('Rseries_ohm')}
CIN bus 0 {{CIN0}} IC={{VIN0}}
RFAULT bus sw {{RS}}
LFAULT sw out 1.2u IC=0
COUT out 0 {{COUT0}} IC=6.4375
VPOWER power 0 200
VSENSE out load_input 0
XLOAD load_input 0 power blocked CPL_OVP
RFEEDBACK out 0 104.2k
DCLAMP 0 sw DBODY
.model DBODY D(Is=1n N=1 Rs=.001 Cjo=1n)
.step param CASE 0 53 1
.tran 0 1m 0 100n uic
.options plotwinsize=0 reltol=1e-5 vntol=1n
.meas TRAN vout_peak MAX V(out)
.meas TRAN blocked_final FIND V(blocked) AT=1m
.meas TRAN iload_final FIND I(VSENSE) AT=1m
.meas TRAN vout_final FIND V(out) AT=1m
.save V(out) V(bus) V(blocked) I(VSENSE) I(LFAULT)
.end
'''
(S/'local_energy_load_ovp.cir').write_text(base)
# A deliberately separate engineering hypothesis; no resistor is placed yet.
(S/'local_energy_load_ovp_bleeder.cir').write_text(base.replace('RFEEDBACK out 0 104.2k','RFEEDBACK out 0 104.2k\nRBLEED out 0 22'))
smoke=json.loads((O/'load_ovp_smoke.json').read_text());assert smoke['status']=='completed'
assert not smoke.get('warnings') and not smoke.get('observations') and not smoke.get('failed_measurements')
meas=lambda key:smoke['measurements'][key]['values'][0]
assert abs(meas('trip_to_block')-1e-6)<5e-9
assert abs(meas('held_off_at6p5'))<1e-9
assert abs(meas('restarted_below6p25')-200/6.1)<2e-6
assert abs(meas('remains_on_at6p3')-200/6.3)<2e-6
cmax=.15552;rnom=22.;rmax=rnom*1.05;rmin=rnom*.95
report=dict(scope=__doc__.strip(),load_OVP_behavior_smoke_pass=True,
    smoke_trip_to_block_s=meas('trip_to_block'),cases_per_fault_deck=54,
    load_withstand_voltage_V=8,load_withstand_duration_s=1,
    proposed_bleeder=dict(placed_in_schematic_or_PCB=False,nominal_ohm=rnom,tolerance_fraction=.05,
        rated_power_selection_target_W=5,output_bank_maximum_assumed_F=cmax,
        source_fully_isolated_assumption=True,
        discharge_8_to6p25_worst_RC_s=cmax*rmax*math.log(8/6.25),
        continuous_loss_at6p25_worst_W=6.25**2/rmin,
        maximum_initial_dissipation_at8V_W=8**2/rmin,
        energy_removed_8_to6p25_J=.5*cmax*(8**2-6.25**2),
        existing_divider_only_RC_time_8_to6p25_s=cmax*104200*math.log(8/6.25),
        caveats=['This is an engineering discharge target, not a new user-specified deadline below6.25V.',
                 'Requires complete source isolation, no ongoing injected energy, bounded total external capacitance and a real resistor thermal/life qualification.',
                 'A permanent bleed cannot hold the output below8V if a failed high-side remains supplied.',
                 'Only one withstand point for the load OVP circuit was supplied; no rating above8V or indefinite rating at intermediate fault voltages is inferred.']),
    release='HOLD. Nominal load behavior modeled; converter protection, tolerances, exact controller model and full fault bounds remain open.')
(O/'load_ovp_analysis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
