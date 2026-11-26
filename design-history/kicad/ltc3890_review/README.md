# LTC3890 six-phase schematic and PCB review

**Fabrication, assembly, and energizing remain on hold.** Open
[buck_integrated.kicad_pro](buck_integrated.kicad_pro) in KiCad 10. This is the
LTC3890 successor to the TI review. The layout starts from the 200 × 140 mm,
eight-layer board and retains the six power stages and bulk-capacitor banks.

## Controller and clock

- U1–U3 use LTC3890IUH#PBF in a 5 × 5 mm, 0.50 mm-pitch QFN. The footprint
  has the 3.45 × 3.45 mm exposed pad and segmented paste. Pin 33 follows
  SGND, with PGND routed separately to the existing power return and a
  single RAG1 tie. Review the generic KiCad perimeter lands against the
  production solder and assembly process. [ADI LTC3890 Rev. D, pin and UH package drawings](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf)
- A 4 MHz Abracon XO and a /32 counter supply PLLIN on U1. U1 and U2 CLKOUT
  drive the following controller. With PHASMD at SGND, physical phases
  1–6 are targeted at 0°, 180°, 60°, 240°, 120°, and 300°. The local logic
  checks for startup clock edges and accepts two fixture permits. Continuous
  fault detection and clock-loss response belong to the fixture. [Abracon ASV-4.000MHZ-EJ-T](https://abracon.com/parametric/oscillators/ASV-4.000MHZ-EJ-T) [ADI LTC3890 Rev. D](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf)
- All six VFB, ITH and TRACK/SS inputs are shared. The review values are
  6.81 kΩ / 1.00 kΩ feedback, 15 kΩ / 4.7 nF / 100 pF compensation, and a
  33 nF common soft-start capacitor. The divider gives 6.248 V at the
  ideal 0.8 V reference. Gate branches use separate 1 Ω resistors for
  each MOSFET. The 10 Ω / 1 nF current-sense filters keep six independent
  Kelvin sense pairs, and ILIM is intentionally floating.
- Phase matching targets are L within 3% and total shunt R within 0.75%
  of the six-phase set means at operating current and temperature. A
  simple equal-peak-sense-voltage model predicts at most 3.08% mean-current
  deviation across the independent endpoint pairings at 2 kW. Controller
  offsets, parasitics, and hot-inductance spread need qualification against
  the ±5% engineering screen. Prior macro tests measured 8.74% with the
  wider adverse pairing. [LTspice validation](../../16-ltc3890-switched-validation/ltc3890_validation.md)

## Fixture interfaces

| Interface | Review contract |
|---|---|
| JIN1 / JIN2 | Protected main input and return. Input precharge, isolation and clamping are fixture circuits. |
| JAUX1 / JAUX2 | Controlled-rise 5.5 V bias and return. Target at least 0.6 A available after ramp. Keep EXTVCC at or below both 6 V and VIN, including shutdown and faults. |
| JCTRL1 pins 1 and 2 | RUN_CMD and FAULT_CMD are 3.3 V active-high permits with board pull-downs. The fixture holds them low until protected VIN and bias are ready and drops them on fault. |
| JCTRL1 pins 3–8 | Individual PG1–PG6 monitors. Use independent output-voltage qualification before applying the constant-power load. |
| JCTRL1 pins 9 and 10 | Logic 3.3 V reference and return. |

A Schottky bypass feeds each INTVCC from the bias rail. The board uses
10 µF plus 1 µF INTVCC decoupling, a provisional 4.7 kΩ bleeder, and a
local 100 µF input reservoir for the external bias rail. Gate drive,
bootstrap reverse leakage, rail droop and supply roll-off need verification
with actual components. The 33 nF soft-start value follows the 2.99 ms
fast-corner emulation. The 6.60 ms slow end of charge-time tolerance
needs load-enable coverage. The input-bank inrush and high-line 2 kW
stress-ramp source-power excursion are open fixture and system gates.
[LTspice validation](../../16-ltc3890-switched-validation/ltc3890_validation.md)

## Review evidence

KiCad 10.0.3 reports zero ERC findings, zero PCB DRC findings, zero open
connections, and zero schematic-to-PCB parity issues. The independent audit
checks 760 pad/net assignments across 248 electrical components and verifies
all 46 inherited copper zone outlines. The refill reflects the new routing.
The extended audit passes the 45° and enclosed-copper-gap checks. All 384
vias are conventional tented through-vias.

- [Schematic](buck_integrated.kicad_sch) and [PCB](buck_integrated.kicad_pcb)
- [Native ERC](erc.json), [native DRC and parity](drc.json), [extended geometry](geometry_drc.json), and [pin and pad audit](checks.json)

`build_schematic.py` generates the review schematic from the TI power-stage
source. `build_layout.py` generates an unrouted placement seed at a new path.
The saved native PCB is authoritative for the route geometry. Use KiCad’s
bundled Python for the PCB generator and audit. The DRC report records
physical connectivity and the project’s through-via rules. Electrical
loop margin, real gate-drive impedance, supply faults, current sharing,
thermal performance, and build sourcing remain engineering gates.
