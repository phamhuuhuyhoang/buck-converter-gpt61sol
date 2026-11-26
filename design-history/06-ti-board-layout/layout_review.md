# Six-phase PCB layout review

> Process update: the current native board supersedes the historical HDI/via-in-pad proposal. See [conventional through-via revision](../08-conventional-vias/conventional_vias.md) for current manufacturing-process and verification results. Historical iteration descriptions below are retained for traceability.


Review session: November 24, 2026, America/Los_Angeles. Requirements revision 0.7 remains unchanged. This is an engineering review draft; it is not a fabrication, assembly, or energization release.

## Review scope

The 200 × 140 mm, eight-layer board places all 283 electrical schematic items and four non-BOM mounting holes. It retains the selected six-phase/125 kHz power stage and three LM5143A-Q1 controllers. Forty-eight output bulk capacitors, six input bulk capacitors, eighteen additional input ceramics, six negative sense taps, one terminal-feedback tap, and eight power/auxiliary landing-pad interfaces extend the previous 196-item draft. Native files are in `design-history/kicad/layout_review`; earlier projects and the user's open study/history/lock files are preserved.

The physical phase pairs are:

| Controller | Top phase / intended angle | Bottom phase / intended angle | Pair center X |
|---|---|---|---|
| U1 | 1 / 0° | 2 / 180° | 44 mm |
| U2 | 3 / 60° | 4 / 240° | 99 mm |
| U3 | 5 / 120° | 6 / 300° | 154 mm |

Each controller is on the back between its two power stages. MOSFETs, inductors and power shunts are on the front. Opposing power-cell placement preserves electrical pin orientation by rotating the bottom-row components 180°. Output capacitance occupies both long edges; input ceramics sit near the MOSFET pairs. The small bias supply and clock/reset logic are on the back. The custom body models are maximum-envelope illustrations, not detailed manufacturer mechanical models. No heatsink, clamp, insulating sheet, busbar or rated terminal hardware is included in the 3D rendering.

The current copper geometry is updated by the [power-pour and fillet revision](../07-power-copper/power_copper_revision.md). Its verification supplements this conditional electrical/WCA report.

## Current paths and sensing

The initial copper proposal uses local switch islands, 3–4 mm power connections, source/drain via banks, two internal PGND planes, an internal input collector and an output collector around the top/bottom/right edges. These are review geometries, not a 326 A ampacity assertion. The PCB needs an independently designed collector/busbar and thermal solution; plain pours are not accepted as the final current path. Copper plating, finished copper thickness, current distribution and joint resistance need fabricator review and extraction.

The positive-current-sense 10-ohm filters are next to the shunt inputs. New RVS1–RVS6 zero-ohm taps separate each phase's post-shunt VOUTSNS signal from its power net; these feed the corresponding controller VOUT pin and differential sense-filter capacitor. RFBV1 separates VOUT_FB at JOUTP1 from the power collector. The RAG1 ground star is near JOUTN1. Locked back-side terminal tails connect the sense network to those physical terminal pads without an intermediate local power-plane via. This records the intended Kelvin boundaries; extracted sense error, coupling and actual contact voltage still need review. The two output terminal pairs can have different voltages under load; JOUTP1/JOUTN1 is the selected feedback pair.

| Interface | Function | Limitation |
|---|---|---|
| JIN1 / JIN2 | Protected main input / return | Requires external, independently verified fault isolation, clamping and current limiting for any prototype work |
| JOUTP1 / JOUTN1 | Output pair and voltage-feedback reference | M5 landing pads only; actual rated collector/lug/fastener system not selected |
| JOUTP2 / JOUTN2 | Second output collection pair | Requires verified current sharing and terminal-to-terminal regulation |
| JAUX1 / JAUX2 | VIN_RAW auxiliary input / return | Low-current auxiliary only; no on-board connection shorts VIN_RAW to VIN_PROTECTED |
| JCTRL1 | RUN/FAULT permits and PG monitoring, 3.3 V logic | Prototype header; not a power connector or autonomous protection system |

**Additional bias-sequencing hold:** TI requires controller VIN to remain above an externally driven VCCX during all conditions. Here VIN is on VIN_PROTECTED while the auxiliary supply is on VIN_RAW. An external main-rail interruption could therefore leave VCCX powered with controller VIN low. The supply-sequencing/isolation/discharge circuit must be revised and verified before energizing; do not assume that disabling EN resolves this pin-level condition.

Default RUN/FAULT permits remain low. The clock-started flag does not detect later clock loss. No autonomous fault latch/watchdog or high-side-short isolation has been completed. The bench supply's 150 A / 10 us / three 60 s retries / power-cycle reset behavior remains an external assumption; it does not bound discharge of the bench output capacitors or the converter capacitor bank.

## Package audit and manufacturing questions

