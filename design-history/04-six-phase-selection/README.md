# Selected six-phase implementation studies

selection.py reruns the conditional losses with the revised0.6mΩsense network and compares protection/driver budgets. build_selected_probe.py writes the six-phase official-LTC3890/ideal-switch functional testbench. The encrypted vendor model remains installed locally and is not redistributed. Run the deck through LTspice MCP with300s timeout; validate first.

postprocess.py uses MCP-exported CSV, never reads raw files or plots externally. It records finite-window checks, settling sensitivity and measured switch phase relationships. clock_plan.py checks the proposed six-state Johnson clock sequence. check_selected_netlist.py verifies the actual KiCad-exported power-stage nets.

The ADI functional macro does not qualify the preferred TI implementation: ADI bias-capacity and accuracy constraints remain, actual power FETs are not modeled, and gate/bias thermal limits are not verified. Large raw/CSV intermediates are excluded from Git and can be regenerated. See ../../design-history/04-six-phase-selection/selected_design.md for scope and remaining implementation work.
