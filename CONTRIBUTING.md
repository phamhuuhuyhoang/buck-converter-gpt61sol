# Engineering review

Start with the [current KiCad project](kicad/ltc3890_protection/buck_integrated.kicad_pro) and [requirements](docs/requirements.md). Use the [timeline](design-history/README.md) to find the basis for earlier decisions.

## Report a finding

Open a GitHub issue using the **Hardware design review** template. Identify the commit, requirement or interface, and exact schematic reference, net, board layer, simulation case or report. Describe the expected behavior, observed behavior and supporting evidence. State what change or measurement would resolve the finding.

## Propose a change

Open a pull request with the affected requirements and design files, the evidence you ran, and remaining questions. Include the relevant schematic or layout view when it helps explain a hardware change. Keep schematic, PCB, project rules and local library changes together when they depend on one another. Link the corresponding issue and include ERC, DRC, firmware test or simulation results for the parts of the design affected.

Use [the release hold](manufacturing/RELEASE_HOLD.md) for the current manufacturing disposition. Keep new engineering exports in a separately identified review package with their source revision and verification results.
