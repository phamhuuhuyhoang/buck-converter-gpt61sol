"""Collect executed MCP results without promoting functional passes to release."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'


def read(name):
    p=OUT/name
    return json.loads(p.read_text()) if p.exists() else None


def summarize():
    cases=read('cases.json');rows=[]
    for c in cases:
        name=c['name'];run=read(name+'_run.json')
        if not run:
            rows.append({'name':name,'status':'not completed'})
            continue
        row={'name':name,'status':run.get('status'),'job_id':run.get('job_id'),
             'simulation_range_s':run.get('range'),
             'requested_deck_sha256':c['sha256']}
        if run.get('status')!='completed':
            rows.append(row)
            continue
        meas=run['measurements'];means=[meas[f'i{k}']['values'][0] for k in range(1,7)]
        mean=sum(means)/6
        row.update(final_V=meas['vfinal']['values'][0],ripple_V_pp=meas['vpp']['values'][0],
                   phase_mean_A=means,
                   max_phase_mean_deviation_pct=100*max(abs(x/mean-1) for x in means),
                   final_voltage_screen_pass=6.125<=meas['vfinal']['values'][0]<=6.375,
                   failed_measurements=run.get('failed_measurements',[]),
                   warnings=run.get('warnings',[]))
        row['phase_sharing_5pct_engineering_screen_pass']=row['max_phase_mean_deviation_pct']<=5
        seq=read(name+'_sequence_metrics.json')
        if seq:
            row['startup_peak_V']=seq['startup_peak_V']
            row['ramp_voltage_min_V']=min(e['V_min'] for e in seq['events'])
            row['ramp_voltage_max_V']=max(e['V_max'] for e in seq['events'])
            row['all_ramps_dynamic_band_pass']=all(e['dynamic_band_pass'] for e in seq['events'])
            row['all_ramps_settled100us_pass']=all(e.get('settled_100us_pass',False) for e in seq['events'])
            row['all_ramps_slew_screen_pass']=all(e['slew_screen_pass'] for e in seq['events'])
            st=[e.get('settling_us_by_static_reserve_fraction',{}).get('.018',e.get('settling_us_by_static_reserve_fraction',{}).get('0.018')) for e in seq['events']]
            row['settling_us_with_1p8pct_reserve']=st
            row['settled100us_with_1p8pct_reserve_pass']=all(x is not None and x<=100 for x in st)
        clk=read(name+'_clock_metrics.json')
        if clk:
            row['switch_frequency_Hz']=clk['frequency_Hz']
            row['phase_deg']=clk['phase_deg_by_physical_phase']
            row['six_phase_clock_screen_pass']=clk['six_phase_5degree_screen_pass']
        rows.append(row)
    result={'cases':rows,
            'all_requested_cases_completed':all(r['status']=='completed' for r in rows),
            'scope':'Manufacturer-macro functional tests with ideal power switches; not design qualification',
            'PCB_controller_changed':False,'loop_gain_phase_margin_verified':False,
            'controller_process_temperature_corners_verified':False,
            'source_fault_load_OVP_restart_qualified':False,
            'fabrication_release':'HOLD'}
    (OUT/'validation_summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    summarize()
