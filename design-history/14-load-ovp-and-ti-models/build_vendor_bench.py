"""Pin-map a TI manufacturer macro into the actual six-phase circuit.

IMPORTANT: available public model is encrypted LM5143 for PSpice, not the fitted
LM5143A-Q1. These are unexecuted FAMILY REFERENCE benches, not a board validation.
No authored controller proxy is substituted for the vendor macro.
"""
from pathlib import Path
import csv,hashlib,json,math,re,xml.etree.ElementTree as E
R=Path(__file__).resolve().parents[2];D=R/'design-history/14-load-ovp-and-ti-models';S=D/'spice';O=D/'results'
provenance=json.loads((O/'ti_model_provenance.json').read_text())
lib=R/provenance['local_model'];assert hashlib.sha256(lib.read_bytes()).hexdigest()==provenance['model_sha256']
ports=provenance['interface_ports']
pin={'AGND':35,'COMP1':29,'COMP2':2,'CS1':27,'CS2':4,'DEMB':33,'DITH':38,'EN1':31,'EN2':40,'EP':41,'FB1':28,'FB2':3,'HB1':20,'HB2':11,'HO1':22,'HO2':9,'HOL1':23,'HOL2':8,'LO1':18,'LO2':13,'LOL1':19,'LOL2':12,'MODE':34,'PG1':24,'PG2':7,'PGND1':17,'PGND2':14,'RES':32,'RT':37,'SS1':30,'SS2':1,'SW1':21,'SW2':10,'SYNCOUT':39,'VCC1':15,'VCC2':16,'VCCX':6,'VDDA':36,'VIN':25,'VOUT1':26,'VOUT2':5}
assert set(ports)==set(pin) and len(ports)==len(pin)==41
e=E.parse(R/'design-history/kicad/layout_review/buck_integrated.net').getroot()
components={q.attrib['ref']:q.findtext('value') for q in e.findall('./components/comp')}
pn={}
for q in e.findall('./nets/net'):
    for a in q.findall('node'):pn[(a.attrib['ref'],a.attrib['pin'])]=q.attrib['name']
