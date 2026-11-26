# Bare-board fabricator DFM comparison

The LTC3890 protection PCB passes the updated KiCad rules for the reference build. Sierra Circuits is the closest fit for the current artwork. PCBWay and JLCPCB support this board format, with the specific exceptions below to resolve before treating either as a fabrication source.

The screen uses an 8-layer, 200 × 140 × 2.0 mm rigid FR-4 PCB, routed edges, a green solder mask and the manufacturers' nominal 35 µm (1 oz) copper categories. This is a DFM reference construction. Finished copper by layer has yet to be selected for the high-current converter. The board has 552 mechanical through vias, including 93 nominal 0.25 mm holes, for a nominal 8:1 thickness-to-hole ratio. All vias are tented on both sides, outside the component lands.

## Published design limits and KiCad settings

Dimensions are in mm unless marked otherwise. KiCad retains the project's more conservative dimensions where applicable. PCBWay's review tier refers to the intermediate column of its detailed capabilities table.

| Check | Sierra Circuits | PCBWay, 35 µm | JLCPCB, 1 oz multilayer | Current KiCad setting or measured geometry |
| --- | --- | --- | --- | --- |
| Board construction | Rigid service covers the dimensions and layer count. Through-hole ratio up to 10:1, construction dependent | Multilayer maximum 508 × 600. Nominal 2.0 is the published thickness limit for 0.25 mechanical drilling in the applicable column | 8 layers and 2.0 mm supported. Dimensions inside its published panel envelope | 200 × 140 × 2.0. Confirm the minimum hole basis, tool and actual finished thickness with CAM |
| Copper width / different-net space | 0.1016 width at 4 mil, 0.108 space at 4.25 mil | Normal outer 0.127 / 0.1524, inner 0.1016 / 0.127. Review-tier outer 0.127 / 0.127, inner 0.1016 / 0.1016 | 0.09 / 0.09. Different-net SMD pads require 0.15 | 0.15 / 0.15. Test of PCBWay's normal outer spacing produced 65 clearance violations |
| Through-via hole / land | 0.15 minimum mechanical tool. Published minimum finished hole is smaller | 0.25 mechanical in the applicable nominal thickness band. Review-tier via annulus 0.1016 | 0.15 / 0.25 available for multilayer. 0.20 hole recommended | 0.25 drill, 0.55 land and 0.15 nominal via annulus |
| Plated component annulus | 0.1778 (7 mil) DFA guideline | 0.254 normal and 0.2032 review tier | 0.15 minimum, 0.20 recommended | 0.2032 minimum |
| Drill clearances | 0.1524 drill-to-copper guidance for this multilayer class | Review actual finished holes, plating and tolerances against the table | 0.20 via-to-copper and via-to-via, 0.45 between component pad holes, 0.28 PTH hole to trace, 0.30 PTH hole to inner copper, 0.20 NPTH to trace | General 0.25 hole clearance and hole-to-hole. 0.45 PTH pad-to-pad, 0.28 PTH-to-outer trace and 0.30 PTH-to-inner copper |
| Routed copper-to-edge | Within public rigid/DFM edge guidance | 0.25 normal and 0.20 review tier | 0.20 | 0.50 minimum |
| Green mask web / expansion per side | 0.127 standard web and 1:1 openings | 0.1016 normal web and 0.0508 expansion. Review tier 0.0762–0.1016 web and 0.0381 expansion | 0.10 web, 1:1 apertures and 0.09 mask-to-adjacent-trace clearance | 0.127 minimum web, 1:1 openings and 0.09 mask-to-copper DRC. PCBWay's expansion variants both fail at U30 |
| Printed legend | 0.1143 recommended from mask, 0.635 character height recommendation | 0.15 stroke and 0.80 height | 0.15 stroke and pad clearance, 1.00 height | 0.15 silk clearance and minimum measured stroke. 1.00 minimum visible text height |
| Same-net track spacing | No comparable numeric floor used from the cited public checklist | No comparable numeric floor used from the cited public checklist | 0.25 | A separate audit flagged 18 parallel pairs. Native copper clearance covers different-net copper |

