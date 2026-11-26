# Layout-review analysis

See `../../design-history/06-ti-board-layout/layout_review.md` for the complete conditional WCA and review boundaries.

- `prelayout_calcs.py`: output-bank tolerance/endurance/ESR/leakage/energy, corrected primary-only soft-start current, collector resistance/loss screen and whole-assembly density budget. Standard-library Python; writes `results/prelayout_calcs.json`.
- `search_comp.py`: an additional exploratory search over 256 proxy plant corners. No qualified compensation found. Its top-ranked entries were not placed. NumPy required.
- `bank_transient_screen.py`: unchanged 15k/22n/470p/no-Cff network with an extended 80–190mF output-capacitance envelope, both CPL ramp directions, 64 sampled nonlinear proxy cases. NumPy/SciPy required. All 64 fail the reserved transient/settling budgets.

The transient proxy is not a TI vendor-model run and does not establish switching, startup, source/fault, sampled-data, thermal or EMI behavior. Layout parasitics are not extracted. Initial/aged/cold capacitor specifications are combined as explicit screening assumptions rather than a guaranteed service-life envelope. Actual ESR at the control-loop frequency still needs verification.

The old step-5 soft-start calculation is corrected in the step-6 report: secondary SS pins are leakage loads, not independent charging sources. Historical step-5 JSON is retained for traceability and is not the current startup estimate.
