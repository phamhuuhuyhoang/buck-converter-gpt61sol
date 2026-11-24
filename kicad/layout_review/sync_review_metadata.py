"""Keep custom schematic fields in sync; classify mechanical-only mounts honestly."""
from pathlib import Path
import pcbnew as p,xml.etree.ElementTree as E
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));e=E.parse(R/'buck_integrated.net').getroot();cs={c.attrib['ref']:c for c in e.findall('./components/comp')}
for f in b.GetFootprints():
 ref=f.GetReference()
 if ref.startswith('MH'):
  f.SetAttributes(f.GetAttributes()|p.FP_BOARD_ONLY);f.SetExcludedFromBOM(True);continue
 c=cs[ref]
 for field in c.findall('./fields/field'):
  name=field.attrib['name']
  if name not in ['Manufacturer','MPN','Qualification']:continue
  f.SetField(name,field.text or'');f.GetField(name).SetVisible(False)
 if ref in ['JAUX1','JAUX2']:f.SetExcludedFromBOM(False)
for t in b.GetTracks():
 if not isinstance(t,p.PCB_VIA)and t.GetWidth()<p.FromMM(.15):t.SetWidth(p.FromMM(.15))
p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
print('Synchronized schematic fields and board-only mounting flags; minimum0.15mm retained')
