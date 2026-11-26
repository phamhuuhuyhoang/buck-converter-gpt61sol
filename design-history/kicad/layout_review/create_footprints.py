from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parent;D=R/'Review.pretty';D.mkdir(exist_ok=True)
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def ls(*n):
 z=p.LSET()
 for x in n:z.AddLayer(x)
 return z
def fp(name,w,h):
 f=p.FOOTPRINT(None);f.SetFPID(p.LIB_ID('Review',name));f.SetReference('REF**');f.SetValue(name);f.SetAttributes(p.FP_SMD)
 for layer,off in [(p.F_Fab,0),(p.F_CrtYd,.3)]:
  a=p.PCB_SHAPE(f);a.SetShape(p.SHAPE_T_RECT);a.SetStart(xy(-w/2-off,-h/2-off));a.SetEnd(xy(w/2+off,h/2+off));a.SetWidth(p.FromMM(.05 if off else .1));a.SetLayer(layer);f.Add(a)
 return f
def pad(f,n,x,y,w,h,paste=True,drill=0):
 a=p.PAD(f);a.SetNumber(str(n));a.SetShape(p.PAD_SHAPE_ROUNDRECT);a.SetRoundRectRadiusRatio(.1);a.SetSize(xy(w,h));a.SetPosition(xy(x,y));a.SetAttribute(p.PAD_ATTRIB_SMD);a.SetLayerSet(ls(p.F_Cu,p.F_Mask,p.F_Paste)if paste else ls(p.F_Cu,p.F_Mask))
 if drill:a.SetAttribute(p.PAD_ATTRIB_PTH);a.SetShape(p.PAD_SHAPE_CIRCLE);a.SetDrillSize(xy(drill,drill));z=p.LSET.AllCuMask();z.AddLayer(p.F_Mask);z.AddLayer(p.B_Mask);a.SetLayerSet(z);f.SetAttributes(p.FP_THROUGH_HOLE)
 f.Add(a);return a
def save(f):p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(D),f)
# TI Q5B page9, reflected180deg to pin1 upper-left. Drain fingers contact main pad5.
f=fp('TI_Q5B_5x6',6.912,5)
for i,y in enumerate([-1.905,-.635,.635,1.905]):
 pad(f,i+1,-2.77,y,1.372,.710)
 pad(f,8-i,3.161,y,.590,.710,False)
pad(f,5,1.236,0,3.850,4.520,False)
for x in [.35,2.15]:
 for y in [-1.27,0,1.27]:
  a=pad(f,'',x,y,1.294,.746);a.SetLayerSet(ls(p.F_Paste))
save(f)
# TI RHA0040N, datasheet4226650/A example board dimensions.
f=fp('TI_RHA0040N',6,6)
for i in range(10):
 z=-2.25+i*.5
 pad(f,i+1,-2.9,z,.6,.25);pad(f,i+11,z,2.9,.25,.6);pad(f,i+21,2.9,-z,.6,.25);pad(f,i+31,-z,-2.9,.25,.6)
pad(f,41,0,0,3.3,3.3,False)
for x in [-.825,.825]:
 for y in [-.825,.825]:
  a=pad(f,'',x,y,1.15,1.15);a.SetLayerSet(ls(p.F_Paste))
save(f)
# TI RPE0009B land pattern, split same-number rectangles implement each corner L.
f=fp('TI_RPE0009B',2.5,2.5)
for n,x,y in [(1,-.825,-.738),(8,.825,-.738),(4,-.85,.738),(5,.85,.738)]:
 pad(f,n,x,y,.75 if n in [1,8]else .7,.225)
 pad(f,n,(-.65 if x<0 else .65)if n in [1,8]else(-.7 if x<0 else .7),-.9125 if y<0 else .9125,.4,.575)
for n,x,y in [(2,-.9,-.25),(3,-.9,.25),(6,.9,.25),(7,.9,-.25)]:pad(f,n,x,y,.6,.25)
pad(f,9,0,-.55,.35,1.3)
save(f)
# Conservative REVIEW proposal:6mm round holes clear maximum rectangular lead diagonal.
# Centers follow15.5x10.8 stagger. Not the manufacturer's5x4.2 rectangle; audit before fab.
f=fp('WE_HCFT_2520_74437625200122',26,21.6)
pad(f,1,-7.75,-5.4,9,9,False,6);pad(f,2,7.75,5.4,9,9,False,6);save(f)
f=fp('CSS2H_3920_Kelvin',11,6.2)
pad(f,1,-3.4,0,4.2,6.2);pad(f,2,3.4,0,4.2,6.2);save(f)
f=fp('CP_D10_P5_H21p5',10.5,10.5)
pad(f,1,-2.5,0,2,2,False,.9);pad(f,2,2.5,0,2,2,False,.9);save(f)
f=fp('Collector_M5',14,14);pad(f,1,0,0,12,12,False,5.5);f.SetExcludedFromBOM(False);save(f)
f=fp('Aux_L_6x6_PROVISIONAL',6,6);pad(f,1,-2.5,0,1.5,5);pad(f,2,2.5,0,1.5,5);save(f)
(R/'fp-lib-table').write_text('(fp_lib_table\n (version 7)\n (lib (name "Review") (type "KiCad") (uri "${KIPRJMOD}/Review.pretty") (options "") (descr "Review-only land patterns; see package audit"))\n)\n')
print('8 review footprints generated')
