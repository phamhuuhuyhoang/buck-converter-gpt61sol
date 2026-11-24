# Datasheet layout audit and controller-cell rework

November 24, 2026. User directed continued design with efficiency optimization deferred. Requirements revision 0.8 records that priority; earlier efficiency targets are reference values, not a reason to stop correctness work. Loss calculations remain necessary for thermal sizing.

## Decision

The saved full-board `1cab5e5` geometry is preserved, but **is not accepted as a datasheet-compliant power layout**. Its zero native DRC established spacing and net connectivity only. A separate two-phase, 55-component native KiCad trial now evaluates a revised structure before disturbing all six power stages. **The trial is not accepted for replication or fabrication.** Nine local power-copper connections remain open, and actual gate/return coupling and commutation geometry are unqualified. No manufacturing package or new full-system schematic release is claimed.

## Reference basis

Reviewed TI LM5143A-Q1 datasheet SNVSCC1, sections 12.1–12.2 and figures 12-1–12-4, and the referenced LM5143-Q1EVM-2100 guide SNVU623B, section 7.3. Key checks are short gate loops, 0.65 mm gate trunks, adequate vias, local bypassing, paired sensing, shielding and local analog/power-ground connection. TI's example is a structural reference, not a 2 kW current rating. The no-HDI/no-via-in-pad instruction remains active; the exposed-pad heat path is consequently a deliberate deviation requiring thermal verification.

