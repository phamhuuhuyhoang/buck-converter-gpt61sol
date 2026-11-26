"""Reconcile the measured load/fault runs; never count them as a controller run."""
from pathlib import Path
import csv,hashlib,json,math
import bisect
R=Path(__file__).resolve().parents[2];D=R/'design-history/14-load-ovp-and-ti-models';O=D/'results'
for path,sha in json.loads((O/'executed_load_sources.json').read_text()).items():
    assert hashlib.sha256((R/path).read_bytes()).hexdigest()==sha,'Saved load simulation is stale: '+path
rows=list(csv.DictReader((R/'design-history/13-ti-dfm-review/results/fault_energy_cases.csv').open()))
old=json.loads((R/'design-history/13-ti-dfm-review/results/ltspice_local_energy.json').read_text())['measurements']['vout_peak']['values']
summary={};merged=[]
smoke=json.loads((O/'load_ovp_slew_smoke.json').read_text())
assert smoke['status']=='completed' and not any(smoke.get(k) for k in ['errors','warnings','observations','failed_measurements'])
for key,expected in [('initial_current',32),('high_current',288),('low_current',32),('blocked_current',0),('restarted_current',32)]:
    assert abs(smoke['measurements'][key]['values'][0]-expected)<1e-6
export=json.loads((O/'slew_waveform_export.json').read_text())
path=Path(export['path']);path=path if path.exists() else O/'waveforms'/path.name
samples=list(csv.DictReader(path.open()));assert len(samples)==export['row_count']
t=[float(q['time_s']) for q in samples];i=[float(q['I(VSENSE)']) for q in samples]
assert all(b>a for a,b in zip(t,t[1:]))
def interp(x):
    k=bisect.bisect_left(t,x);assert 0<k<len(t)
    return i[k-1]+(i[k]-i[k-1])*(x-t[k-1])/(t[k]-t[k-1])
# Resample at100ns to avoid magnifying single-precision waveform quantization
# across tiny adaptive solver time steps. This measures normal load ramps only.
grid=[96e-6+k*100e-9 for k in range(2331)];values=[interp(x) for x in grid]
slopes=[(b-a)/.1 for a,b in zip(values,values[1:])] # A/us
assert max(slopes)<=3.502 and min(slopes)>=-3.502
slewcheck=dict(nominal_load_model_smoke_pass=True,saved_samples=len(samples),finite_difference_window_ns=100,
               maximum_observed_A_per_us=max(slopes),minimum_observed_A_per_us=min(slopes),
               single_precision_and_solver_comparison_tolerance_A_per_us=.002,
               normal_state_equation_limit_A_per_us=3.5,
               note='Load-model test only. OVP interruption intentionally bypasses normal slew; this is not controller performance or physical-load qualification.')
(O/'normal_load_slew_verification.json').write_text(json.dumps(slewcheck,indent=2)+'\n')
for name in ['local_energy_load_ovp','local_energy_load_ovp_bleeder']:
    d=json.loads((O/(name+'_ltspice.json')).read_text())
    assert d['status']=='completed' and d['step_count']==len(rows)==54
    assert not any(d.get(k) for k in ['errors','warnings','observations','failed_measurements'])
    m=d['measurements'];peak=m['vout_peak']['values'];blocked=m['blocked_final']['values'];iload=m['iload_final']['values'];end=m['vout_final']['values']
    assert all(len(v)==54 for v in [peak,blocked,iload,end])
    for q,v,b,i,ve in zip(rows,peak,blocked,iload,end):
        assert 6.4375<v<float(q['lossless_energy_ceiling_V'])
        assert (b>.5)==(v>7),'OVP final state is inconsistent with excursion'
        if b>.5:assert abs(i)<1e-8
        else:assert abs(i-200/ve)<1e-4
        merged.append(dict(study=name,**q,output_peak_V=v,blocked_at1ms=b>.5,load_current_at1ms_A=i,output_at1ms_V=ve))
    summary[name]=dict(cases=54,peak_range_V=[min(peak),max(peak)],OVP_activated_cases=sum(v>.5 for v in blocked),
        maximum_peak_case=peak.index(max(peak)),cases_below8V=sum(v<8 for v in peak),
        energy_ceiling_check_pass=True,post_OVP_zero_current_check_pass=True,
        largest_increase_over_historical_always_on_load_V=max(x-y for x,y in zip(peak,old)),
        controller_model_used=False,study_duration_s=.001)
with (O/'load_fault_cases.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=merged[0],lineterminator='\n');w.writeheader();w.writerows(merged)
vendor=json.loads((O/'vendor_bench_register.json').read_text())
assert vendor['physical_pin_mapping_checks']==123 and not vendor['exact_part_match'] and not vendor['manufacturer_model_executed']
board=R/'design-history/kicad/layout_review/buck_integrated.kicad_pcb'
assert hashlib.sha256(board.read_bytes()).hexdigest()=='b197f52f734691a4260a7abb42aea29b42c98e4e0c29e234272463ffb5129ace'
out=dict(load_fault_runs=summary,PCB_and_schematic_electrical_ECO_applied=False,
         nominal_normal_load_slew_model_check=slewcheck,
         source_PCB_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),
         exact_controller_manufacturer_transient_requirement_satisfied=False,
         exact_controller_model_or_TI_equivalence_confirmed=False,
         note='108 nominal-interface local-energy cases pass their isolated8V voltage screen. No claim of full-system8V/1s withstand, real controller behavior, worst-case trip timing, input isolation or restart qualification.',
         release='HOLD')
(O/'verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
