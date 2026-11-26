"""Assembly/CAM round-trip registers; never change the design PCB.

IPC-D-356 uses six-character references and seventeen-character net names.
Native truncation would collide for RGOFFLA1/RGOFFLA2, CIBULK1/CIBULK2, etc.
Export that netlist from an otherwise identical temporary aliased board, with an
explicit reversible map. Gerbers and placement files retain the original names.
"""
from pathlib import Path
import os
import csv, hashlib, json, re, sys
import pcbnew as p
R=Path(__file__).resolve().parents[2]; D=Path(os.environ.get('BUCK_TI_DFM_DIR', R/'manufacturing/dfm_review'))
b=p.LoadBoard(str(R/'design-history/kicad/layout_review/buck_integrated.kicad_pcb'))
parts={q['reference']:q for q in csv.DictReader((R/'design-history/kicad/layout_review/review_bom.csv').open())}
fps={f.GetReference():f for f in b.GetFootprints()}
assert set(fps)==set(parts)|{'MH1','MH2','MH3','MH4'}
positions=list(csv.DictReader((D/'assembly/native_all_positions.csv').open()))
assert len({q['Ref'] for q in positions})==len(positions)
expected_pos={ref for ref,f in fps.items() if not f.IsExcludedFromPosFiles()}
assert {q['Ref'] for q in positions}==expected_pos
for q in positions:
    f=fps[q['Ref']]
    assert q['Val']==f.GetValue()
    assert abs(float(q['PosX'])-p.ToMM(f.GetPosition().x))<1e-6
    assert abs(float(q['PosY'])+p.ToMM(f.GetPosition().y))<1e-6
    assert abs((float(q['Rot'])-f.GetOrientationDegrees()+180)%360-180)<1e-6
    assert q['Side']==('top' if f.GetLayer()==p.F_Cu else 'bottom')
    q['AssemblyClass']='POWER_INTERFACE_LANDING' if q['Ref'] in {'JIN1','JIN2','JOUTP1','JOUTP2','JOUTN1','JOUTN2'} else 'THT' if any(a.GetDrillSize().x for a in f.Pads()) else 'SMT'
def write_csv(path, rows, fields=None):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
write_csv(D/'assembly/placement_register.csv',positions)
write_csv(D/'assembly/smt_positions.csv',[q for q in positions if q['AssemblyClass']=='SMT'])
write_csv(D/'assembly/manual_assembly_register.csv',[q for q in positions if q['AssemblyClass']!='SMT'])
aliases={ref:ref for ref in fps}; used=set(aliases.values())
for i,ref in enumerate(sorted(r for r in fps if len(r)>6),1):
    alias='Z'+str(i).zfill(5);assert alias not in used
    aliases[ref]=alias;used.add(alias)
assert len(set(aliases.values()))==len(aliases)
nets={n.GetNetname():n for n in b.GetNetsByNetcode().values() if n.GetNetname()}
netaliases={n:n for n in nets}
for i,name in enumerate(sorted(n for n in nets if len(n)>17 or not re.fullmatch('[A-Z0-9_]+',n)),1):
    alias='TESTNET'+str(i).zfill(5);assert alias not in nets
    netaliases[name]=alias
physical=[]
for ref,f in fps.items():
    for a in f.Pads():
        if not a.GetNumber() and not a.GetDrillSize().x:continue
        physical.append(dict(reference=ref,IPC_reference=aliases[ref],pin=a.GetNumber(),net=a.GetNetname(),
                             IPC_net=netaliases.get(a.GetNetname(),a.GetNetname()) or 'N/C',
                             x_mm=p.ToMM(a.GetPosition().x),y_mm=-p.ToMM(a.GetPosition().y),
                             drill_mm=p.ToMM(a.GetDrillSize().x),type='NPTH' if a.GetAttribute()==p.PAD_ATTRIB_NPTH else 'pad'))
for t in b.GetTracks():
    if isinstance(t,p.PCB_VIA):
        physical.append(dict(reference='VIA',IPC_reference='VIA',pin='',net=t.GetNetname(),IPC_net=netaliases[t.GetNetname()],
                             x_mm=p.ToMM(t.GetPosition().x),y_mm=-p.ToMM(t.GetPosition().y),drill_mm=p.ToMM(t.GetDrillValue()),type='via'))
(D/'assembly/cam_physical_register.json').write_text(json.dumps(physical,indent=2)+'\n')
write_csv(D/'assembly/ipcd356_reference_aliases.csv',[dict(reference=k,IPC_reference=v) for k,v in sorted(aliases.items())])
write_csv(D/'assembly/ipcd356_net_aliases.csv',[dict(net=k,IPC_net=v) for k,v in sorted(netaliases.items())])
for ref,f in fps.items():f.SetReference(aliases[ref])
for name,n in nets.items():n.SetNetname(netaliases[name])
target=Path(sys.argv[1]);p.SaveBoard(str(target),b)
summary=dict(source_PCB_sha256=hashlib.sha256((R/'design-history/kicad/layout_review/buck_integrated.kicad_pcb').read_bytes()).hexdigest(),
             native_position_rows=len(positions),SMT_rows=sum(q['AssemblyClass']=='SMT' for q in positions),
             THT_rows=sum(q['AssemblyClass']=='THT' for q in positions),
             power_interface_landing_rows=sum(q['AssemblyClass']=='POWER_INTERFACE_LANDING' for q in positions),
             excluded_position_references=sorted(set(fps)-expected_pos),
             all_position_values_X_Y_rotations_sides_match_PCB=True,
             reference_alias_count=sum(k!=v for k,v in aliases.items()),net_alias_count=sum(k!=v for k,v in netaliases.items()),
             machine_rotation_and_pickup_origin_approval=False,
             note='CAD placements verified; machine-specific angle/bottom-side transform and pickup origins remain unqualified. Power landing pads have no selected fitted hardware. ExcludedJAUX1/2 are bare AUX test pads; mounting holes are not placed parts.')
(D/'assembly/placement_checks.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
