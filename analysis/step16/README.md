# LTC3890 six-phase manufacturer-model validation

This is a proposed controller replacement study. The KiCad design still uses
LM5143A-Q1; no controller ECO is implied by these simulation results.

Run `python3 analysis/step16/build_ltc3890.py` from the repository root. It reads
the installed official LTC3890 symbol to obtain the 32-port model order and
records the installed model SHA-256. The vendor model is not redistributed.

Validate each authored `spice/*.cir` deck through LTspice MCP, then execute it.
Use sequential simulation jobs on this Mac: the first parallel attempt ended
prematurely and is not accepted as a result. Allow up to1200s for a7ms sequence
and1800s for the16ms run. Inspect completion, final simulated time, warnings,
and all requested measurements before accepting a run.

`steady_10ms.cir` warms up for6ms and records6–16ms at2kW. Compare its first/last
100-cycle voltage and current means before describing the window as steady.
The sequence decks start into a resistive200W equivalent; at2.7ms they change
to a slew-limited CPL. They command200→1800W at3.2ms,1800→200W at4.4ms, and
200→2000W at5.6ms. The latter is an additional full-rated stress test. Actual
current, rather than nominal power-ramp slope, is limited to3.5A/us.

Export voltage/load traces with MCP `export_waveform`, then run
`python3 analysis/step16/analyze_exports.py sequence CASE exported.csv`.
Export all six SW voltages over the final80us, then run
`python3 analysis/step16/analyze_exports.py clock CASE exported.csv VIN`.
Use MCP `signal_stats` for time-weighted currents, bias and early/late means.
Plots must come from MCP `plot_waveform`. Full CSV/raw/log data are regenerable
and ignored by Git; authored decks, metrics and plots are versioned.

`I(VISH1)` and `I(VISH2)` measure positive VIN-to-SW high-side branch current,
including the modeled channel and body diode. This explicitly defines the
requested switch current; it is not the algebraic sum of currents at a node.

Read the result interpretation and limitations in
`docs/step16/ltc3890_validation.md` before using any pass/fail result.
