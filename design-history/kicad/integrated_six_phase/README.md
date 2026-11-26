# Four-sheet six-phase electrical draft

Open `buck_integrated.kicad_pro` in KiCad 10.0.3 or later. [PDF review](buck_integrated.pdf) and [conditional worst-case review](../../05-ti-controller-integration/controller_integration.md).

| Page | File | Scope |
|---|---|---|
| 1 | buck_integrated.kicad_sch | Six selected power phases, series shunts, bootstrap and split gate-resistor paths |
| 2 | controllers.kicad_sch | Three TI LM5143A-Q1 controllers, shared feedback/COMP/SS and sense filters |
| 3 | clock_reset.kicad_sch | Clock generation, reset and external prototype enable interlock |
| 4 | aux_bias.kicad_sch | 5.15 V auxiliary buck, 3.3 V LDO and Kelvin-star placeholder |

196 electrical components; five non-BOM source-intent flags; zero ERC errors/warnings; 357 exported pin/net checks and clock-sequence checks pass. These checks do not qualify the circuit. All footprints remain blank. `working_parts.csv` is an incomplete engineering inventory, not a purchasable dual-source BOM. The provisional compensation fails the CPL transient screen. Bootstrap gate bias is conditional and inadequate at the adverse diode-drop sensitivity point.

Main bulk banks, input isolator/clamps, autonomous fault latch/watchdog, terminals, thermal assembly and manufacturer alternates remain unfinished. VIN_RAW and VIN_PROTECTED are separate external source boundaries. RUN_CMD/FAULT_CMD are 3.3 V test permits that default low; the header is not the 320 A power interface. No routed PCB or fabrication/assembly files exist for this draft.

`create_integrated.py` regenerates this directory's native schematic/symbol files and engineering inventory. It reuses the earlier power-stage generator without modifying the historical `selected_six_phase` directory. `buck_integrated.net` is the actual KiCad XML export used for independent connection checks. PDF pages have been visually reviewed. Existing open study/history/lock files were preserved.
