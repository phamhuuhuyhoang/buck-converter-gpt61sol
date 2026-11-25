# Routed two-phase controller-cell study

**Geometric routing checks pass. Electrical/system integration and production release remain held. This is not a standalone converter.**

**Latest routing cleanup:** [step 10 report and required verifier](../../docs/step10/routing_quality.md). The board and review plots here are updated: 318 straight segments, 110 conventional through-vias, zero native DRC findings/opens and zero independent routing-gate failures. Earlier step 9 gate-length measurements are historical; the current measured gate-family length is 167.394 mm.

The trial places U1 with its six MOSFETs on the same face, uses local gate/source pull-down connections, local capacitor returns, and reserved inner ground/input planes. It contains 55 components from the existing schematic; the full-board native project is preserved in `../layout_review`.

- [Audit, measured comparison, conditional calculations and remaining gates](../../docs/step9/layout_rework.md).
- [Native cell PCB](controller_cell.kicad_pcb), [top drawing](controller_cell_top.pdf), [mirrored bottom drawing](controller_cell_bottom.pdf), [eight copper layers](controller_cell_copper.pdf).
- [3D review illustration](controller_cell_3d.png): custom bodies are simplified maximum envelopes, not manufacturer mechanical models.
- [Native DRC](drc.json), [empty open-power register](open_power_connections.csv).

Saved checks: zero native DRC findings/open connections; 191 schematic pad/net subset checks; ten direct power-copper checks; zero HDI/via-in-pad/fill/cap; zero signal routing on reserved In1/In5 ground and In2 input planes; zero audited acute power-copper tips. These do not qualify loop parasitics, bias, hot current, thermal behavior or fabrication tolerances. Inductors, shunts, output bank, terminals, auxiliary source and clock generator are absent. Refer to the existing full schematic for those circuits; no standalone schematic or full-system parity claim is made for this subset.

The versioned PCB is the authoritative study checkpoint. `build_cell.py` regenerates initial placement/fanouts only, overwriting this trial rather than the main board. Subsequent work used quiet-signal routing, `add_local_bypass_returns.py`, wide gate routing, `escape_turnoff_drivers.py`, gate-order repair/precision routing, exploratory power envelopes, wide returns, `reserve_power_planes.py`, junction/stub cleanup and rounded copper reliefs. Every mutation requires fresh native DRC. `check_cell.py` and `check_power_paths.py` check the saved result; an automatic routing proposal is not electrical acceptance. Use KiCad's bundled Python for pcbnew scripts. Keep this folder beside `layout_review` for its custom library and body-model references.

Do not replicate the local ground tie onto all three controllers until ground domains, shared analog controls and remote voltage sensing are resolved in the schematic. No fabrication or energization release is issued.
