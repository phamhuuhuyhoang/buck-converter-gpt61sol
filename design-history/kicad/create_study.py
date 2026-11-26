from pathlib import Path
import uuid
import pcbnew as p
R=Path(__file__).resolve().parent
U=lambda:str(uuid.uuid4())
b=p.BOARD();b.SetCopperLayerCount(8)
def line(x,y,xx,yy,layer,width=.2):
 s=p.PCB_SHAPE();s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(p.VECTOR2I(p.FromMM(x),p.FromMM(y)));s.SetEnd(p.VECTOR2I(p.FromMM(xx),p.FromMM(yy)));s.SetLayer(layer);s.SetWidth(p.FromMM(width));b.Add(s)
def rect(x,y,w,h,layer):
 for a in [(x,y,x+w,y),(x+w,y,x+w,y+h),(x+w,y+h,x,y+h),(x,y+h,x,y)]:line(*a,layer)
def text(s,x,y,size=1.5):
 t=p.PCB_TEXT(b);t.SetText(s);t.SetPosition(p.VECTOR2I(p.FromMM(x),p.FromMM(y)));t.SetTextSize(p.VECTOR2I(p.FromMM(size),p.FromMM(size)));t.SetTextThickness(p.FromMM(.18));t.SetLayer(p.Dwgs_User);b.Add(t)
rect(30,30,200,140,p.Edge_Cuts)
text('CONCEPT ONLY - NO COMPONENTS OR ROUTING - NOT FOR FABRICATION',130,21,2)
text('200 x 140 mm outline; complete assembly height <=27.704 mm',130,27,1.4)
for x,y,w,h,s in [(35,35,28,125,'INPUT /\nPROTECTION\n~100 A'),(68,35,34,28,'PHASE 1'),(107,35,34,28,'PHASE 2'),(68,68,34,28,'PHASE 3'),(107,68,34,28,'PHASE 4'),(68,101,34,28,'PHASE 5'),(107,101,34,28,'PHASE 6'),(68,134,34,26,'PHASE 7'),(107,134,34,26,'PHASE 8'),(146,35,35,125,'OUTPUT\nCAP BANK\nCeff>=120 mF\nUNVERIFIED FIT'),(186,35,38,125,'OUTPUT BUS\n326.5 A\nKELVIN SENSE')]:
 rect(x,y,w,h,p.Dwgs_User);text(s,x+w/2,y+h/2,1.3)
text('Heatsink / control / terminals not mechanically resolved. Regions are conceptual reservations.',130,177,1.4)
text('No copper current capability, stackup, clearances, components or connection design is established.',130,181,1.4)
p.SaveBoard(str(R/'buck_study.kicad_pcb'),b)
# Annotation-only schematic. No symbol/footprint is placed before the confidence gate.
a=[f'(kicad_sch (version 20250114) (generator "eeschema") (uuid {U()}) (paper "A3") (title_block (title "2 kW buck - architecture review only") (rev "0.2 HOLD") (comment 1 "NOT AN ELECTRICAL SCHEMATIC - no components placed")) (lib_symbols)']
def st(s,x,y,size=1.8):
 s=s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')
 a.append(f'(text "{s}" (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {U()}))')
def box(x,y,w,h):
 a.append(f'(rectangle (start {x} {y}) (end {x+w} {y+h}) (stroke (width .254) (type default)) (fill (type none)) (uuid {U()}))')
st('PRE-PLACEMENT GATE HOLD: ARCHITECTURE ONLY',20,20,3)
st('Electrical component placement has not begun. This document is not a netlist, BOM, or buildable schematic.',20,29,1.7)
items=[(20,45,80,38,'INPUT AND FAULT ISOLATION\n20.925-24.075 V at terminals\nSurge / source impedance TBD\nHigh-side-short disconnect required'),(115,45,110,38,'CONTROL VARIANT A / B\nADI LTC3855 / TI LM5143A-Q1 candidates\nSeparate designs; no interchangeable claim\nClocking, sensing, protection unverified'),(240,45,140,38,'LOAD / SENSE BOUNDARY\n6.25 V nominal; 6.125-6.375 V total band\n320 A nominal / 326.53 A rating study\n3.5 A/us, 10-90% in both directions'),(20,105,175,53,'EIGHT SYNCHRONOUS POWER PHASES\n300 kHz per phase; 45 degree spacing study\n1 uH nominal; 0.56-1.2 uH analysis envelope\n60 A worst normal peak before protection headroom\nMOSFETs, inductors and shunts not selected'),(210,105,170,53,'REVISED TRANSIENT PERFORMANCE REQUIREMENTS\nCeff >=120 mF; total ESR <=60 microohms\nEffective ESL <=1 nH; response <=5 us\nStatic error <=75 mV; ripple peak <=5 mV\nConditional model margin: 14.94 mV'),(20,180,175,58,'THERMAL / MECHANICAL\nNatural convection, -10 to +40 C ambient\nComplete volume <=47.337 in3\n200 x 140 x <=27.704 mm study\nHeatsink and component fit not qualified\nTwo independent manufacturers per BOM item'),(210,180,170,58,'OPEN GATES\nInitial and revised loss envelopes miss targets\nNo compensation or switched-model verification\nNo qualified full dual-manufacturer BOM\nNo routed PCB / ERC / DRC acceptance\nNo manufacturing release')]
for x,y,w,h,s in items:box(x,y,w,h);st(s,x+3,y+3,1.6)
st('See design-history/01-requirements-and-feasibility/design_review.md, design-history/01-requirements-and-feasibility/results.json and manufacturing/RELEASE_HOLD.md for calculations and missing work.',20,251,1.5)
a.append(')');(R/'buck_study.kicad_sch').write_text('\n'.join(a)+'\n')
print('Created annotated KiCad study only')
