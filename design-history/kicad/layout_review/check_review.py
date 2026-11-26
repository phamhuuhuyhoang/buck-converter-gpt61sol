"""Independent exported-schematic/physical-pad parity and review metrics; no electrical qualification."""
from pathlib import Path
import pcbnew as p,xml.etree.ElementTree as E,json,collections,re,math,hashlib
R=Path(__file__).resolve().parent;e=E.parse(R/'buck_integrated.net').getroot();components={c.attrib['ref']:c for c in e.findall('./components/comp')};pn={}
for n in e.findall('./nets/net'):
 for q in n.findall('node'):pn[(q.attrib['ref'],q.attrib['pin'])]=n.attrib['name']
b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};assert len(components)==283
assert set(fps)==set(components)|{'MH1','MH2','MH3','MH4'}
root=json.loads((R/'design_map.json').read_text())['root_uuid'];checks=0
for ref,c in components.items():
 f=fps[ref];expected=c.findtext('footprint');assert str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())==expected,(ref,str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName()),expected)
 assert f.GetValue()==c.findtext('value'),('PCB/schematic value mismatch',ref,f.GetValue(),c.findtext('value'))
 expectedpath='/'+root+c.find('sheetpath').attrib['tstamps']+c.findtext('tstamps');assert f.GetPath().AsString()==expectedpath,(ref,f.GetPath().AsString(),expectedpath)
 realnums={a.GetNumber()for a in f.Pads()if a.GetNumber()};symnums={a.attrib['num']for a in c.findall('./units/unit/pins/pin')};assert realnums==symnums,(ref,realnums,symnums)
 for a in f.Pads():
  if not a.GetNumber():continue
  expect=pn.get((ref,a.GetNumber()))
  if expect:assert a.GetNetname()==expect,(ref,a.GetNumber(),a.GetNetname(),expect)
  else:assert a.GetNetname().startswith('unconnected-'),(ref,a.GetNumber(),a.GetNetname())
  checks+=1
for n in range(1,7):
 assert pn[('RVS'+str(n),'1')]=='VOUT';assert pn[('RVS'+str(n),'2')]=='VOUTSNS'+str(n)
 ic=(n+1)//2;pin=26 if n%2 else 5
 assert pn[('U'+str(ic),str(pin))]=='VOUTSNS'+str(n)
 assert pn[('CCS'+str(n),'2')]=='VOUTSNS'+str(n)
 assert pn[('RCS'+str(n),'1')]=='CS'+str(n)+'_KELVIN'
for n in range(1,49):assert pn[('COUT'+str(n),'1')]=='VOUT'and pn[('COUT'+str(n),'2')]=='PGND'
assert pn[('RFBV1','1')]=='VOUT'and pn[('RFBV1','2')]=='VOUT_FB';assert pn[('RFBT1','1')]=='VOUT_FB'
assert pn[('JAUX1','1')]=='VIN_RAW'and pn[('JIN1','1')]=='VIN_PROTECTED'
erc=json.loads((R/'erc.json').read_text());ev=[v for s in erc['sheets']for v in s['violations']];assert not ev
widths=collections.defaultdict(float);gate=collections.defaultdict(lambda:{'length_mm':0,'min_width_mm':99,'max_width_mm':0,'vias':0})
for t in b.GetTracks():
 name=t.GetNetname()
 if re.fullmatch(r'(TG|BG|GH|GL|HOL|LOL|BOOST)\d+[AB]?',name):
  if isinstance(t,p.PCB_VIA):gate[name]['vias']+=1
  else:
   w=p.ToMM(t.GetWidth());gate[name]['length_mm']+=p.ToMM(t.GetLength());gate[name]['min_width_mm']=min(gate[name]['min_width_mm'],w);gate[name]['max_width_mm']=max(gate[name]['max_width_mm'],w)
 if not isinstance(t,p.PCB_VIA):widths[str(p.ToMM(t.GetWidth()))]+=p.ToMM(t.GetLength())
project=json.loads((R/'buck_integrated.kicad_pro').read_text());exclusions=project['board']['design_settings'].get('drc_exclusions',[]);assert not exclusions,'DRC exclusions require separate review'
drcpath=R/'drc.json';drc=json.loads(drcpath.read_text())if drcpath.exists()else None
summary={'electrical_schematic_items':len(components),'PCB_footprints':len(fps),'non_BOM_mounting_holes':4,'physical_pad_net_checks':checks,'physical_component_value_checks':len(components),'footprint_pin_sets_match_schematic':True,'all_component_paths_match_schematic':True,'output_bank_polarity_convention_checked':True,'six_quiet_negative_sense_nets_checked':True,'terminal_feedback_boundary_checked':True,'external_power_boundaries_distinct':True,'schematic_sheets':len(erc['sheets']),'ERC_violations':len(ev),'copper_layers':b.GetCopperLayerCount(),'segments_and_vias':len(list(b.GetTracks())),'zones':len(list(b.Zones())),'microvias':sum(isinstance(t,p.PCB_VIA)and t.GetViaType()==p.VIATYPE_MICROVIA for t in b.GetTracks()),'microvia_layer_pairs':dict(collections.Counter(str(t.TopLayer())+'-'+str(t.BottomLayer())for t in b.GetTracks()if isinstance(t,p.PCB_VIA)and t.GetViaType()==p.VIATYPE_MICROVIA)),'track_length_mm_by_width':dict(widths),'gate_route_metrics':dict(gate),'DRC_exclusions_count':len(exclusions),'DRC_violations_by_type':dict(collections.Counter(v['type']for v in drc['violations']))if drc else None,'DRC_unconnected_items':len(drc.get('unconnected_items',[]))if drc else None,'DRC_schematic_parity_count':len(drc.get('schematic_parity',[]))if drc else None,'release':'HOLD','qualification':'No gate-loop/current/thermal/transient/source/EMI or manufacturing qualification is implied by geometric/parity checks.'}
via_audit=json.loads((R.parents[2]/'design-history/08-conventional-vias/results/conventional_via_audit.json').read_text())
assert via_audit['board_sha256']==hashlib.sha256((R/'buck_integrated.kicad_pcb').read_bytes()).hexdigest(), 'Via audit is stale'
assert summary['microvias']==0 and via_audit['micro_blind_buried_vias']==0 and via_audit['via_in_pad_count']==0
assert via_audit['filled_or_capped_vias']==0 and via_audit['all_tented']
summary['conventional_via_audit']={k:v for k,v in via_audit.items()if k not in ['vias','method']}
(R/'review_checks.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items()if k not in ['track_length_mm_by_width','gate_route_metrics']},indent=2))
