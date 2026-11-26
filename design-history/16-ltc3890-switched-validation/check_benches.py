"""Verify generated model pin maps and the six-phase clock/control topology."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parent
cases=json.loads((ROOT/'results/cases.json').read_text())
provenance=json.loads((ROOT/'results/provenance.json').read_text())
assert hashlib.sha256(Path(provenance['model_path']).read_bytes()).hexdigest()==provenance['sha256']
checks=[]
for c in cases:
    path=ROOT/c['file'];text=path.read_text();lines=text.splitlines()
    controls=[x.split() for x in lines if x.startswith('XU')]
    assert len(controls)==3
    for ic,tokens in enumerate(controls):
        assert len(tokens)==34 and tokens[-1]=='LTC3890'
        pins=dict(zip(provenance['port_order'],tokens[1:-1]))
        assert pins['PLLIN/Mode']==f'sync{ic}' and pins['CLKOUT']==f'sync{ic+1}'
        assert pins['PHASEMD']=='0'
        assert pins['Ith1']==pins['Ith2']=='ith'
        assert pins['Vfb1']==pins['Vfb2']=='fb'
        assert pins['Track/SS1']==pins['Track/SS2']=='ss'
        assert pins['Sense1-']==pins['Sense2-']=='out'
        assert pins['Sense1+']==f'csf{2*ic+1}' and pins['Sense2+']==f'csf{2*ic+2}'
        assert pins['EXTVcc']=='aux' and pins['INTVcc']==f'ivcc{ic}'
    assert sum(x.startswith('Vmaster ') for x in lines)==1
    assert sum(x.startswith('Dbypass') for x in lines)==3
    assert sum(x.startswith('VISH') for x in lines)==6
    assert hashlib.sha256(path.read_bytes()).hexdigest()==c['sha256']
    checks.append(dict(name=c['name'],sha256=c['sha256'],controller_instances=3,
                       pin_clock_shared_control_kelvin_assertions_pass=True))
(ROOT/'results/connectivity_checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print(f'{len(checks)} benches: model hash, pin maps, shared control, clock chain and branch probes verified.')
