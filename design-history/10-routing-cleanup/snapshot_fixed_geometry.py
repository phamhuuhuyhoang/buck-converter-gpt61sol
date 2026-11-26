"""One-load independent snapshot for placement, via-process and locked-track invariants."""
import pcbnew as p,json,sys
from pathlib import Path
b=p.LoadBoard(sys.argv[1])
def pt(v):return [v.x,v.y]
def uid(t):return t.m_Uuid.AsString()
fps={f.GetReference():{'uuid':uid(f),'position':pt(f.GetPosition()),'orientation':f.GetOrientationDegrees(),'layer':f.GetLayer(),'pads':{uid(a):{'number':a.GetNumber(),'net':a.GetNetname(),'position':pt(a.GetPosition()),'size':pt(a.GetSize()),'shape':a.GetShape()} for a in f.Pads()}} for f in b.GetFootprints()}
vias={uid(t):{'net':t.GetNetname(),'position':pt(t.GetPosition()),'width':t.GetWidth(p.F_Cu),'drill':t.GetDrill(),'type':t.GetViaType(),'top':t.TopLayer(),'bottom':t.BottomLayer(),'filled':t.GetFillingMode(),'capped':t.GetCappingMode(),'front_tent':t.GetFrontTentingMode(),'back_tent':t.GetBackTentingMode()} for t in b.GetTracks() if isinstance(t,p.PCB_VIA)}
locked={uid(t):{'net':t.GetNetname(),'start':pt(t.GetStart()),'end':pt(t.GetEnd()),'layer':t.GetLayer(),'width':t.GetWidth()} for t in b.GetTracks() if t.IsLocked() and not isinstance(t,p.PCB_VIA)}
Path(sys.argv[2]).write_text(json.dumps({'footprints':fps,'vias':vias,'locked_tracks':locked},sort_keys=True)+'\n')
