from pathlib import Path
import re,json
R=Path(__file__).resolve().parent
s=(R/'route_input.dsn').read_text();a=s.index('(class kicad_default');headend=s.index('(circuit',a);header=s[a:headend];names=re.findall(r'"[^"]*"|[^\s()]+',header)[2:]
gates=[n for n in names if re.fullmatch(r'(?:TG|BG|GH|GL|HOL|LOL|BOOST)\d+[AB]?',n)]
for n in gates:header=re.sub(r'(?<!\S)'+re.escape(n)+r'(?!\S)','',header)
s=s[:a]+header+s[headend:];a=s.index('(class kicad_default');depth=0;end=None
for j in range(a,len(s)):
 if s[j]=='(':depth+=1
 elif s[j]==')':
  depth-=1
  if depth==0:end=j+1;break
new='\n    (class GateDrive '+' '.join(gates)+'\n (circuit (use_via "Via[0-7]_600:300_um")) (rule (width 650) (clearance 200)))\n'
s=s[:end]+new+s[end:];s=s.replace('(attach off)','(attach on)');(R/'route_wide.dsn').write_text(s)
(R/'route_review.dsn').write_text(s.replace('(width 650)','(width 350)'))
(R/'router_rules.json').write_text(json.dumps({'tool':'Freerouting2.5.0 offline CLI on Temurin25.0.5.1','telemetry_disabled':True,'gate_nets':gates,'requested_gate_width_mm':.65,'review_router_gate_width_mm':.35,'via_in_pad_requires_fill_cap_audit':True,'normal_width_mm':.2,'clearance_mm':.2,'minimum_neck_width_mm':.2,'fanout_max_passes':2,'max_passes':8,'optimizer':False,'note':'Review routing only; power paths pre-routed; actual electrical gate inductance and sense coupling not qualified.'},indent=2)+'\n')
