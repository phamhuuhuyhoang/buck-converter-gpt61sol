"""Prepare the requested10ms steady-state TI-macro current capture.

Public macro remains the LM5143 PSpice family reference, not exact-part-approved
LM5143A-Q1. This script does not substitute an authored controller or make plots.
"""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=R/'design-history/15-steady-state-test-plan';S=D/'spice';O=D/'results'
S.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
src=R/'design-history/14-load-ovp-and-ti-models/spice/family_reference_startup_nom.cir'
model=R/'design-history/14-load-ovp-and-ti-models/vendor/LM5143_TRANS.LIB';module=R/'design-history/14-load-ovp-and-ti-models/spice/load_ovp_slew.inc'
p=json.loads((R/'design-history/14-load-ovp-and-ti-models/results/ti_model_provenance.json').read_text())
assert hashlib.sha256(model.read_bytes()).hexdigest()==p['model_sha256']
text=src.read_text();text=text.replace('* TI MANUFACTURER MACRO FAMILY REFERENCE / startup_nom','* Requested10ms steady-state capture: TI LM5143 PSpice family reference ONLY')
text=text.replace('.LIB "../vendor/LM5143_TRANS.LIB"','.LIB "'+str(model)+'"')
text=text.replace('.INCLUDE "load_ovp_slew.inc"','.INCLUDE "'+str(module)+'"')
text=text.replace('* Not executed/validated; requires a compatible PSpice engine and model coverage review.','* No controller results yet; available public macro requires PSpice and TI exact-part coverage approval.')
for i in [1,2]:
    old=f'S_QH{i} VIN_PROTECTED SW{i} GH{i} SW{i} PWR_H'
    assert text.count(old)==1
    text=text.replace(old,f'VISH{i} VIN_PROTECTED HS_DRAIN{i} 0\nS_QH{i} HS_DRAIN{i} SW{i} GH{i} SW{i} PWR_H')
    old=f'D_QH{i} SW{i} VIN_PROTECTED DBODY';assert old in text
    text=text.replace(old,f'D_QH{i} SW{i} HS_DRAIN{i} DBODY')
# Keep the genuine startup path, vendor parameterMODE=0 and physical MODE straps.
# Startup is not fabricated with guessed internal model states. The first100ms
# warm up the circuit; the saved window is100..110ms, exactly10ms at constant load.
lines=[q for q in text.splitlines() if not q.upper().startswith(('.TRAN','.MEAS','.PROBE','VPOWER','.END'))]
lines += [
 '* Analysis defaults (not additional user product requirements): Vin22.5V,load2kW.',
 '* Assumed load engagement at80..81ms; assess steady state before interpreting the capture.',
 '* I(VISH1/2) is total modeled HS branch current (channel+body diode), VIN towardSW.',
 '* A node has no unique current; this explicitly defines the requested switch current.',
 'VPOWER LOAD_POWER 0 PWL(0 0 80m 0 81m 2000 110m 2000)',
 '.TRAN 100n 110m 100m 50n',
 '.PROBE V(VOUT) V(LOAD_BLOCKED) V(SW1) V(SW2) I(VLOAD) I(VISH1) I(VISH2) '+ ' '.join(f'I(L{i})' for i in range(1,7)),
 '.MEAS TRAN VOUT_START AVG V(VOUT) FROM=100m TO=100.8m',
 '.MEAS TRAN VOUT_END AVG V(VOUT) FROM=109.2m TO=110m',
 '.MEAS TRAN VOUT_MIN MIN V(VOUT) FROM=100m TO=110m',
 '.MEAS TRAN VOUT_MAX MAX V(VOUT) FROM=100m TO=110m',
 '.MEAS TRAN LOAD_MEAN AVG I(VLOAD) FROM=100m TO=110m']
for i in [1,2]:
    lines += [
     f'.MEAS TRAN IL{i}_START AVG I(L{i}) FROM=100m TO=100.8m',
     f'.MEAS TRAN IL{i}_END AVG I(L{i}) FROM=109.2m TO=110m',
     f'.MEAS TRAN IL{i}_MEAN AVG I(L{i}) FROM=100m TO=110m',
     f'.MEAS TRAN IL{i}_RMS RMS I(L{i}) FROM=100m TO=110m',
     f'.MEAS TRAN IL{i}_MIN MIN I(L{i}) FROM=100m TO=110m',
     f'.MEAS TRAN IL{i}_MAX MAX I(L{i}) FROM=100m TO=110m',
     f'.MEAS TRAN ISH{i}_MEAN AVG I(VISH{i}) FROM=100m TO=110m',
     f'.MEAS TRAN ISH{i}_RMS RMS I(VISH{i}) FROM=100m TO=110m']
lines += ['.END']
target=S/'ti_family_steady_10ms.cir';target.write_text('\n'.join(lines)+'\n')
assert target.read_text().count('LM5143_TRANS PARAMS: MODE=0')==3
record=dict(request='10ms steady-state transient; phase1/2 inductor and switch-node currents',
    circuit=str(target.relative_to(R)),deck_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
    controller_model='TI LM5143_TRANS manufacturer macro',fitted_controller='LM5143A-Q1',
    exact_part_equivalence_approved=False,model_sha256=p['model_sha256'],
    assumptions={'input_V':22.5,'constant_power_load_W':2000,'ideal_MOSFET_switches':True,'load_engagement_s':[.080,.081]},
    startup_model_parameter_MODE=0,warmup_s=.100,capture_start_s=.100,capture_end_s=.110,capture_duration_s=.010,maximum_step_s=50e-9,
    requested_plot_signals=['I(L1)','I(L2)','I(VISH1)','I(VISH2)'],
    high_side_current_definition='Positive fromVIN_PROTECTED into the phase HS drain; includes its modeled switch-channel and body-diode currents. It is not a sum of all SW-node branch currents.',
    intended_plot_windows={'overview_s':[.100,.110],'switching_detail_s':[.10996,.110]},
    steadiness_checks_required=['Output stays within6.125..6.375V and OVP stays clear.',
        'Compare first/last100-cycle mean voltage and inductor currents; extend warmup if not settled.',
        'Inspect phase1/2 edge separation, all6phase mean current sharing and output/load power before accepting results.'],
    manufacturer_controller_executed=False,plots_generated=False,
    release='HOLD; no synthetic/ideal-controller curves are substituted for the required manufacturer-model run.')
(O/'capture_request.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps(record,indent=2))