allnets=sorted(set(pn.values()));netalias={n:('0' if n in ['AGND','PGND'] else re.sub('[^A-Za-z0-9_]','_',n)) for n in allnets}
assert len(set(netalias.values()))==len(netalias)-1
def node(ref,n):return netalias[pn[(ref,str(n))]]
def value(s):
    token=s.split()[0].split('/')[0]
    if token.endswith('R'):token=token[:-1]
    m=re.fullmatch(r'([\d.]+)([pnumkKM]?)',token);assert m,s
    return float(m[1])*{'':1,'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'K':1e3,'M':1e6}[m[2]]
assert math.isclose(sum(value(components[f'COUT{i}']) for i in range(1,49)),.1296,rel_tol=0,abs_tol=1e-12)
# Preserve the real compensation, sense filters, gate resistors, straps and
# controller decouplers. Bulk banks are lumped for speed, ideal sources replace
# auxiliary/clock logic. Physical ground offsets cannot be evaluated by this macro.
refs=['RFBT1','RFBB1','RFBV1','RCOMP1','CCOMP1','CHF1','CSS1']
for i in range(1,4):refs += [f'RRT{i}',f'CRES{i}',f'CVDDA{i}',f'CVCCA{i}',f'CVCCB{i}',f'CVCCX{i}',f'CVIN{i}']
for n in range(1,7):
    refs += [f'RCS{n}',f'CCS{n}',f'RVS{n}',f'RPG{n}',f'RSA{n}',f'RSB{n}',f'CBOOT{n}',f'RGH{n}',f'RHPD{n}',f'RGLA{n}',f'RGLB{n}',f'RLPDA{n}',f'RLPDB{n}',f'RGOFFH{n}',f'RGOFFLA{n}',f'RGOFFLB{n}']
common=[
 '* FAMILY REFERENCE ONLY: TI LM5143 PSpice macro; PCB uses LM5143A-Q1.',
 '* Not executed/validated; requires a compatible PSpice engine and model coverage review.',
 '* Macro ground pins tied0V internally; AGND/PGND are deliberately merged here.',
 '* Ideal MOSFET switches retain gate resistors and lumped Cgs; no loss/ringing proof.',
 '.LIB "../vendor/LM5143_TRANS.LIB"',
 '.INCLUDE "load_ovp_slew.inc"',
 '.PARAM FSW=125k C_OUTPUT=129.6m ESR_OUTPUT=100u C_INPUT=1.56m',
 '.PARAM L_PHASE=1.2u DCR_PHASE=240u',
 'VINPUT VIN_PROTECTED 0 DC {VIN}',
 'VAUX AUX5 0 5.15','VLOGIC LOGIC3V3 0 3.3',
 'VENABLE ENABLE6 0 PWL(0 0 1m 0 1.00001m 3.3)',
 'CINPUT VIN_PROTECTED 0 {C_INPUT}',
 'RESR_OUTPUT VOUT OUTPUT_STORAGE {ESR_OUTPUT}',
 'COUTPUT OUTPUT_STORAGE 0 {C_OUTPUT}',
 '.MODEL PWR_H VSWITCH(RON=3.3m ROFF=1e9 VON=2.1 VOFF=1.9)',
 '.MODEL PWR_L VSWITCH(RON=1.6m ROFF=1e9 VON=2.1 VOFF=1.9)',
 '.MODEL DBODY D(IS=1n N=1.2 RS=1m CJO=1p)',
 '.MODEL DBOOT_GENERIC D(IS=1n N=1.1 RS=.1 CJO=1p)']
checks=[]
for i in range(1,4):
    ref=f'U{i}';nodes=[]
    for port in ports:
        if port=='SYNCOUT':
            q=f'SYNCOUT_UNUSED_{i}';common.append(f'R_UNUSED_SYNC{i} {q} 0 1G')
        else:q=node(ref,pin[port])
        checks.append(dict(instance=ref,macro_port=port,physical_pin=pin[port],schematic_net=pn.get((ref,str(pin[port]))),SPICE_node=q))
        nodes.append(q)
    common.append(f'XCTRL{i} '+' '.join(nodes[:10]))
    for k in range(10,len(nodes),10):common.append('+ '+' '.join(nodes[k:k+10]))
    common.append('+ LM5143_TRANS PARAMS: MODE=0')
    clk=['CLK_A','CLK_B','CLK_C'][i-1]
    common.append(f'VCLOCK{i} {clk} 0 PULSE(0 3.3 {{{(i-1)}/(6*FSW)}} 5n 5n {{1/(2*FSW)-5n}} {{1/FSW}})')
for ref in refs:
    q=value(components[ref]);q=max(q,1e-6) if ref.startswith('R') else q
    common.append(f'{ref} {node(ref,1)} {node(ref,2)} {q:.12g}')
for i in range(1,7):
    assert node(f'QH{i}',5)=='VIN_PROTECTED' and node(f'QH{i}',1)==f'SW{i}'
    common += [f'L{i} SW{i} IND_OUT{i} {{L_PHASE}}',f'RDCR{i} IND_OUT{i} {node(f"L{i}",2)} {{DCR_PHASE}}',
        f'S_QH{i} VIN_PROTECTED SW{i} GH{i} SW{i} PWR_H',
        f'D_QH{i} SW{i} VIN_PROTECTED DBODY',f'C_GH{i} GH{i} SW{i} 5n',
        f'DBOOT{i} {node(f"DBOOT{i}",2)} {node(f"DBOOT{i}",1)} DBOOT_GENERIC']
    for k in ['A','B']:
        assert node(f'QL{k}{i}',1)=='0' and node(f'QL{k}{i}',5)==f'SW{i}'
        common += [f'S_QL{k}{i} SW{i} 0 GL{i}{k} 0 PWR_L',f'D_QL{k}{i} 0 SW{i} DBODY',f'C_GL{k}{i} GL{i}{k} 0 15n']
common += ['VLOAD VOUT LOAD_IN 0','XLOAD LOAD_IN 0 LOAD_POWER LOAD_BLOCKED CPL_OVP_SLEW',
           '.OPTIONS RELTOL=.0003 ABSTOL=1n VNTOL=1u',
           '.PROBE V(VOUT) V(COMP_SHARED) V(SS_SHARED) V(FB6) V(LOAD_BLOCKED) I(VLOAD) '+ ' '.join(f'I(L{i}) V(SW{i})' for i in range(1,7)),
           '* REQUIRED: inspect all6phase edge offsets, current sharing, actual load slew and settling.']
files=[]
for name,vin,p0,p1,stop in [('startup_nom',22.5,200,200,.105),('up_low',20.925,200,1800,.103),('up_nom',22.5,200,1800,.103),('up_high',24.075,200,1800,.103),('down_low',20.925,1800,200,.103),('down_nom',22.5,1800,200,.103),('down_high',24.075,1800,200,.103),('repeat_nom',22.5,200,1800,2.103)]:
    dt=abs(p1-p0)/(6.25*3.5e6)
    # Actual current is additionally slew limited in the load subcircuit; this
    # nominal-equivalent P ramp alone would not satisfy3.5A/us during droop.
    points=[(0,0),(.080,0),(.081,p0),(.100,p0),(.100+max(dt,1e-9),p1)]
    if name=='repeat_nom':points += [(1.100,1800),(1.100+dt,200),(2.100,200),(2.100+dt,1800)]
    points.append((stop,points[-1][1]))
    lines=[f'* TI MANUFACTURER MACRO FAMILY REFERENCE / {name}',f'.PARAM VIN={vin}']+common
    lines += ['VPOWER LOAD_POWER 0 PWL('+' '.join(f'{t:.12g} {v:.12g}' for t,v in points)+')',
              f'.TRAN 1u {stop:.12g} 0 100n',
              '.MEAS TRAN VPRE AVG V(VOUT) FROM=99m TO=99.9m',
              '.MEAS TRAN VMIN MIN V(VOUT) FROM=100m TO=101m',
              '.MEAS TRAN VMAX MAX V(VOUT) FROM=100m TO=101m',
              '.MEAS TRAN VFINAL AVG V(VOUT) FROM=102m TO=103m']
    lines += [f'.MEAS TRAN I_PHASE{i} AVG I(L{i}) FROM=102m TO=103m' for i in range(1,7)]
    lines += ['.END']
    path=S/('family_reference_'+name+'.cir');path.write_text('\n'.join(lines)+'\n');files.append(str(path.relative_to(R)))
# A parser/compatibility probe, not an electrical result. Shorten the same circuit
# and use an absolute include so the MCP runner cannot lose the local library.
text=(S/'family_reference_startup_nom.cir').read_text().replace('.LIB "../vendor/LM5143_TRANS.LIB"','.LIB "'+str(lib)+'"')
text=text.replace('.INCLUDE "load_ovp_slew.inc"','.INCLUDE "'+str(S/'load_ovp_slew.inc')+'"')
text=re.sub(r'^\.TRAN.*$', '.TRAN 100n 10u 0 100n',text,flags=re.M)
text='\n'.join(s for s in text.splitlines() if not s.startswith('.MEAS'))+'\n'
(S/'ti_encryption_compatibility_probe.cir').write_text(text)
out=dict(scope=__doc__.strip(),vendor_model_part='LM5143',board_part='LM5143A-Q1',exact_part_match=False,
    macro_instances=3,manufacturer_interface_ports_per_instance=41,physical_pin_mapping_checks=len(checks),
    pins=checks,retained_schematic_passives=len(refs),generated_decks=files,
    included_model_SHA256=provenance['model_sha256'],manufacturer_model_executed=False,
    assumptions=['AGND andPGND idealized to0V; macro itself ties its ground pins internally.',
                 'Ideal22.5V/range bus and5.15V AUX plus ideal clocks/enable replace real bias/source/logic for this control study only.',
                 'Bulk capacitors lumped; ESR/DCR and lumped gate capacitance are conditional targets, not qualified part models.',
                 'Load disabled until80ms and ramped into service over1ms; startup load policy is an explicit study assumption.',
                 'OVP uses nominal7V/1us/6.25V behavior. Maximum delay/threshold tolerance and real restart ramp are not qualified.',
                 'MODE=0 is the vendor startup parameter; physicalMODE pins retain their actual VDDA straps.',
                 'Header synchronization coverage is contradictory; all6phase edges must be checked before interpreting multiphase transients.'],
    release='HOLD: public family model is not exact-part approved and compatible PSpice execution remains required.')
(O/'vendor_bench_register.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['pins','assumptions','scope']},indent=2))
