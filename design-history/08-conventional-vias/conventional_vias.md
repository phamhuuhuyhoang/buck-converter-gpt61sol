# Conventional through-via revision — November 24, 2026

User instruction: remove HDI microvias and filled/capped via-in-pad. Baseline: Git `36e80a4`. The authoritative native project remains `design-history/kicad/layout_review/buck_integrated.kicad_pro`.

## Implemented construction

All 33 B.Cu/In6.Cu laser microvias are removed. The controller exposed-pad in-pad thermal vias are removed, along with three redundant vias whose copper lands overlapped power-component PTH lands. The saved board has **482 conventional F.Cu–B.Cu through-vias, zero micro/blind/buried vias, zero via lands in component pads, and zero filled/capped/plugged/covered vias**. Both faces are explicitly solder-mask tented. Tenting is a mask operation; it does not request copper capping or resin filling.

The replacement controller fanout uses 0.60 mm lands / 0.30 mm mechanical drills. Four corner thermal vias per controller lie outside the exposed-pad and peripheral lead copper; short 0.25 mm B.Cu straps connect the exposed pad to them. Additional gate escapes occupy the lead-to-exposed-pad gaps without overlapping either solder land. These vias are under the package body, but are not in the component copper pads. The solder-mask/paste process and assembly tolerances still require assembler approval.

Forty-two footprints moved to clear the opposite-face lands: six high-side MOSFETs and their gate resistors, gate pull-downs and bootstrap parts, plus six VCC bypass capacitors. Controllers, low-side MOSFETs, inductors, shunts and locked sense boundaries retain their positions. All affected nets were rerouted. Redundant single-layer vias and orphan track tails were removed. Intermediate proposal JSON files record construction steps, not the final inventory.

`buck_integrated.kicad_dru` now prohibits micro/blind/buried vias and requires at least 0.10 mm physical clearance between every via copper land and component pad, including pads of the same net. The ordinary different-net copper rule remains 0.15 mm. All vias are explicitly unfilled/uncapped; `audit_conventional_vias.py` also checks the actual via types, layer spans, process modes, pad clearance and board hash. The HDI escape generator and historical initial-layout generator now stop rather than overwrite the revised board.

## Verification of the saved board

| Check | Result |
|---|---|
| Native KiCad 10.0.3 DRC | 0 findings; no exclusions |
| Unconnected / schematic parity items | 0 / 0 |
| Schematic/ERC | 283 items, five sheets; 0 ERC findings |
| Physical pad/net checks | 892 pass |
| Functional pin / shunt-series checks | 357 / 6 pass |
| Minimum audited via-land-to-pad separation | 0.1153 mm nominal |
| Through-drill inventory | 14 × 0.20; 366 × 0.30; 72 × 0.35; 30 × 0.40 mm |
| Direct power-copper continuity | 38/38 paths pass, including the 37-terminal multilayer input graph |
| Locked Kelvin/terminal-sense tails | All 16 unchanged; zero pour overlap outside measurement pads |
| Copper-pour geometry | 46 filleted zones; 27 additional round relief cutouts; zero audited tips ≤45.01° with adjacent legs ≥0.05 mm |

See `design-history/08-conventional-vias/results/conventional_via_audit.json`, `copper_audit_after.json`, `power_island_checks.json`, plus the native `drc.json` and `review_checks.json`. Refreshed top/bottom/eight-layer PDFs and the 3D review rendering are beside the native project. The check concerns copper geometry, not solder-mask web qualification or actual current distribution.

## Worst-case implications and release limits

The nominal 2.0 mm board with 0.30 mm through drills has a 6.67:1 thickness/drill ratio. Fourteen retained 0.20 mm mechanical drills have a 10:1 ratio; they are not HDI laser vias, but require explicit fabricator approval. No fabricator, stackup, drill tolerance or minimum finished plating is approved. The 0.1153 mm minimum pad separation and 0.15 mm new-via nominal annulus are geometric values, not tolerance-qualified fabrication guarantees. Do not infer a named board-house capability from this DRC pass.

Moving heat-transfer vias outside the exposed pad changes the thermal path: heat must travel through the surface straps before reaching the barrels and internal planes. Recalculate controller junction rise with actual dissipation, copper/plating thickness and plane contact, then validate it on hardware at 40°C ambient. This revision does not establish an equivalent thermal resistance to the old in-pad construction.

Gate/boot routes now include additional through-vias and narrow 0.15 mm connectivity segments. Aggregate routed copper length is not loop inductance; the longest gate-family net is LOL1 at 45.33 mm and GH2 has five vias. These are review flags: extract each drive/return loop and verify ringing, dead time, bootstrap refresh and VGS stress before power testing. DRC establishes connectivity and spacing only.

The power-path screening requirement remains 326.531 A at 2 kW / 6.125 V. Filled-island connectivity does not prove copper, via, collector or contact ampacity. Existing losses, CPL settling, gate bias, VIN/VCCX sequencing, protection, natural-convection thermal/density and qualified dual-manufacturer sourcing remain open. The prior 64-case CPL settling failures and unmet 96% half-load efficiency target are unaffected by this process change. **Engineering review draft only; not for fabrication, assembly or energizing.**
