"""Set explicit solder-mask tenting and prohibit fill/cap/plug/cover on every through-via."""
from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'))
for v in b.GetTracks():
 if not isinstance(v,p.PCB_VIA):continue
 assert v.GetViaType()==p.VIATYPE_THROUGH
 v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetFillingMode(p.FILLING_MODE_NOT_FILLED);v.SetCappingMode(p.CAPPING_MODE_NOT_CAPPED)
 v.SetFrontPluggingMode(p.PLUGGING_MODE_NOT_PLUGGED);v.SetBackPluggingMode(p.PLUGGING_MODE_NOT_PLUGGED);v.SetFrontCoveringMode(p.COVERING_MODE_NOT_COVERED);v.SetBackCoveringMode(p.COVERING_MODE_NOT_COVERED)
s=b.GetDesignSettings();s.m_FillVias=False;s.m_CapVias=False;s.m_PlugViasFront=False;s.m_PlugViasBack=False;s.m_CoverViasFront=False;s.m_CoverViasBack=False;s.m_TentViasFront=True;s.m_TentViasBack=True
p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
