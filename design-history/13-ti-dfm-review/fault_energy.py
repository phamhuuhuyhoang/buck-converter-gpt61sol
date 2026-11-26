"""Before-placement HS-short energy screen and executable LTspice cases.

No claim of full-converter fault qualification: the bench supply is disconnected
at fault inception, other phases contribute no energy, and parasitics are a
parameter screen. This asks whether local stored energy can still overvolt the
output after ideal source interruption. It does not design an OVP circuit.
"""
from pathlib import Path
import csv, itertools, json, math
R=Path(__file__).resolve().parents[2]; O=R/'design-history/13-ti-dfm-review/results'; S=R/'design-history/13-ti-dfm-review/spice'
O.mkdir(parents=True,exist_ok=True); S.mkdir(parents=True,exist_ok=True)
rows=[]
for case,(vin,ci,co,res) in enumerate(itertools.product(
    [20.925,24.075],[.001056,.001584,.001872],[.0663552,.10368,.15552],[.0006,.003,.01])):
    v0=6.4375
    rows.append(dict(case=case,Vin_V=vin,Cin_F=ci,Cout_F=co,Rseries_ohm=res,
                     input_energy_J=.5*ci*vin**2,
                     output_energy_headroom_to6p5V_J=.5*co*(6.5**2-v0**2),
                     lossless_energy_ceiling_V=math.sqrt(v0**2+ci/co*vin**2),
                     unclamped_two_capacitor_lossless_peak_V=v0+2*ci/(ci+co)*(vin-v0)))
with (O/'fault_energy_cases.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
def table(name):
    return 'table(CASE,'+','.join(str(q) for r in rows for q in (r['case'],r[name]))+')'
deck=f'''* Local-energy HS-short screen. NOT a full LM5143 converter model.
* Failed HS switch is a short. All external source drive is removed at t=0.
* Other phases contribute zero energy: not a full-system upper/lower bound.
* COUT starts at the allowed ramp-band maximum. Inductor initial current is zero.
* Diode is a generic low-side body-diode clamp, not a vendor-qualified model.
.param CASE=0
.param VIN0={table('Vin_V')}
.param CIN0={table('Cin_F')}
.param COUT0={table('Cout_F')}
.param RS={table('Rseries_ohm')}
CIN bus 0 {{CIN0}} IC={{VIN0}}
RFAULT bus sw {{RS}}
LFAULT sw out 1.2u IC=0
COUT out 0 {{COUT0}} IC=6.4375
BLOAD out 0 I=if(V(out)>2,200/V(out),0)
DCLAMP 0 sw DBODY
.model DBODY D(Is=1n N=1 Rs=.001 Cjo=1n)
.step param CASE 0 {len(rows)-1} 1
.tran 0 1m 0 500n uic
.options plotwinsize=0 reltol=1e-5
.meas TRAN vout_peak MAX V(out)
.meas TRAN input_energy_initial PARAM .5*CIN0*VIN0*VIN0
.save V(bus) V(out) I(LFAULT) I(BLOAD)
.end
'''
(S/'local_energy_hs_short.cir').write_text(deck)
summary=dict(scope=__doc__.strip(),cases=len(rows),
    initial_output_V=6.4375,constant_power_load_W=200,
    input_energy_range_J=[min(q['input_energy_J'] for q in rows),max(q['input_energy_J'] for q in rows)],
    energy_to_raise_output_to6p5V_range_J=[min(q['output_energy_headroom_to6p5V_J'] for q in rows),max(q['output_energy_headroom_to6p5V_J'] for q in rows)],
    ideal_active_supply_energy_3kW_10us_J=.03,
    bench_output_capacitor_energy_J=None,
    assumptions=['Input six220uF bulk caps +/-20%; maximum includes24x10uF MLCC at +20%. No MLCC credited at minimum.',
                 'Output48x2700uF: minimum includes0.8 tolerance,0.8 cold factor,0.8 life factor; intermediate0.8 tolerance; maximum1.2 tolerance. Cold/life factors are selection targets, not qualified guarantees.',
                 'Series resistance sweep0.6/3/10mohm; includes a screen at nominal shunt resistance alone, not extracted total impedance.',
                 'No active source or bench output capacitance remains in this model. Supply3kW/150A limits and10us disable do not bound stored charge.',
                 '6.5V is an illustrative fault-screen level, NOT a user-approved maximum fault voltage or OVP threshold.'],
    manufacturer_shutdown_findings=dict(
        EN_low_with_external_SYNC_is_not_low_IQ_shutdown=True,
        source='TI LM5143A-Q1 SNVSCC1 pin descriptions EN1/EN2 and section9.3.3',
        VIN_greater_than_VCCX_required_all_conditions=True,
        present_circuit_cannot_claim_7uA_VIN_current_during_fault_while_SYNC_remains=True),
    before_placement_decision='Do not size VIN holdup using the7uA shutdown limit unless SYNC is positively stopped. Design gated/discharged VCCX, hardware EN inhibit and SYNC inhibition together.',
    release='HOLD: fault voltage/duration acceptance, protection topology, device SOA and bounded timing are not established.')
(O/'fault_energy_analysis.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
