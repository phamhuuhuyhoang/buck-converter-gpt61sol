# Power-copper and fillet revision

> Process update: the current native board supersedes the historical HDI/via-in-pad proposal. See [conventional through-via revision](../08-conventional-vias/conventional_vias.md) for current manufacturing-process and verification results. Historical iteration descriptions below are retained for traceability.


November 24, 2026. Baseline: `2f24ead`. The authoritative edited board remains `design-history/kicad/layout_review/buck_integrated.kicad_pcb`; the schematic, footprints and component locations are unchanged.

## Changes

- Replaced **156 current-path track segments** with solid native polygon pours. The six power cells now have broader MOSFET switch plates, inductor-to-shunt copper, separate series-shunt bridges, post-shunt output tabs, low-side source returns and input-ceramic return patches.
- Added a front protected-input collector and a broad back-side return collector connecting the input return, both output-return terminals and the output-capacitor bank. Existing internal input, output and return planes remain part of the current path.
- Merged touching output tabs into their corresponding upper/lower collector outlines, and merged bulk-input extensions into the internal input plane. This avoids intersecting same-priority zone seams. There are **46 native zones**, all with solid pad connections and native corner fillets. Power-zone fillet radii range from 0.4 to 1.5 mm; minimum copper-feature settings are generally 0.5–0.8 mm. The quiet AGND plane retains its 0.2 mm feature setting.
- Added **18 native track-arc fillets**, with 0.3–0.4 mm radii, at suitable unlocked power-net corners. Pad escapes, vias, branches and locked Kelvin routes were excluded from that operation.
- Applied **100 local rounded copper-relief cutouts** to remove clearance-generated acute tips. These are copper-only artwork features. The only added drilled features are four 0.30 mm plated stitching vias with 0.65 mm copper diameter at the first input-bulk feed.

The front input pour is partitioned by existing routing; input collection deliberately uses the front copper, the internal input plane, plated pads and via banks together. A short, 3 mm nominal back-side copper feed connects CIBULK1 to the main input-plane region through the four new vias. These plane-only stitching vias have explicit VIN_PROTECTED assignments and the free-via flag so connectivity rebuilding retains their assigned net.

Switch-node copper is confined to each MOSFET-to-inductor path. Its changed area requires parasitic/EMI review. Solid zone connections need assembly/heating review; these edits do not establish solderability or current ratings.

## Kelvin boundaries

All **16 locked Kelvin/terminal-sense track segments** retain their original UUIDs, endpoints, widths, nets and layers. The new shunt-input and post-shunt output pours stop inside the measuring terminal on the sense-lead side. They do not contact the corresponding sense trace outside that terminal. The back return collector leaves the terminal-to-RAG1 return tail clear outside JOUTN1's pad.

An independent polygon-intersection audit compares each protected trace with same-net filled copper outside its measuring terminal. All 16 routes pass, with zero prohibited overlaps. The new pours do not bypass either series shunt.

## Verification

| Check | Result |
|---|---|
| Native KiCad 10.0.3 DRC | 0 findings, 0 open connections, 0 schematic/PCB parity issues; no exclusions |
| Footprint/pad/net comparison | 892 pad/net checks pass; 283 schematic components and four mounting holes remain |
| Controller/clock connectivity | 357 functional pin/net checks and six series-shunt checks pass |
| Direct filled-copper power paths | 38 checks pass: all phase switch/output/shunt/source paths, back return collection and multilayer input collection |
| Input collection | All 37 required terminals connect using filled zones and plated pads/vias, with narrow tracks excluded from the continuity graph |
| New input stitching vias | All four verified as VIN_PROTECTED |
| Acute filled-copper tips, included angle ≤45.01° and both adjacent edges ≥0.05 mm | **159 before, 0 after** |
| Protected Kelvin tails | 16 unchanged; zero same-net pour overlaps outside their measuring terminals |

The angle audit applies to actual refilled zone outlines and hole boundaries on all copper layers. It excludes sub-0.05 mm polygon facets and does not claim that every package-pad edge or signal-track junction has been rounded. The native board and plotted copper were inspected after refilling.

## Review files and reproduction

- `design-history/kicad/layout_review/power_copper_top.pdf` and `.png`: copper-only front view.
- `layout_top.pdf`, `layout_bottom.pdf`, `layout_copper_layers.pdf`: refreshed placement/copper and eight-layer views.
- `design-history/07-power-copper/results/revision_summary.json`: concise metrics.
- `copper_audit_before.json`, `copper_audit_after.json`, `power_island_checks.json`: geometry and current-path evidence.
- `power_pour_changes.json`, `track_fillets.json`, `sliver_relief_history.json`, `bulk_input_via_bank.json`: changes and locations.

The scripts in `design-history/kicad/layout_review` are revision operations, not instructions to overwrite a manually edited board. Restore a separate copy of the baseline before using `improve_power_pours.py`; apply the track-fillet and bulk-feed scripts once, audit, then apply/refill/audit sliver reliefs until no target tips remain. Every edited version requires fresh native DRC. `render_review_previews.js` renders the native PDF plots on macOS.

## Qualification remains open

Geometric continuity does not establish 326 A output capability. Pad/lead constrictions, via current sharing, copper thickness/plating, collector/terminal resistance, temperature rise and thermal performance still need extraction and qualification. The earlier compensation/CPL failures, gate-bias and VIN/VCCX sequencing issues, source/fault protection, cooling/density and manufacturer-alternate holds remain unchanged. This is an engineering-review revision, not a fabrication, assembly or energization release.
