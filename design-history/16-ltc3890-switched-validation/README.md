# LTC3890 six-phase manufacturer-model validation

This is a proposed controller replacement study. The KiCad design still uses
LM5143A-Q1; no controller ECO is implied by these simulation results.

Run `python3 design-history/16-ltc3890-switched-validation/build_ltc3890.py` from the repository root. It reads
the installed official LTC3890 symbol to obtain the 32-port model order and
records the installed model SHA-256. The vendor model is not redistributed.

Validate each authored `spice/*.cir` deck through LTspice MCP, then execute it.
Use sequential simulation jobs on this Mac. Overlapping runs conflict over
the LTspice helper server and can interrupt an active run. Allow up to1200s for a7ms sequence
and1800s for the14ms run. Inspect completion, final simulated time, warnings,
and all requested measurements before accepting a run.

`steady_10ms.cir` saves the trajectory from 0 to 14 ms. Analyze the 4–14 ms
window at 2 kW. Confirm that the first and last 100-cycle voltage and phase
current means differ by less than 1 mV and 0.5 A respectively. The explicit
`V(simtime)` trace confirms that the LTspice time axis is aligned.
The sequence decks start into a resistive200W equivalent; at2.7ms they change
to a slew-limited CPL. They command200→1800W at3.2ms,1800→200W at4.4ms, and
200→2000W at5.6ms. The latter is an additional full-rated stress test. Actual
current, rather than nominal power-ramp slope, is limited to3.5A/us.

Export voltage/load traces with MCP `export_waveform`, then run
`python3 design-history/16-ltc3890-switched-validation/analyze_exports.py sequence CASE exported.csv`.
Append `startup_corner` for `startup_low_line_max_storage`.
Export all six SW voltages over the final80us, then run
`python3 design-history/16-ltc3890-switched-validation/analyze_exports.py clock CASE exported.csv VIN`.
Use MCP `signal_stats` for time-weighted currents, bias and early/late means.
For the startup source screen, export `V(out)`, `I(Vinput)`, and `I(Vaux)`
from time zero to just beyond CPL enable. Run
`python3 design-history/16-ltc3890-switched-validation/analyze_exports.py startup CASE exported.csv VIN ENABLE_SECONDS`.
Use `0.0027` for the standard decks and `0.0036` for the slower-start case.
To check source draw during the load sequence, export `I(Vinput)` from CPL
enable through 7 ms. Run
`python3 design-history/16-ltc3890-switched-validation/analyze_exports.py load_source CASE exported.csv VIN`.
Append `startup_corner` for the slower-start case.
For the steady-window check, export `V(simtime)`, `V(out)`, `I(Bload)` and
`I(L1)` through `I(L6)` over 3.999–4.801 ms and 13.199–14 ms, then run
`python3 design-history/16-ltc3890-switched-validation/analyze_exports.py steady steady_10ms EARLY.csv LATE.csv`.
Plots must come from MCP `plot_waveform`. Full CSV/raw/log data are regenerable
and ignored by Git; authored decks, metrics and plots are versioned.

`I(VISH1)` and `I(VISH2)` measure positive VIN-to-SW high-side branch current,
including the modeled channel and body diode. This explicitly defines the
requested switch current; it is not the algebraic sum of currents at a node.

Read the result interpretation and limitations in
`design-history/16-ltc3890-switched-validation/ltc3890_validation.md` before using any pass/fail result.