Eight custom footprint types are supplied with documented logical pin numbers. Other footprints come from KiCad 10's standard libraries. See `design-history/kicad/layout_review/package_audit.csv` for source drawings, changes and open checks.

- TI Q5B uses the manufacturer's drain copper pattern, reflected 180° to put source pins 1–3 and gate pin 4 on the left. The large drain pad shares number 5 with its edge connection; pins 5–8 all remain explicit. Stencil apertures are a review proposal and need assembler approval.
- The controller uses the **RHA0040N 3.3 × 3.3 mm exposed-pad drawing**. Other similarly named RHA library footprints with different exposed pads were not substituted. The exposed-pad vias and any signal vias entering SMD pads require a fill/cap/tenting and paste audit.
- The small auxiliary regulator uses a custom RPE0009B nine-pin pattern, including split same-number rectangles for the corner L-shaped lands.
- **The Würth 74437625200122 is a through-hole part.** Its staggered lead centers follow the source drawing. The review footprint proposes 6.0 mm round holes to clear the maximum rectangular-lead diagonal; this deliberately differs from the manufacturer's 5.0 × 4.2 mm rectangular hole pattern and requires vendor/fabricator approval. It must not be silently released as the recommended land pattern.
- **Würth's 85.7 A / 40 K rating uses a 40 mm wide, 1,000 µm copper test fixture.** This board's tentative copper construction does not reproduce that test condition. The part's typical 156.9 A saturation point is not a guaranteed hot-current bound.
- The two-terminal Bourns shunt pattern and Kelvin take-off location need confirmation against the manufacturer's sense-point geometry; whole-terminal TCR and copper/contact errors remain in the accuracy budget.
- The 47 µH auxiliary inductor's 6 × 6 mm footprint is an explicit provisional envelope with no approved exact part. M5 collectors are custom PCB landing-pad features, not qualified connectors.

**HDI review proposal:** controller escapes now include 0.30 mm copper / 0.10 mm drill laser microvias between B.Cu and adjacent In6.Cu. This requires a sequential-build stackup, filled/capped via-in-pad processing and explicit fabricator/assembler approval. It is not a standard through-hole eight-layer fabrication specification. Routing these escapes does not qualify gate-loop inductance or manufacturability.

Tentative stackup for discussion: 70 µm outer copper, 35 µm inner copper, total 2.0 mm board thickness. A symmetric dielectric proposal is 0.10/0.20/0.20/0.65/0.20/0.20/0.10 mm between the eight copper layers. These dimensions sum to 2.0 mm before mask/finish allowances. No fabricator-approved stackup, finished plating, material system or impedance construction has been established.

## Conditional worst-case analysis and corrections

`design-history/06-ti-board-layout/prelayout_calcs.py` records calculations performed before the extra bulk/interface components were added. Results and a broader transient screen are in `design-history/06-ti-board-layout/results`.

| Topic | Result | Review consequence |
|---|---|---|
| Output bank | 48 × APSG160ELL272MJ20S, 2700 µF / 16 V, 8 mΩ maximum at 20°C / 100–300 kHz | 129.6 mF nominal; 103.68–155.52 mF initially |
| Capacitance with initial ±20% and an additional ±20% endurance allowance | 82.944–186.624 mF | Extend aggregate sensitivity to 80–190 mF; temperature/frequency-dependent capacitance still unqualified |
| Conditional cold/aged bank ESR plus assumed 0.2 mΩ layout allowance | 0.5125 mΩ | Screening combination only; high-frequency ESR specification does not bound all control-band impedance |
| Catalog leakage at rated voltage, all 48 capacitors | 0.41472 A; 2.592 W if that current bound is charged against 6.25 V | Include leakage in the revised loss budget; this is not measured leakage at 6.25 V |
| Maximum bank energy at 6.4375 V using the extended capacitance bound | 3.867 J | Discharge and short-circuit energy remain relevant after source shutdown |
| Broader 64-case CPL proxy, unchanged provisional compensation | All 64 miss settling and the voltage budget with the additional 1.5% static reserve; approximately 483–743 µs after the sampled actual-power endpoint | No transient qualification or passed compensation claim |
| Raw sampled voltage range | 6.06586–6.42913 V | Raw ±3% band is met in these proxy cases; the reserved static-error budget is not |
| Bootstrap bias | Earlier conditional 4.527 V at assumed 0.30 V diode drop; 4.377 V at 0.45 V | Gate-drive margin is still unqualified; the layout does not fix it |
| One illustrative 180 mm × 20 mm × 2 mm copper collector at 100°C, full 326.53 A along its full length | 33.3 mV drop and 10.87 W per rail, excluding joints | Concentrated-feed bound; actual distributed two-ended collection requires a segmented model and extraction |
| Board-envelope height allowed by density | 27.704 mm for 200 × 140 mm | The coil's 22.75 mm maximum body plus 2 mm PCB leaves only 2.954 mm for everything below the board and hardware/clearances; the back header, thermal solution and hardware are unresolved |

