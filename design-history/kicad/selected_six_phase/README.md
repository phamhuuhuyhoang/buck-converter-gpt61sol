# Selected electrical power-stage draft

Open buck_selected.kicad_sch in KiCad or inspect buck_selected.pdf. This is the selected six-phase125kHz power-stage circuit, with90electrical symbols. create_power_stage.py regenerates the drawing and working-parts CSV; generated UUIDs may change.

The schematic explicitly groups all physical MOSFET source/drain leads and includes separate gate resistors and two series0.3mΩshunts per phase. A KiCad XML netlist is preserved; design-history/04-six-phase-selection/check_selected_netlist.py verifies228pin/net relationships and6shunt chains.

Controller, auxiliary bias, bulk banks, fault isolation and terminals are not implemented here. Global labels are pending controller/power interfaces. Footprints are unassigned until land-pattern review. Bootstrap and local bypass parts are provisional. The CSV is a working parts list, not an approved/purchasable BOM. No board or manufacturing release is represented.

The selected-stage report in ../../design-history/04-six-phase-selection/selected_design.md explains the current-limit change, updated efficiency, six-phase functional model and open driver/controller constraints. User authorization to begin schematic development does not relax the requirements or establish qualification.

KiCad ERC currently reports zero errors and six isolated-label warnings at the unfinished TG driver interfaces. Project-local symbols and50mil connection-grid endpoints were corrected; the warnings are preserved, not suppressed. BG and other unfinished interfaces still need the controller circuit even where ERC does not warn. This is not full-circuit acceptance.