Sources for the Sierra Circuits comparison. [40-point Better DFM checklist](https://www.protoexpress.com/tools/pcb-dfm-tool/), [rigid capability](https://www.protoexpress.com/products/rigid-pcb/), [DFM rules](https://www.protoexpress.com/kb/dfm-rules/), [DFA rules](https://www.protoexpress.com/kb/dfa-rules/), [design support FAQ](https://www.protoexpress.com/faq/pcb-design-support-faqs/), [drill spacing](https://www.protoexpress.com/blog/dfm-issues-pcb-manufacturing/), [via tenting](https://www.protoexpress.com/kb/pcb-via-tenting-design-rules-and-fabrication-notes/).

Sources for the PCBWay comparison. [Pre-production checklist](https://www.pcbway.com/blog/PCB_Basic_Information/Check_before_PCB_Production_8b9fc101.html), [detailed drilling, copper and mask tables](https://www.pcbway.com/capabilities.html), [advanced capabilities](https://www.pcbway.com/advanced-pcb-capabilities.html).

Sources for the JLCPCB comparison. [Manufacturing checklist](https://jlcpcb.com/blog/odb-files-pcb-manufacturing), [multilayer capabilities](https://jlcpcb.com/capabilities/Capab), [PCB dimensions](https://jlcpcb.com/help/article/pcb-dimensions), [via covering options](https://jlcpcb.com/help/article/pcb-via-covering).

## Verified results

- **Current project and Sierra reference screen** — KiCad 10.0.3 reported zero DRC findings, zero unconnected items and zero schematic parity discrepancies. ERC and the separate filled-copper geometry check also passed. Existing project-wide ignored checks are listed in the native JSON. The revision increases mask web to 0.127 mm and legend strokes to at least 0.15 mm. A comparison with the previous CAM package confirmed identical copper, paste and outline Gerber artwork after timestamp removal.
- **PCBWay** — Keeping the review-tier copper rules and changing only the mask to 0.0381 mm expansion and 0.1016 mm web produced six solder-mask bridges between different-net pads on the rear of comparator U30. The 0.0508 mm normal expansion gives the same six bridges. With the normal 0.1524 mm clearance applied specifically to the outer copper, the total was 71 findings, including those six bridges. This source needs written CAM approval for the 1:1 openings at U30 and the review-tier spacing, or revised artwork.
- **JLCPCB** — The normal different-net DRC returned zero. An independent audit found 18 parallel same-net track pairs below the published 0.25 mm floor. The pairwise gaps span 0.026777 to 0.238909 mm, and none of the 15 sample points per pair landed in a same-net zone fill. The listed coordinates identify this subset of possible same-net gaps for CAM review. Obtain CAM disposition or revise the flagged routing, and confirm both-side tenting on the selected multilayer service.
- **Copper-weight sensitivity** — A KiCad screen with 0.1524 mm minimum track width and 0.1778 mm clearance on all copper layers produced 503 findings. These limits represent a published PCBWay 70 µm comparison and demonstrate why finished copper by layer must drive the final rules.

## Evidence and rerun

- [Current native DRC](../drc.json), [ERC](../erc.json) and [filled-copper geometry](../geometry_drc.json).
- [PCBWay review-tier mask check](pcbway_mask_review.json), [normal-tier mask and outer spacing check](pcbway_normal.json) and [70 µm sensitivity](pcbway_70um_sensitivity.json).
- [Physical and same-net geometry audit](board_features.json), with [audit script](audit_board_features.py).

From the native project directory, run:

```sh
kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations \
  --format json -o drc.json buck_integrated.kicad_pcb
```

To repeat the PCBWay cases, use a separate copy of the KiCad project for each case. Set mask web to 0.1016 mm and expansion to 0.0381 mm for the review-tier mask case. For the normal case use 0.0508 mm expansion and add a layer-outer clearance constraint of 0.1524 mm. For the 70 µm sensitivity use the original mask, set the project minimum track width to 0.1524 mm and set the global and default net-class clearance to 0.1778 mm. Run DRC on each copy. The JLCPCB supplement uses KiCad's bundled Python and the native board as arguments to the audit script, followed by the output JSON path.

Before fabrication, get the selected vendor's construction-specific CAM review for finished copper by layer, minimum hole/tool basis, final thickness and tolerance, plating, mask registration, tenting, routing and the large inductor and power-collector holes. No vendor CAM acceptance has been obtained. The Gerber job stack values are export defaults and fabrication release remains on hold.
