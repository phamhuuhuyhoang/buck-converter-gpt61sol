# Preliminary worst-case circuit analysis — iteration3

**Conditional engineering screen; no hardware qualification.** Follow-up vendor-controller results and updated native KiCad review artifacts are in [reconnected validation](reconnected_validation.md); they do not supersede the unclosed component/thermal/fault bounds below. Numeric outputs and assumptions are in design-history/03-pre-placement-validation/results/worst_case_budgets.json and inputs.json. These calculations augment, rather than replace, the aggregate-control corner analysis in docs/control_modeling.md.

## Scope and parameter hierarchy

Confirmed requirements remain in docs/requirements.json revision0.7. Datasheet limits, typical characteristics and engineering targets are different categories. Combining an assumed hot factor with a typical switching charge does not create a guaranteed maximum. Neither Monte Carlo nor passing nominal SPICE establishes all-corner qualification.

The screen evaluates20.925/22.5/24.075V,6.125V for maximum rated current, Lmin=0.56Lnom,±10% frequency,10% phase mismatch, and the historical85/125°C device temperature cases. Those thermal states are assumptions until a thermal network establishes them. Magnetic ratings used to discard candidates are typical room-temperature data.

## Power path and loss budget

Rated current at minimum output voltage is2000/6.125=326.531A. The allowed losses for90/94/96/91% efficiency at200/400/1000/2000W are22.222/25.532/41.667/197.802W.

The component loss function retains conduction, overlap, gate conversion, reverse recovery, Coss, inductor winding, core surrogate, shunt, distribution, bias and capacitor terms. Switching frequency is increased10% in the loss screen and reduced10% in the peak-current screen. The full sums are explicit in screen.mjs. Core/charge/overlap bounds still require manufacturer data or switching simulations.

Six-phase125kHz/1.2µH screening:
- At rated output, worst normal phase peak90.862A and RMS62.482A.
- Conditional efficiency91.278/94.420/95.539/94.484% at10/20/50/100% load.
- Conditional losses19.110/23.639/46.690/116.752W.
- Half-load failure margin5.023W; no all-target pass is claimed.

The common-frequency proposal is worse at half load. Alternatives from independent manufacturers have not passed the same loss, drive, protection and layout qualification. A60µΩ busbar sensitivity still misses half-load efficiency.

## DC regulation error

Illustrative feedback uses Rtop=9.417kΩ, Rbottom=1kΩ, Vref=0.6V, giving6.2502V nominal. This is a proposed divider, not placed hardware. The lower impedance reduces feedback-current sensitivity compared with the diagnostic SPICE deck's94.17kΩ/10kΩ divider.

For each resistor, the provisional envelope is0.01% initial +2ppm/K×100K +0.04% aging =0.07%. The aging number is typical70°C/10000h data, not a guaranteed125°C life specification. The design life and resistor temperature remain open.

Calculate exact divider ratio corners:
`Vout = Vref × [1 + Rtop/Rbottom] ± |Ifb|max Rtop`.
Use hot reference±1%, feedback-current magnitude50nA, line allowance0.02%/V, load allowance0.1%, and an unverified5mV board Kelvin/noise reserve. The untrimmed line span is9.075V relative to the15V datasheet test condition; do not use only the±1.575V operating variation without a justified trim/reference anchor.

| Case | Low voltage | High voltage | Largest error |
|---|---:|---:|---:|
| Untrimmed conditional stack |6.15681V|6.34376V|93.762mV,1.500%|
|22.5V line-anchor sensitivity only |6.16618V|6.33439V|84.387mV,1.350%|

The second row changes only the line anchor and does not model a complete calibration procedure. It does not remove reference drift. Both fail the±62.5mV allocation. Even the first row's steady-state pass is conditional on the unqualified drift/temperature/noise assumptions, Kelvin construction and controller operating conditions.

A new static budget must be fed into a new dynamic corner analysis. Existing100µs settling results at±1% cannot be cited for±1.5%. Reference, divider and output-sense errors can align; root-sum-square is not an appropriate guaranteed worst-case sum.

## Cycle-by-cycle protection

Provisional shunt resistance variation:1% initial +100ppm/K×100K +1% life drift =±3%. Life/test-to-application mapping is unclosed. The Bourns candidate is a two-terminal resistor requiring Kelvin PCB pickup, not an intrinsically four-terminal part.

`Iearly=Vth,min/Rmax; Ilate=Vth,max/Rmin`.

| Variant proposal | Shunt | Threshold envelope | Earliest / latest trip | Latest peak with assumed250ns |
|---|---:|---:|---:|---:|
| ADI low setting |0.5mΩ|25–35mV|48.54/72.16A|81.12A|
| ADI middle setting |0.5mΩ|45–55mV|87.38/113.40A|122.36A|
| TI independent branch |1mΩ|66–82mV|64.08/84.54A|93.49A|

In a zero-output fault, use the conservative slope Vin,max/Lmin=35.826A/µs for1.2µH nominal and0.56L minimum;250ns adds8.956A. This delay must include filter, comparator, logic and gate discharge, and is not a guaranteed maximum. At normal output voltage the inductor slope is lower. Threshold test conditions and sense common mode must be verified for the actual circuit.

The ADI low setting fails normal eight-phase peak headroom. The middle setting is a viable screen for an appropriately verified eight-phase branch, but fails the six-phase125kHz proposal's90.862A normal peak. A130A usable-hot-inductance target gives only7.64A over the computed middle-setting fault peak and is not a vendor guarantee. Saturation reduces L and increases the slope; the assumed minimum must hold through the fault current.