- [TI controller datasheet](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf)
- [TI EVM guide](https://www.ti.com/lit/ug/snvu623b/snvu623b.pdf)

## Measured baseline and trial

| Item | Full-board baseline, phases 1–2 | Isolated trial |
|---|---:|---:|
| Aggregate gate-family copper length, including branches | 283.09 mm | 221.27 mm (21.8% less) |
| Fraction of that copper at least 0.65 mm wide | 0% | 92.4% |
| Controller side | Back, opposite power MOSFETs | Front, same side as MOSFETs |
| Analog star | Output-terminal region; 141.08 mm from U1 AGND pin | RAG1 behind U1 at the same X/Y center |
| Phase-1 HB-to-bootstrap-pad geometric span | 10.89 mm | 7.32 mm |
| Phase-1 SW-to-bootstrap-pad geometric span | 14.00 mm | 5.25 mm |
| Component/pad subset | Full 283-item schematic | 55 footprints / 191 matching pad-net checks |
| Via construction | Conventional through only | 79 conventional through only; no via-in-pad or filled/capped vias |
| Nominal minimum audited land-to-pad gap | 0.1153 mm | 0.1243 mm |

The full-board AGND-pin-to-star distances are 141.08 / 87.86 / 39.85 mm for U1/U2/U3. All 836.50 mm of audited gate-family routing across the old six-phase layout is below 0.65 mm. These are geometry measurements, not extracted impedances. Net length includes branches and is not closed-loop perimeter or delay matching.

The trial separates an upper quiet-signal fanout from the lower driver sector. Quiet signals use an ordinary 0.60/0.30 mm through-via ring; gate trunks use 0.65 mm copper, with 0.20 mm fine-pitch escapes and 0.60/0.30 or 0.80/0.30 mm through-vias. Gate turn-off outputs have separate conventional escapes to avoid the quiet-signal ring. All vias are explicitly tented and unfilled/uncapped. Four 0.60/0.30 mm corner thermal vias per controller connect through 0.65 mm surface straps outside the EP solder land. Signal routing precedes the wide driver routing. The trial retains the original component values and 125 kHz operating proposal; no efficiency-driven component search was performed.

These are improvements, not blanket compliance. Bootstrap spans remain longer than desirable and need another placement pass. Fine-pitch necks are an explicit engineering exception: 0.65 mm parallel trunks cannot fit a 0.50 mm pin pitch with 0.15 mm clearance. The neck lengths and actual current loops require review. CS/VOUT connections are electrically complete but their pairing, layer assignment and coupling have not been signed off.

## Conditional calculations

`analysis/step9/prelayout_screen.py` records the geometry/conductor screens; `audit_existing_layout.py` records baseline measurements. This is a layout-stage conditional analysis, not a new passed full-converter worst-case analysis.

- The maximum equal parallel trace width on the 0.50 mm pin pitch is 0.35 mm at 0.15 mm clearance. The trial uses short 0.20 mm necks before the wide trunks; long narrow gate routing is not accepted as the final geometry.
- A 0.80/0.30 mm through-via has 0.25 mm nominal annulus. A 2.0 mm board / 0.30 mm drill gives 6.67:1 thickness/drill ratio. These are nominal dimensions; plating, registration and stackup remain unapproved.
- Assuming 70 µm copper at 100°C, a 10 mm × 0.65 mm trunk is approximately 4.98 mΩ. An illustrative 3.6 mm × 0.20 mm neck adds 5.83 mΩ. Their combined conductor drop at a 4.25 A gate-current pulse is about 46 mV, excluding driver, resistor, via and inductive effects. This does not establish current rating or dynamic gate voltage.
- An ideal 10 mm long, 0.65 mm wide broadside pair separated by 0.10 mm has an approximate parallel-strip inductance of 1.93 nH. At 4.25 A / 10 ns this alone corresponds to about 0.82 V. This idealized sensitivity example excludes fringing, device/package inductance and vias. The actual trial has not been shown to have this paired geometry; extraction and transient switching simulation are mandatory.
- The full design still requires 326.531 A output capability at 2 kW / 6.125 V, and 100 µs settling after the specified CPL ramps. No current-capacity, thermal, bias-sequencing or transient failure is closed by these routing changes.

## Actual saved native checks

| Check | Result |
|---|---|
| Original schematic pad/net subset | 191/191 pass; full-system schematic parity is not claimed for an isolated subset |
| Micro/blind/buried vias | 0 |
| Via land in a component solder pad | 0 |
| Filled/capped vias | 0 |
| Shorts / clearance / courtyard findings | 0 / 0 / 0 |
| Remaining native findings | 9 redundant/single-layer via warnings and 3 dangling-track warnings |
| Remaining unconnected native items | **9**: VIN_PROTECTED ×5, PGND ×1, SW1 ×2, SW2 ×1 |
| Gate, bootstrap, VCC, sense, feedback, compensation, soft-start and enable nets | No unconnected items in this saved trial |

See `kicad/controller_cell_review/drc.json`, `open_power_connections.csv` and `analysis/step9/results/cell_checks.json`. The native DRC is **not clean**. Some unconnected reports are separate filled islands of the same zone; they must be resolved by a current-path design, not hidden through exclusions. The power polygons are exploratory envelopes and must be reworked around actual commutation paths. The trial has no inductors, shunts, output bank, power terminals, auxiliary regulator or clock generator and cannot operate as a standalone converter.

## Required next design work

1. Rework the nine local power-copper connections, including input feed and SW islands; prove broad power-path continuity without relying on narrow routing bridges. Minimize and extract the commutation loops before calling the cell accepted.
2. Pair each gate drive with its actual source/ground return, shorten bootstrap and bypass paths further, then simulate switching stress and verify driver current and dead time.
3. Resolve the full three-controller ground architecture and remote output-voltage reference in the schematic. **Do not simply replicate RAG1 three times onto the existing global AGND net.** Local ties, shared COMP/SS reference noise, power-ground drop and the output-negative Kelvin boundary must be analyzed together. A differential remote-sense circuit or a bounded return-drop budget may be necessary.
4. Resolve VCCX/VIN sequencing and bootstrap drive margin, then revise compensation against the 100 µs CPL requirement and implement autonomous local fault/clock-loss shutdown. The old 64-case transient failures remain open.
5. Verify controller and MOSFET cooling with no in-pad thermal vias, and complete manufacturer-qualified parts, current collectors, mechanical fit and prototype tests. Efficiency optimization remains deferred.

Only after these cell-level checks pass should the full-board schematic and PCB adopt the geometry. The original full-board project remains at `kicad/layout_review/buck_integrated.kicad_pro`; the trial is `kicad/controller_cell_review/controller_cell.kicad_pro`. Both remain held from fabrication and energizing.
