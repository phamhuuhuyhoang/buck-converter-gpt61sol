# TI layout audit and revised controller cell

The subsequent [step 10 routing-quality revision](../10-routing-cleanup/routing_quality.md) updates both saved boards and drawings. Numerical routing measurements below describe the step 9 checkpoint; current checks and hashes are in step 10. Electrical/system holds below remain applicable.

November 24, 2026. **The revised two-phase cell passes geometric routing checks: zero native DRC findings, zero open connections and ten direct power-copper checks.** Full-board integration, electrical performance and manufacturing release remain held.

The user directed continued design without efficiency optimization. Requirements revision 0.8 records that priority. Earlier efficiency targets remain reference values; correctness work proceeds independently of efficiency-driven optimization. Loss calculations remain necessary for thermal sizing.

## Scope and reference basis

The original full-board `1cab5e5` checkpoint remains in `design-history/kicad/layout_review`. A zero DRC result did not establish suitable gate routing or grounding. Rework is evaluated first in `design-history/kicad/controller_cell_review/controller_cell.kicad_pcb`: 55 existing schematic components, including U1 and power stages 1–2. This isolated cell has no inductors, shunts, output bank, power terminals, auxiliary source or clock generator. It cannot operate as a standalone converter; no new full-system schematic parity or performance acceptance is claimed.

Reviewed the TI LM5143A-Q1 datasheet SNVSCC1 sections 12.1–12.2, figures 12-1–12-4, and referenced EVM guide SNVU623B section 7.3. Checks address short gate loops, 0.65 mm trunks, local bypassing, paired sensing, shielding and local ground connection. The EVM is a structural reference, not a 2 kW rating. No-HDI/no-via-in-pad remains mandatory; the resulting EP heat path requires thermal verification.

