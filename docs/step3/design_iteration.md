# Iteration 3 — requested steps 1 through 5

Review date:2026-11-23. Requirements revision0.7. **Placement and manufacturing remain HOLD.** This review supersedes conflicting numerical proposals on the old annotation-only KiCad study; it does not change confirmed requirements.

## 1. Power-stage optimization

Expanded the component-anchored screen to6/8/10/12/14/16phases and125/150/175/200/250/300kHz with new Würth/Coilcraft magnetics and a lower-charge TI low-side candidate. Of4608 survivors of typical room-temperature magnetic screening, **none meets every efficiency target under the conditional conservative loss assumptions**. Top100 rows and the complete regenerable sweep are in analysis/step3.

The rank includes device count and phase count, so “best ranked” is not a global minimum-loss claim. These alternatives are proposals, not selected hardware:

| Quantity | Best ranked | Best ranked in existing common controller frequency range |
|---|---:|---:|
| Phases |6|6|
| Frequency per phase |125kHz|300kHz|
| Inductor |74437625200122,1.2µH|same|
| High-side |CSD18540Q5B,one/phase|same|
| Low-side |CSD18510Q5B,two/phase|CSD18512Q5B,two/phase|
| Conditional efficiency10/20/50/100% |91.28/94.42/95.54/94.48%|87.42/91.62/93.40/92.48%|
| Conditional full-load loss |116.75W|162.54W|

The125kHz candidate misses the half-load loss allowance by5.02W:46.69W predicted versus41.67W allowed. It is outside LTC3855 operation. The TI branch is frequency-compatible, but its complete multiphase implementation is not verified. An alternate lower-frequency ADI controller would be a separate design, not a silent substitution.

New magnetics reduce winding loss but enlarge the package. Würth thermal current ratings rely on a very thick copper test fixture; their temperature rise must be verified in the final structure. Typical saturation data are not a hot inductance guarantee. Forty-volt low-side parts still require a measured/simulated overshoot envelope; a32V screening ceiling is an engineering target.

A proposed60µΩ output-distribution target reduces the half-load estimate to45.09W, still below96% efficiency. A copper geometry yielding approximately54µΩ including assumed contacts saves about1.76W at half load and7.04W at full load, occupying9.6cm³ before insulation/fasteners. Contact resistance, spreading and actual path lengths remain qualification items. No lower resistance was credited to the original sweep.

Important: protection screening now also rejects the unmodified six-phase125kHz proposal with the proposed ADI middle current-limit setting:90.86A normal peak exceeds87.38A earliest trip. Loss ranking alone cannot select the stage.

## 2. Protection and DC accuracy

See [worst-case analysis](worst_case_analysis.md) for equations and corners.

A0.5mΩ sense resistor with the ADI middle threshold gives an87.38–113.40A static trip window under the stated±3% resistance envelope. A provisional250ns total delay adds8.96A in a zero-output short, giving122.36A. This delay is a required verification target, not a guaranteed datasheet number. Use a130A hot usable-inductance/SOA screening target only for an8-phase branch whose normal peak fits the earliest-trip limit; confirm it with hot magnetic curves and gate-disable timing. Do not carry this setting into the six-phase loss leader.

The TI variant needs its own resistor, sense filter and compensation. A1mΩ proposal yields64.08–84.54A before delay; the early corner has little normal-load headroom. It also adds roughly6–7W of full-load sense loss versus0.5mΩ at8phases, so the TI implementation cannot inherit the shared loss table as its qualified result.

The illustrative precision divider, controller reference, line/load allowance and5mV Kelvin/noise target give about±1.50% untrimmed hot output accuracy. That fits±2% steady regulation only conditionally, and does **not** close the±1% allocation needed by the better settling sensitivity study. Life drift data are typical and do not guarantee an application lifetime. Calibration or a more accurate reference/servo needs its own design and drift/error budget.

