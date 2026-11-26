# Controller integration calculations

Read `../../design-history/05-ti-controller-integration/controller_integration.md` for assumptions, equations, limits and failed gates. None of these outputs establishes manufacturing readiness.

- `implementation_calcs.py`: placed 15k / 22n / 470p network across 256 linear corners; auxiliary voltage/load, bootstrap, soft-start and enable/reset screens. Writes `results/implementation_calcs.json`.
- `control_design.py`: exploratory compensation grid; writes `results/compensation_screen.json`. No passing candidate. `initial_compensation_search.json` preserves an earlier exploration, not placed values. First-order actuator dynamics and gm upper bound are assumed.
- `transient_screen.py`: 32 proxy plant/gain/lag combinations in both directions, total 64 CPL transients. All 64 miss settling and the reserved voltage budget. Both commanded-ramp-end and sampled actual-power-end timing are recorded. These are aggregate nonlinear Python simulations, not LTspice TI-model results.
- `check_integrated.py`: checks the actual exported KiCad XML netlist and ERC report, 196-component inventory, 357 pin/net assertions and logic sequence/truth table. Writes `results/integrated_connectivity.json`.
- `results/sourcing_gaps.csv`: per-component primary/alternate coverage; no qualified independent-manufacturer pairs. Exact missing parts and unassigned footprints remain visible.
- `results/source_documents.json`: reviewed primary PDF hashes and source URLs.
- `results/ti_model_availability.json`: encrypted older TI PSpice model metadata; not a qualified LTspice model and no vendor model redistributed.

Use Python 3 with NumPy and SciPy for the first three scripts, standard-library Python for the connectivity checker. Run from the repository root. Netlist and ERC must be freshly exported after regenerating/editing the schematic. The generator is `../../kicad/integrated_six_phase/create_integrated.py`; it intentionally leaves footprints blank.

Typical validation commands (KiCad CLI must be on PATH):

```sh
python3 design-history/05-ti-controller-integration/implementation_calcs.py
python3 design-history/05-ti-controller-integration/transient_screen.py
kicad-cli sch export netlist --format kicadxml -o design-history/kicad/integrated_six_phase/buck_integrated.net design-history/kicad/integrated_six_phase/buck_integrated.kicad_sch
kicad-cli sch erc --format json --severity-all --exit-code-violations -o design-history/kicad/integrated_six_phase/erc.json design-history/kicad/integrated_six_phase/buck_integrated.kicad_sch
python3 design-history/05-ti-controller-integration/check_integrated.py
```
