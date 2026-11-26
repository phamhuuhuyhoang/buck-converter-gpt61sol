#!/usr/bin/env python3
"""Summarize completed reconnected runs without claiming qualification."""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent;ROOT=R.parents[1]
m=json.loads((R/'results/controller_transient_metrics.json').read_text())['runs']
runs=json.loads((R/'results/controller_reconnected_runs.json').read_text())
lines=['| Diagnostic | Vmin | Vmax | Settling with additional1.5% static reserve |','|---|---:|---:|---:|']
for key,label in [('up','Nominal ideal CPL up'),('down','Nominal ideal CPL down'),('up_stress','Combined stress, ideal CPL up'),('up_slew','Nominal slew-limited CPL up'),('down_slew','Nominal slew-limited CPL down')]:
 if key not in m:continue
 v=m[key];st=v['settling_us_by_additional_static_reserve']['0.015']['settling_us_upper_sample'];lines.append(f"|{label}|{v['vmin_V']:.6f}V|{v['vmax_V']:.6f}V|{st:.2f}us|")
text='''# Reconnected LTspice and KiCad validation

Review date:2026-11-23. This follow-up supersedes the earlier connection/timeout status, while retaining the pre-placement HOLD.

## Execution restored

KiCad10.0.3 successfully parsed and exported the new native schematic review and board-envelope files. Both were visually checked through exported previews. The calculation ESM modules were successfully imported into the restored Node runtime; regenerated loss-summary and budget objects exactly match the GitHub checkpoint. Their module guards now also support a runtime without a global process object.

LTspice completed the original corrected6ms vendor-controller probe in63.17s with a300s job limit. The previous60s timeout was insufficient for this deck on this machine; the successful rerun does not indicate a prior circuit or installation failure. The downward ideal-CPL run took63.99s. A100us startup smoke run also completed. Keep the300s limit for these diagnostic decks.

## Actual controller evidence

These use the official installed encrypted LTC3855 macro,40-port mapping includingNC18, a two-phase500W-rated slice of a proposed eight-phase system, ideal power switches, fixed nominal1.2uH/0.38mohm sense elements and provisional15kohm/4.7nF/100pF compensation. Slice output capacitance25mF and ESR1mohm correspond to100mF/250uohm for four identical slices. Ramp50–450W represents200–1800W for the full system. Only two phases are simulated; four-slice scaling does not demonstrate a physical eight-phase clock, sharing or distribution design.

The probe uses the low current-limit setting and0.38mohm shunts, unlike the separate0.5mohm/middle-threshold protection proposal. Its fixed5nF/10nF gate loads do not establish real FET gate loading, switching losses, dead time or parasitics. These transient results cannot be transferred unchanged to the six-phase125kHz efficiency proposal, the new protection values, an actual MOSFET implementation or the TI alternate.

'''+ '\n'.join(lines)+'''

Settling is computed from every sample in MCP-exported3.8–5ms CSV windows, measured after the4.073142857ms power-command ramp end. The conservative additive1.5% static reserve leaves31.25mV of dynamic headroom inside the total steady2% band. Nominal diagnostic passes do not close full corner compliance. In particular, the combined ideal-CPL stress point exceeds100us under that reserve. It uses Vin24.075V,L0.672uH,Cslice20mF,ESRslice2.4mohm,270kHz, increased winding resistance and+3% sense resistance; it is one stress point, not a proven global worst case. Static error remains an assumed sensitivity allocation rather than a calibrated macro corner.

The three ideal-CPL runs inject I=P/V instantly. Their load-current derivatives include large ripple-related excursions and do not implement the3.5A/us limit. Separate slew-limited diagnostic decks add a normalized current state with0.875A/us per-slice derivative limit, equivalent to3.5A/us for four slices, and an assumed100ns tracking time constant. Their startup resistor/5V CPL enable remains a provisional testbench policy. The metrics report the actual load-current100ns secants separately from the hypothetical ideal-CPL target derivative; small excess above3.5 in secants reflects float32/sample interpolation resolution and is explicitly reported. No hardware load-slew qualification is claimed.

All exported output/phase-current samples checked in these windows are finite. The full multi-million-point raw files exceeded the tool's automatic global scan budget. Selected full-run voltage/phase-current statistics and windowed export checks were therefore recorded; absence of tool warnings is not an all-trace validity proof. In the upward ideal-CPL run, startup reaches about74.87A per phase and output peaks6.34370V. Startup/fault acceptance and SOA are separate from the load-ramp voltage limits. The steady switch-node frequency was measured at300.006kHz over59 periods.

## KiCad deliverables for review

- [Native schematic review](../kicad/iteration3_review/buck_iteration3_review.kicad_sch)
- [Readable schematic review PDF](../kicad/iteration3_review/buck_iteration3_review.pdf)
- [Native board-envelope study](../kicad/iteration3_review/buck_iteration3_review.kicad_pcb)
- [Board-envelope PDF](../kicad/iteration3_review/buck_iteration3_plan.pdf)

The new revision0.3 files were created separately, preserving the open older study and its autosaves. They contain no electrical symbols, footprints or tracks. Successful native parse/export is a file-format check, not electrical ERC/DRC acceptance. CLI export emitted a fontconfig configuration warning; the generated PDFs were inspected and readable. The standalone pcbnew generator emitted a wxApp initialization diagnostic but returned success; board reload and CLI exports succeeded. No production manufacturing files were generated.

## Remaining work

Qualify compensation and sharing for each actual controller/power-stage/protection variant, including complete static-error and component corners, startup, full2kW continuous operation, repeated1s ramps, faults and real source impedance. Establish phase margin and gate/SOA/ringing bounds with appropriate manufacturer models. Close conservative efficiency, natural-convection packaging and every dual-manufacturer BOM item before electrical KiCad placement.

The local and GitHub histories were reconciled after verifying the previously equivalent trees. The original local-only step3 files were preserved before merging; unrelated KiCad history and lock files were left untouched. Source/model provenance and checksums appear in design-history/03-pre-placement-validation/results. Large raw/CSV intermediates remain regenerable and excluded from Git; scalar metrics, decks and review artifacts are tracked.
'''
(ROOT/'design-history/03-pre-placement-validation/reconnected_validation.md').write_text(text)
manifest={}
for pattern in ['spice/*.cir','results/controller_*.json']:
 for p in R.glob(pattern):manifest[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
(R/'results/reconnected_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Updated reconnected validation review and result manifest')
