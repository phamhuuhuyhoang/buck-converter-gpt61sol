# Iteration 3: power-stage and pre-placement closure

**Execution restored:** see [the reconnected validation](../../docs/step3/reconnected_validation.md) for successful vendor-controller runs and current KiCad review exports. The connection-loss narrative below records the earlier checkpoint, not the current execution state.

This iteration advances requested steps1–5 and records failed gates. It does not authorize production placement.

Read [the design review](../../docs/step3/design_iteration.md) and [worst-case analysis](../../docs/step3/worst_case_analysis.md). Candidate manufacturers appear in [the qualification register](../../sourcing/step3/qualification_register.csv); this is not a BOM.

The Mac disconnected during a vendor-controller rerun. The earlier Python sweep completed before that disconnection. The dependency-free JavaScript implementation was then executed in the available calculation runtime and reproduced its4608 survivors and46.689971424185806W best-ranked half-load loss. Scripts and results below were preserved directly to GitHub; local-only Python files need reconciliation after reconnecting. No claim of an identical local/remote tree is made for this iteration.

## Reproduction

Use Node20 or later from repository root:

```sh
node analysis/step3/screen.mjs
node analysis/step3/budgets.mjs
```

The Node filesystem entry points have not been executed after the disconnection. Their pure calculation functions were executed successfully in JavaScript. No third-party dependencies are required. The top100 ranked rows are stored; the complete sweep is regenerable.

The screen deliberately retains historical conditional switching, core, temperature and distribution assumptions from step2. The Infineon40V recovery multiplier is not a guaranteed bound. Magnetic screening is against typical room-temperature saturation/current data, with fixture limitations. Do not interpret absence of a flagged corner as qualification.

The new LTC3855 deck is a real-controller/ideal-power-switch diagnostic, distinct from the validated aggregate averaged decks in step2. Its corrected60s run timed out. The300s rerun lost transport as the Mac became unavailable. There are no usable new controller results. The saved deck was reconstructed from its observed local text, so it still needs validation and simulation after reconnecting. Vendor models are referenced from the installed LTspice library and are not redistributed.

No new ASC or electrical KiCad placement is claimed. Existing step2 ASC drawings remain the last successfully inspected and simulated graphical testbenches.

## Reconnected reproduction

The restored Node runtime imported screen.mjs and budgets.mjs successfully; generated objects matched both stored summaries exactly. A guard now supports runtimes without a global process object. The standalone CLI launch remains a separate entry point; the module functions were what was executed here.

Original local Python sources were preserved and reconciled. build_controller_probe.py rebuilds the base diagnostic from the installed vendor library; build_probe_variants.py reconstructs five variants and checks existing text. The six decks validated and completed, including the base circuit. Use a300s timeout. Export waveform CSV through LTspice MCP before running controller_metrics.py; large CSV/raw files are not tracked. Saved scalar results and model/deck hashes provide provenance. write_reconnect_review.py rebuilds the follow-up report from saved results.

Do not regenerate the historical loss screen casually: reoptimize.py reproduces the earlier Python iteration and writes inputs/results, while screen.mjs preserves the independently crosschecked JavaScript checkpoint schema. Review output changes before committing.
