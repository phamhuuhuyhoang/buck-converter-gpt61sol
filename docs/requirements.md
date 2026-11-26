# Converter requirements baseline — revision 0.9

Updated November 24, 2026. This document and `requirements.json` define the current requirements. Git retains the earlier, stricter combined ±2% interpretation. The current baseline separates steady-state regulation and transient excursion.

**Status:** user decisions recorded; input-bus stress limits and several acceptance details remain open. This is not schematic-placement or production-release approval.

## 1. Confirmed user requirements

| ID | Requirement | Current definition |
|---|---|---|
| R01 | Input source | Shared DC bus powered by a bench supply; **3 kW power limit**, **150 A current limit**, **12 in source-to-converter cable** (user-specified design assumptions) |
| R02 | Steady input range | 22.5 V nominal ±7%: 20.925–24.075 V |
| R03 | Nominal output | 6.25 V |
| R04 | Regulation measurement point | Converter board output terminals; external distribution voltage drop excluded |
| R05 | Steady-state output tolerance | ±2% of nominal: **6.125–6.375 V** |
| R06 | Load-ramp output excursion | ±3% of nominal: **6.0625–6.4375 V** during the specified load ramps |
| R07 | Load slew | Original 3.5 A/us limit retained; 10–90% load is now defined in power: 200–1800 W. A nominal-equivalent linear power ramp is a proposed test construction, not a waiver of actual current-slew limits. |
| R08 | Continuous rating | 2,000 W continuous at 40°C ambient |
| R09 | Ambient range | -10 to +40°C |
| R10 | Cooling | Natural convection; open, unobstructed room air with vertical heatsink fins |
| R11 | Power density | 42.25 W/in³ target, treated as a minimum density for sizing |
| R12 | Assembly shape | Optimize footprint and height; **200 × 140 mm is not a requirement** |
| R13 | Efficiency curve | At least 90%, 94%, 96%, 91% at 10%, 20%, 50%, 100% rated power respectively; engineering targets without a certification claim |
| R14 | Sourcing | Two independent manufacturers for every BOM item; qualified implementation variants may be necessary |
| R15 | Design process | Calculations and worst-case analysis before electrical component placement; readable KiCad schematic and layout; fabrication and assembly deliverables; Git iteration tracking |
| R16 | Bench-supply fault sequence | 10 us shutdown delay, three automatic retries at 60 s intervals, then latch off if faults persist; reset by power cycling the bench supply |
| R17 | Load behavior | Constant-power load: I=P/V within the operating voltage band |
| R18 | Settling time | Return to and remain within 6.125–6.375 V within 100 us after each load ramp ends |
| R19 | Repetition | Ramps every second; first-pass interpretation is alternating up/down ramp starts one second apart |
| R20 | Load OVP response | Rising above **7 V** triggers complete power interruption after **approximately 1 µs**. Automatic restart when voltage falls below **6.25 V**. Threshold tolerance, guaranteed maximum delay and restart ramp/delay remain unspecified. |
| R21 | Load OVP withstand | The **load's OVP circuit** can survive **8 V for 1 second**. This is one supplied withstand point, not a complete voltage/time SOA curve or a rating above 8 V. |
| R22 | Controller transient model | Use the **manufacturer-provided controller SPICE model** for time-domain transient analysis. Ideal MOSFET models may be used to reduce run time; an authored controller proxy alone does not satisfy this requirement. |

Input-cable interpretation: provisionally treat 12 in as the source-to-board distance, with each positive and return lead 12 in long (24 in total copper path). Gauge, routing, contact resistance and inductance remain unspecified. The 3 kW and 150 A limits apply to total supply output; other loads on the shared bus have not been allocated.

The ±3% transient band is an **absolute band around 6.25 V**, not an additional ±3% on top of steady-state error. For example, 6.10 V during a specified ramp is within the transient band but is outside the settled ±2% band. Voltage must enter and remain in the settled ±2% band within **100 us after each ramp ends**, until the next commanded ramp.

## 2. Derived design quantities

| Quantity | Value | Meaning |
|---|---:|---|
| Nominal full-load current | 320 A | 2,000 W / 6.25 V |
| Steady-state current-path sizing basis | 326.531 A | Support 2 kW at 6.125 V; not a released current-limit setting |
| Nominal 10–90% current endpoints | 32 A to 288 A | Nominal-voltage equivalents of the confirmed constant-power endpoints; actual currents are 200/V and 1800/V |
| Nominal ramp amplitude | 256 A | 288 - 32 A |
| Nominal ramp duration at maximum slew | 73.143 us | 256 A / 3.5 A/us |
| Existing conservative analysis ramp | 261.224 A in 74.636 us | Historical prescribed-current stress case; not a CPL model or the accepted power-command waveform |
| Maximum complete assembly volume | 47.337 in³ / 775.719 cm³ | 2,000 W / 42.25 W/in³ |
| Full-load input-current allowance at 91% efficiency, minimum input | About 105.0 A | 2,000 / (0.91 × 20.925); excludes inrush and faults |
| Bench-supply power headroom at full output and 91% efficiency | 802.198 W before cable loss and other shared loads | 3,000 - 2,000/0.91; conditional on the supply providing the required current at this voltage |
| Margin to specified 150 A current limit at maximum calculated normal input current | 44.968 A | 150 - 105.032 A; excludes inrush, other loads, limit tolerance and overshoot |
| Full-load dissipated power at 91% efficiency | 197.802 W | Efficiency compliance alone does not demonstrate natural-convection feasibility |