The bench supply's shutdown/retry policy does not replace local fault isolation. A high-side short, output short, reverse energy and the supply's retained capacitive energy need independent analysis. Current-limit thresholds quoted at3.3V sense common mode need confirmation at6.25V.

## 3. Actual controller modeling

Located the installed official encrypted LTC3855 macro and built a two-phase500W diagnostic slice with ideal switches, quarter-scale output capacitance and provisional compensation. Corrected a39/40-port mismatch by including packageNC18. The corrected deck passed topology validation, then timed out at60s. During a300s rerun the Mac environment disconnected and the tool transport closed. **No usable vendor-controller response or stability result was obtained.**

The saved circuit is analysis/step3/spice/ltc3855_probe.cir. Its text was reconstructed from the observed local deck after the disconnect and must be revalidated after reconnecting. It uses a provisional resistor-load startup followed by CPL only above5V; that behavior is not a confirmed load requirement. It is not a full eight-phase sharing/clocking test or a transistor-loss model.

The successful step2 aggregate averaged-model runs and graphical ASC crosschecks remain valid within their stated scope. They do not validate this vendor controller. Do not substitute aggregate actuator poles for manufacturer dynamics. Next execution should first establish startup and steady state on a shorter probe, then add the load ramp, extract ITH-to-current response, and tune compensation for all actual component/controller corners.

## 4. Source interaction, thermal and density

An explicit passive RLC/CPL model was evaluated over81 hypothetical corners;7 are unstable. This is a different parameter grid from the previous sensitivity study. These are not identified bench-supply parameters. For the worst examined low-resistance/high-inductance/low-capacitance case, total capacitor ESR near10mΩ is needed by this simplified model. A separate20mΩ/10mF damping branch parallel to1mF satisfies the cubic Routh screen at that one case; it is a topology proposal requiring precharge, ripple and full impedance verification.

Ten millifarads at24.075V contains2.898J, and100mF at6.4375V contains2.072J. The source's150A/10µs active contribution can be screened at36.1mJ, but bench stored energy remains unspecified. These stored energies dominate the simple active-turnoff calculation.

The density limit permits775.72cm³, equivalent to200×140×27.704mm. A22.55mm component,1.6mm PCB,3mm sink base and20mm fins stacked opposite it total47.15mm and fail that outline. The best-ranked loss estimate needs about0.428°C/W from a90°C sink to40°C ambient;90°C is a study temperature, not a requirement.

Even granting the whole200×140mm footprint to an optimistic14-fin sink gives about0.125m² effective convective area. At a50K rise, assumed h=3–10W/m²K rejects roughly19–63W, below116.75W. Radiation, higher temperatures and other shapes need explicit evaluation; this is **not proof that all natural-convection geometries are impossible**. Shrinking the footprint to allow taller fins also reduces plan area and packing space. No heatsink has been qualified.

## 5. KiCad implementation gate

The request to populate KiCad follows the calculation/confidence gate. That gate failed. Existing native files remain architecture-only. The Mac disconnection additionally prevents opening KiCad, updating drawings, checking ERC/DRC or exporting previews in this iteration. No production schematic, PCB routing, Gerbers or assembly data were generated.

Concrete placement blockers:
1. All-target conservative efficiency and independent manufacturer variants.
2. A static accuracy budget compatible with100µs settling.
3. Hot current-limit, magnetic saturation, short-circuit SOA, disable timing and clamps.
4. Actual controller compensation, complete phase clocking and current sharing.
5. Measured source impedance/energy and validated input damping.
6. A complete component/capacitor/heatsink/terminal fit and natural-convection model.
7. Exact dual-manufacturer qualified items for every BOM position.

This iteration preserves executable calculations, results, the controller probe, candidate register and this gate review in GitHub. It does not change requirements or request relaxed limits. When the Mac returns, reconcile its uncommitted step3 Python files with these preserved JavaScript calculations before resuming simulations or changing KiCad. Preserve unrelated KiCad autosaves and lock files.
