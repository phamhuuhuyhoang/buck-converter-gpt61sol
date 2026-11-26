"""Check actual routed cell subset and process constraints against original schematic net map."""
from pathlib import Path
import pcbnew as p,json,xml.etree.ElementTree as E,math,re,collections,hashlib
R=Path(__file__).resolve().parent;A=R.parents[2]/'design-history/09-controller-cell-rework/results';S=R.parent/'layout_review';b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};pn={}
for n in E.parse(S/'buck_integrated.net').getroot().findall('./nets/net'):
 for a in n.findall('node'):pn[(a.attrib['ref'],a.attrib['pin'])]=n.attrib['name']
checks=0;pads=[a for f in fps.values()for a in f.Pads()if a.GetNumber()]
schematic_values={c.attrib['ref']:c.findtext('value') for c in E.parse(S/'buck_integrated.net').getroot().findall('./components/comp')}
for f in fps.values():
 assert f.GetValue()==schematic_values[f.GetReference()],('PCB/schematic value mismatch',f.GetReference())
 for a in f.Pads():
  if a.GetNumber():assert a.GetNetname()==pn[(f.GetReference(),a.GetNumber())];checks+=1
vrows=[]
for v in b.GetTracks():
 if not isinstance(v,p.PCB_VIA):continue
 assert v.GetViaType()==p.VIATYPE_THROUGH and v.TopLayer()==p.F_Cu and v.BottomLayer()==p.B_Cu
 assert v.GetFillingMode()==p.FILLING_MODE_NOT_FILLED and v.GetCappingMode()==p.CAPPING_MODE_NOT_CAPPED
 assert v.GetFrontTentingMode()==p.TENTING_MODE_TENTED and v.GetBackTentingMode()==p.TENTING_MODE_TENTED
 x,y=p.ToMM(v.GetPosition().x),p.ToMM(v.GetPosition().y);radius=p.ToMM(v.GetWidth(p.F_Cu))/2;gaps=[]
 for a in pads:
  bb=a.GetBoundingBox();dx=max(p.ToMM(bb.GetX())-x,0,x-p.ToMM(bb.GetRight()));dy=max(p.ToMM(bb.GetY())-y,0,y-p.ToMM(bb.GetBottom()));gap=math.hypot(dx,dy)-radius;gaps.append(gap)
 assert min(gaps)>=.1-1e-5,(v.GetNetname(),x,y,min(gaps))
 vrows.append({'uuid':v.m_Uuid.AsString(),'net':v.GetNetname(),'land_mm':2*radius,'drill_mm':p.ToMM(v.GetDrill()),'minimum_pad_gap_mm':min(gaps)})
gate=collections.defaultdict(lambda:{'length_mm':0,'wide_trunk_mm':0,'neck_mm':0,'vias':0});gpat=r'(TG|GH|HOL|BG|LOL|GL)[12][AB]?'
for t in b.GetTracks():
 if not re.fullmatch(gpat,t.GetNetname()):continue
 q=gate[t.GetNetname()]
 if isinstance(t,p.PCB_VIA):q['vias']+=1;continue
 length=p.ToMM(t.GetLength());q['length_mm']+=length;q['wide_trunk_mm'if p.ToMM(t.GetWidth())>=.65-1e-5 else'neck_mm']+=length
base=json.loads((S/'review_checks.json').read_text())['gate_route_metrics'];d=json.loads((R/'drc.json').read_text());gaps=collections.Counter()
for v in d['unconnected_items']:
 name=v['items'][0]['description'].split('[')[1].split(']')[0];gaps[name]+=1
assert not any(re.fullmatch(gpat+'|BOOST[12]|VCC1',n)for n in gaps),'Driver or bootstrap net remains open'
shorts=[v for v in d['violations']if v['type']not in ['track_dangling','via_dangling']];assert not shorts
assert not d['violations']and not d['unconnected_items'],'Cell geometry is not complete'
reserved=[t for t in b.GetTracks()if not isinstance(t,p.PCB_VIA)and((t.GetLayer()in[p.In1_Cu,p.In5_Cu]and t.GetNetname()!='PGND')or(t.GetLayer()==p.In2_Cu and t.GetNetname()!='VIN_PROTECTED'))];assert not reserved,'Signal routing cuts a reserved power plane'
power=json.loads((A/'cell_power_paths.json').read_text());assert len(power['paths'])==10 and not power['failed_paths']
copper=json.loads((A/'copper_audit_cell.json').read_text());assert not copper['acute_outline_features']
old=sum(v['length_mm']for n,v in base.items()if re.fullmatch(gpat,n));new=sum(v['length_mm']for v in gate.values());wide=sum(v['wide_trunk_mm']for v in gate.values())
controls={}
for n,hb,sw in [(1,20,21),(2,11,10)]:
 def pos(ref,num):return next(a.GetPosition()for a in fps[ref].Pads()if a.GetNumber()==str(num))
 def dist(a,z):return math.hypot(p.ToMM(a.x-z.x),p.ToMM(a.y-z.y))
 controls['phase'+str(n)]={'HB_to_boot_cap_pad_mm':dist(pos('U1',hb),pos('CBOOT'+str(n),1)),'SW_to_boot_cap_pad_mm':dist(pos('U1',sw),pos('CBOOT'+str(n),2))}
out={'scope':'55-component isolated controller/two-phase geometry trial; not a standalone converter, full-system schematic parity, power/thermal rating or release.','board_sha256':hashlib.sha256((R/'controller_cell.kicad_pcb').read_bytes()).hexdigest(),'footprints':len(fps),'pad_net_checks_against_original_schematic':checks,'component_value_checks_against_original_schematic':len(fps),'full_system_schematic_parity_claimed':False,'through_vias':len(vrows),'HDI_vias':0,'via_in_pad':0,'filled_capped_vias':0,'minimum_pad_gap_mm':min(q['minimum_pad_gap_mm']for q in vrows),'gate_family_length_old_phases1_2_mm':old,'gate_family_length_trial_mm':new,'gate_family_0p65mm_trunk_fraction':wide/new,'gate_net_metrics':dict(gate),'bootstrap_pad_spans':controls,'reserved_plane_signal_tracks':len(reserved),'direct_power_copper_checks_passed':len(power['paths']),'acute_copper_features':len(copper['acute_outline_features']),'native_DRC_non_dangling_findings':len(shorts),'native_DRC_findings':dict(collections.Counter(v['type']for v in d['violations'])),'unconnected_items':len(d['unconnected_items']),'unconnected_by_net':dict(gaps),'vias':vrows,'decision':'GEOMETRIC ROUTING PASSES. Replication/release HOLD: validate actual gate/return parasitics, bootstrap/bias, multi-controller grounds/remote feedback, transient/protection and current/thermal behavior before migrating the full board.'}
(A/'cell_checks.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items()if k not in ['vias','gate_net_metrics']},indent=2))
