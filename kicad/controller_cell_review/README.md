# Two-phase controller-cell trial

**Incomplete isolated layout study. Not a standalone converter or a fabrication/energization release.**

This evaluates a same-side LM5143A-Q1 controller with six MOSFETs, local bias/boot parts and a local analog-return tie. It contains 55 components from the original schematic; the full-board project is preserved separately in `../layout_review`.

- [Audit, conditional calculations and acceptance limits](../../docs/step9/layout_rework.md).
- [Native cell PCB](controller_cell.kicad_pcb), [top drawing](controller_cell_top.pdf), [mirrored bottom drawing](controller_cell_bottom.pdf), [eight copper layers](controller_cell_copper.pdf).
- [3D review illustration](controller_cell_3d.png): custom device bodies are simplified maximum envelopes, not manufacturer mechanical models.
- [Remaining power connections](open_power_connections.csv); [native DRC](drc.json).

Gate, bootstrap, VCC and quiet analog/control connections are routed; 9 power-copper connections remain open, plus 12 dangling-route/via findings. There are no short, clearance or courtyard findings. The trial has no inductor/output/shunt/terminal/clock/bias-source subsystem and cannot be powered as a converter. The original schematic net map is checked for the 191 included pads; no full-system schematic parity is claimed.

The versioned native file is the authoritative study checkpoint. `build_cell.py` regenerates only the initial placement/fanouts and overwrites this trial, not the main board. The subsequent routing sequence was quiet signals (`route_analog.py`), gates (`route_gates.py`), dedicated turn-off escapes (`escape_turnoff_drivers.py`) plus a fresh gate pass, exploratory power envelopes (`add_power_geometry.py`), and wide returns/bias (`route_returns.py`). Every mutation requires fresh native DRC; automated routing is a geometry proposal, not electrical qualification. `check_cell.py` checks the saved result. Use KiCad's bundled Python for pcbnew scripts. Custom library/model references point to the sibling layout_review directory; keep both directories together.

Do not replicate the local analog-ground tie onto all three controllers without resolving the complete grounding and remote-voltage-sense architecture. See the audit report for the next design gates.
