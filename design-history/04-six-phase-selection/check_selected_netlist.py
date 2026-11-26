from pathlib import Path
import xml.etree.ElementTree as E,json
R=Path(__file__).resolve().parents[2];p=R/'design-history/kicad/selected_six_phase/buck_selected.net';r=E.parse(p).getroot();pn={};components=r.findall('./components/comp')
for net in r.findall('./nets/net'):
 for n in net.findall('node'):pn[(n.attrib['ref'],n.attrib['pin'])]=net.attrib['name']
checks=[]
def check(ref,pin,net):
 actual=pn.get((ref,str(pin)));assert actual==net,(ref,pin,actual,net);checks.append([ref,str(pin),net])
assert len(components)==90,len(components)
for n in range(1,7):
 for pin in [1,2,3]:check(f'QH{n}',pin,f'SW{n}')
 for pin in [5,6,7,8]:check(f'QH{n}',pin,'VIN_PROTECTED')
 check(f'QH{n}',4,f'GH{n}')
 for suffix in ['A','B']:
  for pin in [1,2,3]:check(f'QL{suffix}{n}',pin,'PGND')
  for pin in [5,6,7,8]:check(f'QL{suffix}{n}',pin,f'SW{n}')
  check(f'QL{suffix}{n}',4,f'GL{n}{suffix}')
 check(f'L{n}',1,f'SW{n}');check(f'L{n}',2,f'CS{n}_KELVIN')
 check(f'RSA{n}',1,f'CS{n}_KELVIN');check(f'RSB{n}',2,'VOUT')
 assert pn[(f'RSA{n}','2')]==pn[(f'RSB{n}','1')]
 check(f'CBOOT{n}',1,f'BOOST{n}');check(f'CBOOT{n}',2,f'SW{n}')
 check(f'DBOOT{n}',1,f'BOOST{n}');check(f'DBOOT{n}',2,'DRV5')
 check(f'RGH{n}',1,f'TG{n}');check(f'RGH{n}',2,f'GH{n}')
 for suffix in ['A','B']:
  check(f'RGL{suffix}{n}',1,f'BG{n}');check(f'RGL{suffix}{n}',2,f'GL{n}{suffix}')
(R/'design-history/04-six-phase-selection/results/schematic_connectivity.json').write_text(json.dumps({'components':len(components),'explicit_pin_net_assertions':len(checks),'six_series_shunt_chain_assertions':6,'passed':True,'scope':'Exported electrical connectivity only; no controller, package, component stress, ERC acceptance or full design qualification'},indent=2)+'\n')
print('90 components;',len(checks),'pin/net assertions and6shunt-chain assertions passed')
