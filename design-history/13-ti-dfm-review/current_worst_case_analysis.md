# Current worst-case circuit analysis and acceptance limits

November 24,2026. **Conditional engineering analysis; release HOLD.**
Authoritative requirements remain `docs/requirements.md/.json`, revision 0.9.
This index consolidates the current circuit rather than treating earlier
architecture/ideal-controller results as present-device qualification.

## Current configuration and requirements

Six phases, nominal 125 kHz per phase,1.2 µH per phase; three LM5143A-Q1 controllers
(LM5143QRHARQ1). Each phase uses one CSD18540Q5B high side and two CSD18510Q5B low
sides. The high-side device is60 V; the **low-side device is40 V**, not60 V.
Two 0.3 mΩ shunts in series give0.6 mΩ per phase. Bulk output is48×2700 µF nominal;
bulk input is6×220 µF plus 24×10 µF ceramics. All effective-capacitance and hot
current bounds still require exact part qualification.

| Requirement | Value |
|---|---:|
| Board input operating range |20.925–24.075 V|
| Settled output at selected terminal pair |6.125–6.375 V|
| Load-ramp output band |6.0625–6.4375 V|
| Continuous output / minimum-voltage current |2000 W /326.531 A|
| CPL ramp endpoints / actual current slew |200–1800 W /3.5 A/µs|
| Settling after ramp end / ramp start interval |100 µs /1 s|
| Ambient / cooling |−10 to 40°C /natural convection, vertical fins|
| Complete assembly volume at 42.25 W/in³ |775.719 cm³|

The bench limits are3 kW,150 A,10 µs active-source shutdown, three retries60 s
apart and power-cycle latch reset. These do not bound output-capacitor energy,
voltage/current overshoot, reverse-energy absorption or startup behavior.
Efficiency optimization is deferred by the user; thermal losses remain relevant.

## Static regulation

RFBT1=94.2 kΩ and RFBB1=10 kΩ give6.2520 V nominal and 9.040 kΩ Thévenin impedance,
above TI's5 kΩ adjustable-divider guidance. The superseded divider failed that
impedance criterion even though an ideal servo reproduced its nominal voltage.

The 128 static corners use VFB0.594–0.606 V, signed FB current±30 nA, each resistor
±0.07% total, and independent ground/sense allocations. Resistor temperature and
aging bounds are **selection targets**, not approved BOM guarantees. With
A=1+Rt/Rb, the terminal relation is:

`Vout=A*Vref+Ib*Rt+(Gdivider-Goutnegative)+A*(GIC-Gdivider)-Vpositive_sense_error`.

The allocated±3 mV remote-negative,±2 mV local IC/divider differential and±2 mV
positive-sense errors produce **6.153014–6.351212 V**, conditional on those
allocations. Worst error is101.212 mV or1.61939%; local differential ground error
is multiplied by10.42. A 1.7% static reserve leaves18.75 mV dynamic settling and
81.25 mV ramp allowance. Ground offsets/noise have not been extracted or measured.
At 100 pF FB-node capacitance the divider pole is176.05 kHz, adding6.48° lag at 20 kHz.

Both old/new equilibrium decks completed LTspice:128 measurements each, maximum
analytic mismatch0.42 µV. These decks contain no TI mode recognition, startup,
inner loop or CPL dynamics. See `design-history/12-feedback-correction/feedback_and_electrical_readiness.md`.

## Control, startup and current protection

The placed provisional compensation is15 kΩ /22 nF /470 pF. The 256-corner
aggregate proxy gives 58.69° minimum phase margin and 1.536–9.787 kHz crossover.
Its first-order inner-loop dynamics, delay and gain bounds are assumptions.
They do not establish actual sampled-data stability. All 64 CPL transient proxies
fail their allocated100 µs settling/voltage checks:483–663.857 µs after the
sampled actual-power endpoint. These used the older1.5% static allocation and
0.08/0.12 F ideal banks; they have not been rerun as qualification of the present
capacitor implementation and stricter1.7% reserve.

The nominal common soft-start estimate is **62.9 ms**, not the historical11 ms:
only primary SS1 charges the shared2.2 µF capacitor in this configuration. CPL
startup/prebias/current-limit behavior is not specified or validated. Three
nominal 0/60/120° external clocks create intended phase pairs0/180,60/240,120/300°.
The clock-started flag is not a continuous missing-clock watchdog.

The earlier selected-stage TI current-limit screen gives 106.80–140.89 A per phase,
or149.85 A with an **assumed**250 ns overshoot delay. This is not a qualified
hot-current bound: shunt TCR/tolerance, filter/IC delay, saturation and MOSFET SOA
remain open. Bench150 A input limit is not a 150 A phase-current limit.
See `design-history/04-six-phase-selection/results/selection.json`, `design-history/05-ti-controller-integration/results/transient_screen.json`
and the soft-start correction in `design-history/06-ti-board-layout/layout_review.md`.

## Bias, drive and faults

