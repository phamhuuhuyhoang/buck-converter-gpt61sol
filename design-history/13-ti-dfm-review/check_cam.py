"""Verify exported CAM identities, coordinates, drill hits and Gerber layers.

This is an export consistency check, not an independent CAM connectivity solve,
an IPC acceptance inspection, a fabricator DFM approval or assembly qualification.
"""
from pathlib import Path
import os
import collections, csv, hashlib, json, math, re
R=Path(__file__).resolve().parents[2];D=Path(os.environ.get('BUCK_TI_DFM_DIR', R/'manufacturing/dfm_review'))
physical=json.loads((D/'assembly/cam_physical_register.json').read_text())
bykey=collections.defaultdict(list)
for q in physical:bykey[(q['IPC_reference'],q['pin'])].append(q)
seen=set();counts=collections.Counter();matched=[]
lines=(D/'buck_integrated.d356').read_text().splitlines()
assert lines[:2]==['P  CODE 00','P  UNITS CUST 0'] and lines[-1]=='999'
for line in lines:
    if line[:3] not in ['317','327','367']:continue
    net,ref,pin=line[3:20].strip(),line[20:26].strip(),line[27:31].strip()
    m=re.search(r'X([+-]\d{6})Y([+-]\d{6})',line);assert m,line
    x,y=[int(q)*.00254 for q in m.groups()]
    candidates=bykey[(ref,pin)]
    matches=[q for q in candidates if abs(q['x_mm']-x)<=.00255 and abs(q['y_mm']-y)<=.00255 and q['IPC_net']==net]
    assert matches,('IPC identity/coordinate/net mismatch',ref,pin,net,x,y)
    q=min(matches,key=lambda q:math.hypot(q['x_mm']-x,q['y_mm']-y))
    ident=(q['reference'],q['pin'],q['x_mm'],q['y_mm'])
    assert ident not in seen,('Duplicate IPC pad/via record',ident)
    seen.add(ident);counts[q['type']]+=1;matched.append(q)
expected=physical
assert len(matched)==len(expected),(len(matched),len(expected))
assert counts['via']==480
for plated,expected_count in [('PTH',618),('NPTH',4)]:
    text=(D/'drill'/('buck_integrated-'+plated+'.drl')).read_text()
    assert 'absolute / metric / decimal' in text
    hits=re.findall(r'^X-?[\d.]+Y-?[\d.]+$',text,re.M)
    assert len(hits)==expected_count,(plated,len(hits))
    tools={int(k):float(v) for k,v in re.findall(r'^T(\d+)C([\d.]+)$',text,re.M)}
    remaining=[q for q in physical if q['drill_mm']>0 and (q['type']=='NPTH')==(plated=='NPTH')]
    current=None
    for line in text.splitlines():
        m=re.fullmatch(r'T(\d+)',line)
        if m:current=int(m[1]);continue
        m=re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)',line)
        if not m:continue
        x,y=map(float,m.groups());assert current in tools
        matches=[q for q in remaining if abs(q['x_mm']-x)<=.00051 and abs(q['y_mm']-y)<=.00051 and abs(q['drill_mm']-tools[current])<.0000011]
        assert len(matches)==1,('Drill hit mismatch',plated,current,x,y)
        remaining.remove(matches[0])
    assert not remaining,('Missing drill hits',plated)
gerbers=list((D/'gerber').glob('*.gbr'));assert len(gerbers)==15
for f in gerbers:
    text=f.read_text();assert '%FSLAX46Y46*%' in text and '%MOMM*%' in text and text.rstrip().endswith('M02*'),f.name
job=json.loads((D/'gerber/buck_integrated-job.gbrjob').read_text())
assert job['GeneralSpecs']['LayerNumber']==8
assert sorted(x['Path'] for x in job['FilesAttributes'])==sorted(f.name for f in gerbers)
for layer in ['F_Cu','In1_Cu','In2_Cu','In3_Cu','In4_Cu','In5_Cu','In6_Cu','B_Cu']:
    text=(D/'gerber'/('buck_integrated-'+layer+'.gbr')).read_text()
    assert '%TF.FileFunction,Copper,' in text
result=dict(board_sha256=hashlib.sha256((R/'design-history/kicad/layout_review/buck_integrated.kicad_pcb').read_bytes()).hexdigest(),
            native_exports_consistent=True,IPC_electrical_pad_records=counts['pad'],IPC_via_records=counts['via'],IPC_NPTH_records=counts['NPTH'],
            IPC_reference_pin_net_X_Y_roundtrip=True,IPC_coordinate_quantization_tolerance_mm=.00255,
            gerber_files=15,copper_layers=8,PTH_drill_hits=618,NPTH_drill_hits=4,all_drill_tool_sizes_and_coordinates_match_PCB=True,Excellon_coordinate_quantization_tolerance_mm=.00051,
            approved_stackup=False,independent_CAM_connectivity_extraction=False,
            limitations='Native job file contains implicit KiCad default FR4/Cu construction, not an approved stackup. CAD round-trip checks do not prove etched Gerber connectivity or board-house capability. Aliases are reversible using assembly/ipcd356_*_aliases.csv.')
(D/'cam_checks.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