## 3. Proposed acceptance definitions — not yet user-confirmed

| ID | Proposed definition | Reason / consequence |
|---|---|---|
| P01 | Specify input range at the board input terminals, after upstream cable drop. | Prevents silently consuming the input tolerance in external cabling. |
| P02 | Include PCB, components, heatsink, fitted busbars, terminals, fasteners and any enclosure in an enclosing rectangular assembly volume; exclude external wiring. | Makes density reproducible. Fin metal volume alone is not assembly volume. |
| P03 | Include DC regulation, switching ripple, temperature drift, line/load changes and measurement uncertainty within the settled ±2% limit. | Keeps one unambiguous steady-state acceptance band. A separate ripple-only limit is still open. |
| P04 | Require the specified ramp in both directions, including the worst supported phase-management state. | Load removal and wake-up from reduced-phase operation can be limiting. |
| P05 | Treat load-ramp error as total voltage deviation at the defined board terminals, including the pre-ramp DC offset and ripple. | Avoids double-counting an allowed voltage excursion. |
| P06 | Apply the efficiency curve across the specified steady input and ambient range, using DC power at board terminals after thermal stabilization; include all integral auxiliary losses. | Prevents reporting only favorable nominal-temperature points or excluding control/bias losses. |
| P07 | Exclude startup, shutdown and fault events from R05/R06 and specify their own voltage/time boundaries. | Normal regulation is not meaningful before output enable or after protective shutdown. |
| P08 | Use a short Kelvin connection at the board output terminals for voltage measurements. Specify the scope bandwidth, ripple-probe connection, power-meter accuracy and acceptance guard bands in the qualification procedure. | At >300 A, fixture resistance and measurement-loop inductance can dominate apparent error. No bandwidth or measurement uncertainty has yet been approved. |

No 5 mV ripple allowance, 5 us controller response, 120 mF capacitance, 60 microohm ESR, 1 nH ESL, 90°C heatsink temperature, or 200 × 140 mm outline is a confirmed product requirement. They are design-study inputs that may be changed during optimization.

## 4. Open requirements and closure evidence

| ID | Information needed | What it controls | How to close |
|---|---|---|---|
| O01a | Highest/lowest bus voltage versus duration, including load dump and hot-plug | Controller/FET/capacitor voltage ratings; surge clamp and UVLO | Upstream bus specification or measured envelope with test conditions |
| O01b | Current-limit tolerance/overshoot, stored-energy fault current and protective clearing time (3 kW and 150 A are specified assumptions) | Fuse/disconnect interruption rating, SOA, I²t and fault energy | Verify the assumed 10 us interruption behavior and source/cable/capacitor model; 150 A is not a bound on stored-charge discharge pulses |
| O01c | Source impedance, input cable gauge/routing/R/L and upstream/local bus capacitance (source-to-board length is specified as 12 in) | Input filter stability, ringing, hot-plug/inrush | Source model and wiring information; impedance measurement if necessary |
| O01d | Reverse-energy policy and connection sequence | Reverse-current blocking and shutdown behavior | Define reverse-energy/hot-plug policy, retry restart ramp, successful-retry counter reset and minimum power-cycle off time; 60 s retry interval and power-cycle latch reset are assumed |
| O02a | CPL bandwidth and nominal-power-ramp/actual-current-slew interaction | Dynamic load and control-loop model | Preserve 3.5 A/us constraint; simulate P/V behavior and document actual current slew |
| O02b | Timing reference interpretation and waveform implementation | Test reproducibility | 100 us settling and one ramp per second are specified; use end-of-ramp settling clock and proposed alternating start-to-start sequence |
| O02c | Minimum operating load, ripple-only limit and maximum attached capacitance | Light-load behavior, compensation and startup | Load-interface requirements |
| O03a | Allowed heatsink/accessible-surface temperature, altitude and clearance | Natural-convection thermal design and derating | Installation and mechanical limits |
| O03b | Mounting constraints, load connection and terminal/cable attachment | Assembly outline, busbars and mechanical stress | Interface drawing; shape otherwise remains free to optimize |
| O04 | Startup/shutdown timing, prebias, enable/PGOOD, restart behavior | Sequencing and auxiliary circuit design | System sequencing requirements |
| O05a | Load OVP threshold tolerances and maximum response time; full input withstand/isolation; restart ramp/delay; converter current-limit/latch/retry coordination | Independent OVP, high-side-short isolation, discharge and automatic restart behavior | Nominal rising7V/~1µs, falling6.25V restart and8V/1s load-OVP withstand are specified; tolerance/maximum-delay/input-capacitance bounds remain open |
| O05b | Service life, EMC target and environmental conditions beyond ambient | Capacitor life, temperature margins and qualification plan | Application requirements; no compliance standard is presumed |
| O06 | Whether controller-specific circuit/PCB variants satisfy the two-manufacturer requirement | Realistic implementation of R14 | Agree the allowed alternate strategy before calling any BOM line dual sourced |