**Soft-start correction:** the previous step-5 calculation incorrectly summed six soft-start charging sources. In this primary/secondary configuration only primary SS1 provides the specified 16/21/28 µA charging current; the other SS pins present leakage. The 2.2 µF shared capacitor therefore gives about **62.9 ms nominal**, with a conditional approximately 37.3–101.1 ms range using capacitor/current/reference/leakage bounds. The old 11 ms nominal figure is superseded. Startup with a physical CPL/UVLO contract remains unverified.

The previous 95.487% conditional half-load efficiency estimate excludes the complete updated bulk/leakage/collector/layout loss model and must not be carried forward as a qualified result. Even adding only the conservative 2.592 W leakage allowance lowers that illustrative estimate to about 95.25%. The 96% target remains unmet. Natural-convection operation at 2 kW/40°C and complete-assembly density have not passed.

<!-- ACTUAL_REVIEW_STATUS_START -->
## Saved verification checkpoint

KiCad 10.0.3 native results for this saved board:

| Check | Result |
|---|---|
| Schematic | 283 electrical components, 5 sheets; zero ERC findings |
| Physical parity | 892 pad/net checks pass; zero native schematic/PCB parity issues |
| Functional connectivity | 357 controller/logic pin checks and six series-shunt checks pass |
| PCB | 287 footprints; 6086 segments/vias; 46 zones; 0 microvias |
| Unconnected native DRC items | **0 open**; see `open_routes.csv` |
| Other native DRC findings | **0**: none |
| Shorts and copper-clearance findings | 0 shorts; 0 clearance errors |
| Narrowest routed gate-family segment | 0.150 mm; electrical loop/drive suitability unqualified |

**Geometric routing checks pass; the layout is ready for engineering review.** Native DRC has no exclusions, findings or open connections. Electrical performance and manufacturing qualification remain held. No fabrication/assembly package is released.
<!-- ACTUAL_REVIEW_STATUS_END -->







## Verification evidence and review decision

The initial placed board had zero shorts, copper-clearance, hole-clearance or courtyard-overlap findings before general routing. ERC is clean. Final routed connectivity, DRC, schematic/PCB parity, track-width distribution and unresolved items are recorded in `design-history/kicad/layout_review/review_checks.json` and the DRC report; use those results instead of the initial placement check to judge the routed draft.

Routing is an engineering proposal. Gate-driver paths, switch-return loops, current-sense pairing/shielding, clock coupling, copper current density and thermal paths require electrical review and extraction. A narrow-track neck that passes geometric clearance is not automatically a suitable gate-drive connection. Any unresolved route or geometric finding is a revision item, not an exclusion justifying release.

The per-reference `review_bom.csv` lists actual footprints, primary selections where available, missing exact parts and unqualified second-manufacturer candidates. It is not an assembler-ready BOM or qualified AVL. No component has an approved independent-manufacturer pair merely because two manufacturer names appear.

Review should decide the power-cell/collector arrangement, acceptable pin/land-pattern choices, sense boundaries, gate-route changes and packaging direction. Fabrication remains held for compensation, bias, source/fault energy, exact parts/alternates, hot current capability, terminal mechanics, thermal/density proof and final DRC/manufacturing audits.

## Primary references

- [TI LM5143A-Q1 data sheet](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf), pin maps, six-phase mode, secondary SS leakage, gate/layout guidance and RHA0040N drawing.
- [TI CSD18540Q5B](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf) and [CSD18510Q5B](https://www.ti.com/lit/ds/symlink/csd18510q5b.pdf), Q5B pads and ratings.
- [TI LMR36506](https://www.ti.com/lit/ds/symlink/lmr36506.pdf), RPE0009B footprint and auxiliary regulator limits.
- [Würth 74437625200122](https://www.we-online.com/components/products/datasheet/74437625200122.pdf), lead/hole geometry and current-rating fixture.
- [Bourns CSS2H-3920](https://www.bourns.com/docs/product-datasheets/css2h-3920.pdf), pad/sense geometry and terminal TCR.
- [Nippon Chemi-Con APSG160ELL272MJ20S](https://www.chemi-con.co.jp/en/products/detail-condenser.php?part_number=APSG160ELL272MJ20S) and [PSG catalog](https://www.chemi-con.co.jp/products/relatedfiles/capacitor/catalog/PSGLL-e.PDF), bulk selection and endurance/cold limits.
- [Nichicon UHW catalog](https://www.nichicon.co.jp/english/series_items/catalog_pdf/e-uhw.pdf), provisional input bulk selection.
