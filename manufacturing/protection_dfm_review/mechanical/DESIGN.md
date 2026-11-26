# Custom busbars and passive heatsink

These engineering review models use the current 200 × 140 mm LTC3890 PCB. Open [the assembled STEP model](mechanical_assembly.step) with [the overview drawing](mechanical_overview.png). STEP X follows KiCad X, STEP Y is the negative of KiCad Y, and Z = 0 is the front board surface. [Bare board](bare_board.step) · [CAD build and geometry results](mechanical_checks.json) · [Native courtyard checks](board_courtyard_checks.json)

The KiCad PCB also shows the cooler, four copper rails, insulator and spacers in its 3D Viewer. The six locked footprints carry eight project-local STEP files. An export from KiCad matched all 34 hardware solids to the source CAD by position, bounding dimensions and volume. [KiCad viewing instructions](../../../kicad/ltc3890_protection/README.md#inspect-the-assembly-in-3d)

## Busbars

Use C11000 copper for the draft rails and collector spacers. The input pair uses separate 38 × 14 × 5 mm rails and M6 cable holes. The 6 mm output plates join the two PCB collectors for each polarity and bring them to separate M8 takeoffs. Their 24 mm main rails overlap in plan. A 4 mm insulating sheet separates the plates in Z, and the lug wings clear the other polarity's socket corridor. The cable loads go into an external strain-relieved frame. The M5 board collector joints need a defined plated stack, controlled preload and measured joint resistance.

| Interface | Board centers in KiCad mm | External takeoff in KiCad mm | Rail Z, from front board |
| --- | --- | --- | --- |
| VIN positive | (9, 62) | (−12, 62), Ø6.6 | 6–11 mm |
| VIN return | (9, 80) | (−12, 80), Ø6.6 | 6–11 mm |
| VOUT positive | (189, 11), (189, 129) | (244, 49), Ø8.5 | 12–18 mm |
| VOUT return | (189, 29), (189, 111) | (244, 91), Ø8.5 | 22–28 mm |

At 326.5 A total, the 144 mm² output main-rail section gives 2.27 A/mm². The 51 mm² net section through an M5 tab gives 3.20 A/mm² at equal branch share, or 6.40 A/mm² if one tab carries the whole output. The first-pass hot copper estimate gives about 2.53 W in the output plates with equal sharing. Six connections at 20 µΩ each would contribute about 6.40 W between the plate takeoffs and the four PCB contacts. The estimate omits current crowding, finite spacer resistance and uncertain joint resistance. Measure both output branch currents and each joint's four-wire resistance and temperature. Review insulation grade, creepage at real edges, bolt preload, fault forces, corrosion protection and covers with the assembled hardware. The STEP includes spacer and fastener envelopes for that review. [C11000 material properties](https://alloys.copper.org/alloy/C11000)

A two-dimensional hot-copper sheet solve with the actual plate outlines and bolt holes estimated **1.69 W total plate loss** at balanced 326.5 A output. For the screened single-collector extremes in each polarity, the larger individual plate losses were 1.94 W positive and 1.65 W return. The input plates together modeled about 0.22 W at 150 A. One-millimetre and 0.5 mm meshes agreed within 2% for these cases. The sheet model excludes spacers and joint resistance. [Busbar sheet results](busbar_sheet_results.json)

[Output positive](busbar_out_positive.step) · [Output return](busbar_out_return.step) · [Input positive](busbar_in_positive.step) · [Input return](busbar_in_return.step) · [Insulator](busbar_insulator.step) · [Collector spacers](busbar_collector_spacers.step)

## Heatsink

The front cooler has a 154 × 128 × 8 mm base with 15 bonded aluminum fins. Exposed fin height is 150 mm, pitch is 10.6 mm, and the open channel is 8.1 mm. Use an open-ended bonded-fin construction with nominal 2.6 × 2 mm base slots and 2.5 × 128 × 152 mm fin blanks. Stand the PCB so the 128 mm channels are vertical. The underside of the plate is 26 mm from F.Cu, leaving 3.20 mm over the mounted front component envelopes. Four ears follow the existing M3 board holes. Support the approximately 2.39 kg sink from a rigid fixture to carry its weight and cable handling loads.

Eighteen shoes are indexed to the MOSFET bodies. The six beside inductors are narrowed and offset toward the centerline. The shoe face is nominally 1.3 mm above F.Cu, leaving a 0.20 mm nominal interface gap to the package envelope. Close the tolerance stack using the actual mounted component height and an electrically insulating compliant interface. Qualify contact area, force, shoe-to-base attachment and dielectric withstand through multiple thermal cycles. The packaged MOSFETs primarily conduct heat from die to PCB drain pad. The datasheet junction-to-case thermal figures are insufficient to qualify a top-side shoe, so measure the heat split, device temperature and switching-node ringing with the assembled cooler. Check the inductors, shunts, capacitor banks and AUX regulator separately. [TI high-side MOSFET](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf) · [TI low-side MOSFET](https://www.ti.com/lit/ds/symlink/csd18510q5b.pdf)

| Assumed effective convection | Idealized sink-to-air | Sink at 118.7 W and 40 °C ambient |
| --- | ---: | ---: |
| 3 W/m²K | 0.622 °C/W | 113.8 °C |
| 5 W/m²K | 0.395 °C/W | 86.9 °C |
| 7 W/m²K | 0.298 °C/W | 75.3 °C |

This one-dimensional fin screen assumes an ideal bond to an isothermal base. Validate a heater-loaded sink and frame first, then measure with the actual insulated shoes on the board. The source for 118.7 W is the project's conditional loss estimate. The positive and return joints also need thermal measurements. [6063 aluminum material data](https://www.hydro.com/Document/Doc/Hydro%20EN%20AW%206063.PDF?docId=7823) · [Project loss screen](../../../docs/current_worst_case_analysis.md#losses-cooling-and-density)

[Complete cooler](heatsink_plate_and_fins.step) · [Slotted base](heatsink_base_slotted.step) · [Fin blank](heatsink_fin_blank.step) · [Supports and thermal shoes](heatsink_supports_and_shoes.step)

## Fit and packaging disposition

The CAD verifies the four Ø20 mm external lug tool corridors and the 56 rear Ø2 × 25 mm probe cylinders against the modeled terminal and mounting fasteners and rear bulk capacitor. Front power-package envelopes also clear the heatsink and copper rail solids. The native PCB courtyard checks also pass for all 56 probe locations and the planned 2 mm lateral JCTRL1 corridor. The closest probe center is TP126, 1.141 mm from the CSS1 courtyard, leaving 0.141 mm over the nominal one-millimetre probe radius. Check that tight approach with the actual probe fixture, board tolerances, mating connector and cable routing.

The modeled assembly envelope is **278 × 140 × 207.55 mm**, approximately **4.06 W/in³ at 2 kW** before external supports or routing. The updated envelope includes the rear AUX capacitor. The user accepted the larger bench assembly for the first prototype. The **42.25 W/in³** target continues to apply to the product packaging. Final heatsink performance, assembly forces, electrical insulation and protective covers require qualification. Fabrication release remains on hold.

[Rear probe keepout STEP](rear_probe_keepouts.step) · [Power component envelope STEP](power_component_envelopes.step) · [Probe map](probe_access_rear.png)
