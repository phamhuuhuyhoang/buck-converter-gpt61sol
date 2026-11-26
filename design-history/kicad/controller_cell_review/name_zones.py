from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'))
for k,z in enumerate(b.Zones()):z.SetZoneName('CELL '+z.GetNetname()+' '+b.GetLayerName(z.GetLayer())+' '+str(k))
p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