Sense-filter offset, mismatch, parasitic inductance, negative switch-node recovery, slope compensation, current sharing and foldback behavior remain open. The TI shunt changes losses; it must receive its own optimization/control run. Do not derive a global input fault limit by summing independent phase trip maxima.

## Source stability and damping

Let g=Pin/Vin², source series R,L, and input capacitor C with series ESR Re. For an ideal constant-input-power converter and an ideal fixed-voltage source behind R,L, the characteristic polynomial is:

`L C (1−g Re)s² + [−L g +R C(1−g Re)+C Re]s +(1−R g)=0`.

All coefficients must be positive for this second-order system to be stable. When1−Rg>0, the damping requirement is:
`Re > (Lg/C−R)/(1−Rg)`, together with1−gRe>0. Equality is marginal.

Evaluate Pin2200W, Vin20.925V, R0.1/1/10mΩ, L0.1/1/2µH, C1/10/20mF and Re0.5/5/20mΩ:81 cases,74 stable and7 unstable. The worst examined case has R0.1mΩ,L2µH,C1mF,Re0.5mΩ and poles with real part+2368.26/s. The ESR lower bound there is9.954mΩ. These hypothetical values do not replace cable measurement.

An alternative parallel series-RC damping branch avoids adding DC series resistance. With Cmain ideal and Cd,Rd in the damping branch:
`a3=L Cmain Cd Rd`;
`a2=L(Cmain+Cd−g Cd Rd)+R Cmain Cd Rd`;
`a1=−Lg+R(Cmain+Cd−g Cd Rd)+Cd Rd`;
`a0=1−Rg`.
Require every coefficient positive and a2a1>a3a0.

At the same R,L,Pin,Vin, Cmain1mF,Cd10mF,Rd20mΩ passes that cubic Routh test. This is one design point, not a qualified network. Startup charging can impose large pulse energy; resistor/capacitor SOA, precharge, ripple current, ESL and finite converter/supply bandwidth require simulation. Measure source output impedance and converter input impedance and assess their loop interaction over frequency, including the bench supply's current/power-limit modes.

## Fault energy and retries

| Contribution | Conditional energy |
|---|---:|
|24.075V×150A×10µs active-source envelope |0.03611J|
|3kW×10µs if instantaneous power limiting is guaranteed |0.03000J|
|Local10mF input capacitor at24.075V |2.89803J|
|Local100mF output capacitor at6.4375V |2.07207J|
|Bench internal capacitors |Unknown|

These values must not be summed into a universal fault-energy guarantee; routing, isolation and fault location determine accessible energy. Initial fault plus three retries gives four possible pulses, approximately at0/60/120/180s with10µs shutdown per pulse. The bench supply owns that retry/latch policy. Power cycling resets its latch. Local converter protection must survive the actual energization sequence and retained charge. No transistor SOA or fuse/disconnect selection has been approved.

A controller disable cannot interrupt a shorted high-side MOSFET. Independent input isolation, output-overvoltage sensing and energy diversion require their own components, timing, SOA and failure-mode analysis. Upstream disconnect alone does not remove local capacitor energy. Any40V switch qualification needs an actual surge/ringing/clamp envelope.

## Thermal and mechanical worst case

Maximum whole-assembly volume is2000/42.25=47.3373in³=775.719cm³. At200×140mm, total height is27.704mm. Stacking22.55mm component +1.6mm PCB +3mm base +20mm fins requires47.15mm and fails that outline. The outline is provisional; alternative proportions remain possible.

At40°C ambient and the six-phase conditional116.752W full-load loss:
`Rtheta,sink-air <= (Tsink−40)/116.752`.
For90°C sink, this is0.4283°C/W before local junction/interface rises. Maximum permissible sink temperature depends on actual junction, magnetic, capacitor and touch limits;90°C is merely a sensitivity point.

An optimistic full200×140mm sink with14fins,20mm fin height,1.5mm thickness,200mm length and0.9 fin efficiency yields0.1246m² effective convective area. At50K rise, h=3/5/8/10W/m²K predicts18.69/31.15/49.84/62.30W of convection. Fin efficiency and h are assumptions; no radiation credit is taken. Junction-to-case, TIM, spreading, inductor hot spots and capacitor heating still require a physically coupled network. The large sink also competes with component space.

This rejects the proposed stack and assumed convective arrangement; it does not prove natural-convection compliance impossible for every geometry. Obtain vendor heatsink performance for the intended orientation/enclosure and fit all parts within the complete bounding box.

## Primary source register

- [ADI LTC3855](https://www.analog.com/media/en/technical-documentation/data-sheets/3855f.pdf): operating range, accuracy and current-limit conditions.
- [TI LM5143A-Q1](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf): independent controller variant requiring its own sense/control implementation.
- [Würth1.2µH](https://www.we-online.com/components/products/datasheet/74437625200122.pdf), [Würth2µH](https://www.we-online.com/components/products/datasheet/74437625200201.pdf), [Coilcraft AGM2222](https://www.coilcraft.com/getmedia/d4f4984d-2507-4e11-ae3d-89829a15fb28/agm2222.pdf): magnetic candidates and rating conditions.
- [Vishay PLTU](https://www.vishay.com/docs/60131/pltu.pdf): precision resistor candidate; life table is typical.
- [Bourns CSS2H-3920](https://www.bourns.com/docs/product-datasheets/css2h-3920.pdf): shunt candidate, terminal-inclusive TCR and thermal derating.
- [TI CSD18512Q5B](https://www.ti.com/lit/ds/symlink/csd18512q5b.pdf), and source URLs in inputs.json: FET candidate data.

Reviewed2026-11-23. Exact ordering codes, datasheet revisions, hot limits and alternate-manufacturer qualification remain release work.