The user has specified a 3 kW / 150 A bench-powered bus, 10 us shutdown with three retries at 60 s intervals, then latch-off until the bench supply is power cycled, and a 12 in source-to-converter cable. These specify the first-pass source limits and fault state sequence. These are first-pass settings, not measured guarantees of the interruption waveform, current overshoot or capacitor-discharge current. Both power and current constraints apply; throughout the steady voltage range, 3 kW/V is lower than 150 A. Charged supply/output capacitors can deliver short fault pulses above the regulated current limit. Cable length alone does not establish R/L or ampacity. See `input_source_interface.md` for the conditional power budget and remaining limits. No surge voltage, TVS, input fuse, disconnect rating or inrush acceptance criterion is released until O01 is bounded.

## 5. Current analysis against this baseline

No circuit was optimized and no device performance was established. The load requirement now includes CPL feedback and 100 us settling; the current-ramp numbers below are retained only as historical allocation estimates.

| Existing assumed transient envelope | Total error bound | Allowed total error | Conditional margin |
|---|---:|---:|---:|
| Initial: 80 mF, 100 microohms, 2 nH, 10 us delay | ±145.776 mV | ±187.5 mV | 41.724 mV (legacy allocation) |
| Revised: 120 mF, 60 microohms, 1 nH, 5 us delay | ±110.058 mV | ±187.5 mV | 77.442 mV (legacy allocation) |

These are historical **prescribed-current** envelope allocation results, not present CPL compliance passes. Neither models P/V load feedback or return to the steady-state band. The new 100 us settling and CPL stability requirements are **not evaluated**. The earlier statement that the initial transient study failed was correct for the superseded ±2% combined band.

Efficiency estimates and their shortfalls are unchanged. Requirements clarification does not change the underlying predicted losses. `design-history/01-requirements-and-feasibility/calculate.py` now reads the current steady/transient tolerances and efficiency curve from `requirements.json`; it remains an illustrative bounded-parameter study.

## 6. Step 1 exit criteria

- Confirm R01–R19 are the intended product requirements.
- Agree proposed acceptance definitions P01–P08, revising them where needed.
- Close O01 before selecting input-protection voltage/energy ratings.
- Close load timing, thermal limits, sequencing, fault behavior and alternate strategy before freezing the corresponding circuit.
- Record any still-open item with its owner, planned evidence and impact. Do not convert an unknown into a guaranteed component or product rating. The CPL/time requirements are now recorded; the waveform/current-slew interaction remains an explicit model-definition item.

Step 2 topology/loss comparisons can proceed using explicitly labeled assumptions while these inputs are collected. Final component-selection confidence and schematic placement still require the relevant open requirements and feasibility issues to be resolved.

## 7. Load-transient clarification

The load is constant power, from 200 W to 1800 W. At nominal voltage a 3.5 A/us equivalent ramp gives 21.875 W/us and 73.143 us duration. These are nominal waveform conversions, not a statement that actual CPL current slew remains 3.5 A/us during a voltage excursion. Preserve and check the original current-slew constraint. The proposed waveform and exact acceptance clocks are in [load_transient_profile.md](load_transient_profile.md).


## Development priority update — November 24, 2026

User directed continued design without efficiency optimization. Prioritize datasheet layout, electrical correctness, transient response, protection and thermal/current verification. Earlier efficiency targets remain reference values; defer efficiency-driven optimization and report losses for thermal sizing. This instruction does not waive thermal limits, current capacity, output regulation, transient timing or the no-HDI/no-via-in-pad constraint. Machine baseline revision 0.8.

## First-prototype decisions

The first engineering prototype may use the larger passive bench assembly with custom busbars and heatsink. The density target remains a product packaging requirement. For fault analysis, assume the downstream load can tolerate converter input voltage and has independent protection. The converter PCB, capacitors, sensing circuits and bench cutoff still require a defined fault envelope. The stated load assumption governs the first prototype fault analysis while actual load interface evidence is collected. [Prototype protection validation](validation.md)

The prototype scope excludes custom fault fixtures and fault injection. Independent branch overcurrent protection is an off-board Class T fuse in the positive feed. Programmed supply shutdown remains a separate function. [Fused harness](../kicad/ltc3890_protection/input_harness/README.md)