- [TI LM5143A-Q1 datasheet](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf)
- [TI LM5143-Q1 EVM guide](https://www.ti.com/lit/ug/snvu623b/snvu623b.pdf)

## Implemented cell structure

The controller and MOSFETs occupy the same board face. Gate pull-downs sit behind their own MOSFET gate/source region, avoiding cross-drain gate routes; keep the drain heat-spreading region and eventual heatsink/assembly clearance under review. Input MLCC negatives use paired local through-vias into ground, and input positives have local stitching into the input collector. VCC bypass returns and controller PGND escapes have explicit local ground connections. Bootstrap capacitors moved closer to their pins.

In1.Cu and In5.Cu are reserved ground planes; In2.Cu is the input collector. **No foreign signal tracks cut these planes.** Continuous inner signal chains were reassigned to In3/In4/In6 or cleared back-side corridors, preserving through-via connectivity and trace widths. This removed the isolated ground-plane region observed in the earlier trial. Power plates use polygon pours with filleted outlines; nine local round reliefs remove the audited acute tips.

RAG1 is directly behind U1 rather than at the output-terminal region. This demonstrates the local connection for one controller only. It does not resolve the full three-controller ground/remote-feedback architecture, and must not be copied three times onto the existing global AGND net without schematic analysis.

## Measured comparison

| Metric | Original full-board phases 1–2 | Revised isolated cell |
|---|---:|---:|
| Aggregate gate-family copper, including branches | 283.09 mm | 171.11 mm (39.6% less) |
| Fraction at least 0.65 mm wide | 0% | 90.2% |
| Controller / MOSFET placement | Opposite faces | Same face |
| U1 AGND-pin distance to RAG1 center | 141.08 mm | Local tie behind U1 |
| Phase-1 HB-to-bootstrap-pad straight-line span | 10.89 mm | 5.55 mm |
| Phase-1 SW-to-bootstrap-pad straight-line span | 14.00 mm | 3.20 mm |

The old six-phase board has 836.50 mm of audited gate-family routing below 0.65 mm. Its AGND-pin-to-star distances are 141.08 / 87.86 / 39.85 mm. Net lengths include branches and are not loop perimeter or extracted impedance. The trial's longest gate-family net is branched BG1 at 23.65 mm; actual drive/return coupling still requires review.

The remaining narrow gate copper is 0.20 mm fine-pitch escape routing. This is an explicit engineering exception: 0.65 mm parallel trunks cannot fit 0.50 mm pin pitch with 0.15 mm clearance. Neck length, current and loop impedance remain acceptance items. Bootstrap spans are improved but are not proof of adequate bias or minimum loop area. Sense nets are connected; their differential coupling and shielding have not been signed off.

## Actual native verification

| Check | Saved result |
|---|---|
| KiCad 10.0.3 native DRC | **0 findings, 0 open connections; no exclusions** |
| Original schematic component/pad subset | 55 footprints; 191/191 pad-net checks pass |
| Via construction | 110 through-vias, 0.30 mm drills; zero micro/blind/buried or in-pad vias; tented, unfilled/uncapped |
| Minimum audited land-to-pad separation | 0.1243 mm nominal |
| Direct copper checks | 10/10 pass: eight phase plates plus input and high-current ground collectors |
| Phase plates | Each SW island contacts QH source pins and both low-side drains; each input plate contacts QH drain pins and all four MLCC positives; each low-side source plate contacts all three source pads |
| Collector contact checks | One In2 input island contacts all 14 input vias; one In1 ground island contacts all 30 selected 0.80 mm ground stitches |
| Signal tracks on reserved ground/input planes | 0 |
| Power-zone shaping | 10 filleted zones; zero audited acute corners ≤45.01° with adjacent edges ≥0.05 mm |

These checks do not establish ampacity, current sharing, thermal behavior, tolerance-qualified fabrication or full-system schematic parity. The `open_power_connections.csv` register is now empty. Detailed evidence is in `design-history/09-controller-cell-rework/results/cell_checks.json`, `cell_power_paths.json`, `copper_audit_cell.json`, `plane_reservation.json`, and the native cell `drc.json`.

The earlier `d620244` trial retained nine power-copper gaps. They were closed by changing local return/placement structure and collector connectivity, rather than treating thin routing bridges as accepted power paths. The original full-board native PCB remains unchanged during this cell study.

## Conditional worst-case implications

`prelayout_screen.py` records the geometry/conductor screen. It is not a passed full-converter worst-case analysis.

- At 0.50 mm pitch and 0.15 mm clearance, equal parallel traces are limited to 0.35 mm width. Short diverging escapes are necessary; long narrow gate trunks are not accepted as the final structure.
- A 0.80/0.30 mm via has 0.25 mm nominal annulus; thermal/quiet vias use 0.60/0.30 mm. A 2.0 mm board / 0.30 mm drill is 6.67:1 thickness/drill ratio. Stackup, plating and registration tolerances still need fabricator approval.
- Assuming 70 µm copper at 100°C, a 10 mm × 0.65 mm trunk is 4.98 mΩ; an illustrative 3.6 mm × 0.20 mm neck adds 5.83 mΩ. At a 4.25 A pulse, their conductor drop is about 46 mV, excluding driver, gate resistor, via and inductive effects. This is not a current rating or dynamic gate-voltage guarantee.
- An ideal 10 mm × 0.65 mm broadside pair at 0.10 mm spacing has approximately 1.93 nH in a parallel-strip approximation. At 4.25 A / 10 ns that corresponds to 0.82 V. This is a sensitivity example, not extraction of this cell: vias, branches, fringing and device/package inductance are excluded.
- Four corner thermal vias connect through 0.65 mm surface straps outside each EP solder land. This differs from direct in-pad heat transfer and needs junction-temperature analysis and hardware verification at 40°C ambient.

The full converter still requires 326.531 A capability at 2 kW / 6.125 V, 100 µs settling after the specified CPL ramps, natural-convection cooling and the complete assembly density target. Those requirements are unchanged.

## Next acceptance gates

1. Extract and simulate each drive/source-return loop and the commutation loops. Check gate voltage, source bounce, dead time, ringing and bootstrap refresh; review pin necks and paired sense routes.
2. Resolve local ground domains, shared COMP/SS reference noise, power-ground drop and the output-negative Kelvin reference together. Do not simply add three local AGND/PGND ties to the existing global net. Differential remote sensing or a bounded return-drop budget may be needed.
3. Fix VCCX/VIN sequencing and establish bootstrap-drive margin. Retained bias values are provisional; the isolated cell does not fix the original sequencing defect.
4. Revise and validate compensation against the 100 µs CPL requirement and implement autonomous local fault/clock-loss shutdown. The prior 64-case transient failures remain open.
5. Qualify source/clamp behavior, hot copper/via/contact currents, cooling, mechanical fit and independent-manufacturer alternates. Local polygons and collector contact areas are not 2 kW thermal/current proof.

After these checks, integrate the accepted cell into the full schematic and PCB and repeat full-system verification. Efficiency optimization is deferred; losses must still support thermal sizing. **No fabrication, assembly or energization release is issued.**