The nominal 5.15 V AUX5 supply is raw-powered while controller VIN follows the
protected bus. Loss of that bus can leave VCCX above VIN, contrary to TI's
all-conditions requirement. EN-low does not remove that pin-level problem;
with external SYNC still present it also does not establish the 7 µA low-IQ
shutdown current. A coordinated EN/SYNC/VCCX/discharge/holdup circuit is required.

The current high-side gate-bias screen gives 4.327 V after assumed bootstrap,
switch, ripple, dynamic and driver drops. This is below the MOSFET's4.5 V
RDS(on) characterization condition. It does **not** prove failure to turn on;
it means the existing resistance/loss bound cannot be asserted at that bias.
Grounding VCCX or raising its voltage without a new analysis is not a qualified fix.

The previous 54-case isolated HS-short model gave output peaks 6.5743–7.3871 V
with the load still consuming power. The user has now specified load OVP above
7 V, approximately 1 µs to complete interruption, 8 V/1 s OVP-circuit withstand,
and automatic restart below 6.25 V. The updated load-OVP study gives a largest
peak of **7.4224 V**, since the load stops absorbing energy. A separate, unplaced
22 Ω discharge-resistor hypothesis gives 7.4216 V and an ideal worst-RC discharge
estimate of 0.88685 s from 8 V to 6.25 V after complete source isolation.

Both 54-case studies remain deliberately incomplete: external source drive is
removed at fault inception, other-phase energy is omitted, impedance/capacitance
are conditional and the diode is generic. They are not a complete 8 V/1 s fault
demonstration. Threshold tolerances, guaranteed maximum activation delay and the
physical input/disconnect/restart behavior remain open. No new discharge or
protection component has been placed. See `design-history/14-load-ovp-and-ti-models/load_ovp_and_vendor_controller.md`.

## Required manufacturer-controller transient simulation

The user now requires a manufacturer-provided controller macro; ideal MOSFETs
may simplify the power stage. Eight six-phase family-reference PSpice decks have
been prepared around TI's actual LM5143 macro, with 123 pin mappings traced to
the exported schematic. They have not produced controller results: the model is
encrypted for PSpice, LTspice rejects its encrypted body, and equivalence to the
fitted LM5143A-Q1 is not established. No exact-part public transient model was
found in the inspected TI product page; TI may be able to supply one separately.

The public model header also excludes operating/shutdown currents and temperature
dependence, ties grounds internally to 0 V, and contains conflicting synchronization
coverage notes. A compatible, exact-part-approved model must be executed and
checked before the manufacturer-controller requirement can pass. Authored load,
averaged or ideal-controller results are not counted toward that requirement.

## Losses, cooling and density

The updated selected-stage conditional loss screen—not the older116.75 W sweep
entry—gives 19.250 / 23.833 / 47.261 / 118.662 W at 10 / 20 / 50 / 100% load. The full-load
value would require101.25 A at 20.925 V and sink-to-ambient resistance no greater
than approximately 0.4214°C/W for a 90°C sink in40°C ambient. This is a heat-load
screen, not a guaranteed maximum: drive voltage, switching/core loss, copper,
contact, capacitor and auxiliary losses still lack final bounds.

At 200×140 mm, the volume target permits27.704 mm complete height. The present
22.75 mm inductor envelope and 2 mm PCB leave only 2.954 mm before any underside
hardware/thermal clearance. A 23 mm full-footprint underside sink would make an
optimistic47.75 mm stack, before TIM/clearance/terminal/enclosure allowances,
already exceeding the volume budget. The previous0.1246 m² effective-area sink
sensitivity at h=5 W/m²K and 50 K rise rejects only 31.15 W. This rejects that
particular concept; it does not prove all possible natural-convection layouts
infeasible. Cooling/collector geometry must be redesigned together with the PCB.

## CAD, process and release

The current 8-layer200×140×2 mm PCB has 283 electrical items,287 footprints,480
conventional through vias and 46 filleted zones. Native DRC/open/parity findings,
off-45° routes, audited small gaps/islands, exposed acute two-track corners and
audited acute filled-copper tips are zero.38 full-board and 10 cell direct
power-pour tests pass. These checks do not establish326.531 A ampacity, drive-loop
inductance, thermal resistance or electrical qualification.

Thirteen vias now use 0.25 / 0.55 mm drill/land geometry: nominal 8:1 maximum aspect
ratio and 0.15 mm nominal annulus. Published PCBWay drill comparison is partial;
actual copper-weight-specific fabrication tolerances remain unapproved. The
KiCad job file's implicit35 µm/FR4 stackup is not an approved construction.
The 6 mm round inductor-hole deviation, auxiliary inductor, paste, busbars,
terminals, mounting and insulating hardware remain unresolved.

The inventory has 0 / 283 qualified rows; two independent manufacturer sources
have not been qualified for every fitted component. The manufacturing-review
exports pass identity/coordinate/drill consistency checks but are **not released**.
Use `design-history/13-ti-dfm-review/verify.mjs` and the current `release_readiness.json` rather
than interpreting any individual historical PASS as complete acceptance.

Primary device references: [LM5143A-Q1](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf),
[CSD18540Q5B](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf),
[CSD18510Q5B](https://www.ti.com/lit/ds/symlink/csd18510q5b.pdf).
