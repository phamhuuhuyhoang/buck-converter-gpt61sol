# Selected six-phase design — electrical development

The user reviewed the prior reports and instructed proceeding with the best-ranked design. This authorizes schematic development of the six-phase125kHz power stage. It does not relax the confirmed96% half-load target, thermal/density requirements, two-manufacturer requirement or manufacturing acceptance.

## Selected power stage

| Item | Working selection |
|---|---|
| Phases/frequency |6 /125kHz nominal per phase|
| High-side MOSFET |6×TI CSD18540Q5B,one per phase|
| Low-side MOSFET |12×TI CSD18510Q5B,two per phase|
| Inductor |6×Würth74437625200122,1.2µH|
| Sense network |Two Bourns CSS2H-3920R-L300F in series per phase,0.6mΩ total|
| Gate resistors |Separate1Ω per MOSFET,provisional|
| Gate-source pull-downs |100kΩ per MOSFET,provisional|
| Bootstrap/local bypass |220nF/25V and4.7µF/50V targets; exact parts not selected|
| Input/output bulk |Not selected or implemented on the power-stage sheet|

The selected core retains the best-ranked historical stage. The sense network changes from0.5mΩ to0.6mΩ to improve normal-current headroom with the compatible controller thresholds. Re-running the same conditional loss model gives **47.261W at1kW,95.487% efficiency**, versus the original46.690W/95.539%. Do not continue quoting the original efficiency for this changed sense network. These remain assumed hot/dynamic/core bounds; complete driver/bias, clock and protection losses are not finalized.

At6.125V rated output, the previous screening peak is90.862A/phase. With±3% sense resistance, the TI66–82mV threshold window produces106.80–140.89A static trips; adding an assumed250ns zero-output fault delay gives149.85A. The ADI64–85mV window produces103.56–146.05A and155.00A with that same assumed delay. These are screening calculations, not qualified protection: actual filter delay/offset, threshold common mode, hot L/current curves and MOSFET SOA remain open. The room-temperature typical156.9A magnetic figure gives no usable guaranteed hot margin over these fault currents.

## Controller decision

LTC3855 is excluded at125kHz. LTC3890 can synchronize at this frequency and gives a useful official-model six-phase diagnostic via three dual controllers. Its clock chaining works in the executed model, but its internal bias capacity fails the conservative gate-charge screen:

`2×(26nC +2×75nC)×1.2×137.5kHz =58.08mA per dual controller`, before controller operating current. That exceeds the50mA internal-regulator capability used for screening. Supplying EXTVCC still uses the internal LDO; it does not remove that limitation. The ADI accuracy and sense-negative bias/filter budgets also require their own treatment. It is not an approved alternate.

**TI LM5143A-Q1 is the preferred controller implementation path**, with three dual controllers and an external three-phase clock. Its VCC characteristics are specified at100mA and its regulator current limit is170mA minimum, so58.08mA does not show the same capacity conflict. This does not establish thermal, rail-drop or dynamic gate-drive compliance. A5V auxiliary bias through VCCX is intended to avoid VIN-LDO loss; that regulator is not selected yet.

For TI, do not directly use the ADI FB divider, ITH compensation, ILIM wiring, bootstrap supply wiring or clock daisy chain. The TI feedback reference is0.6V; ADI is0.8V. TI paired pull-up/pull-down gate pins need a controller-specific connection review. No TI controller symbol, compensation circuit or physical clock IC is placed yet; TG/BG/BOOST/DRV5/CS interfaces on the current sheet are explicitly unfinished.

A concrete external clock proposal is6MHz÷8 followed by a three-flip-flop Johnson counter, yielding three125kHz50% duty clocks spaced60°. Complementary channel timing supplies the other three phases. clock_plan.py checks the six-state sequence. Reset to000 is mandatory;010/101 forms an illegal two-state cycle. Physical logic parts, reset sequencing, level thresholds and propagation timing are not qualified.

## New electrical KiCad draft

[design-history/kicad/selected_six_phase/buck_selected.kicad_sch](../kicad/selected_six_phase/buck_selected.kicad_sch) is now a populated electrical power-stage sheet, with90symbols. It contains18MOSFETs,6inductors,12series shunts and the gate/bootstrap/local bypass networks. It is distinct from the older annotation-only architecture files.

All MOSFET leads are explicitly netlisted:source1/2/3,gate4,drain5/6/7/8. The exported netlist passes228pin/net assertions and6series-shunt-chain assertions. References were corrected to valid prefix-plus-number notation and KiCad netlist export no longer reports annotation errors. The PDF was visually inspected. These connectivity checks are not a complete electrical ERC/design review.

Footprints remain unassigned pending the manufacturer land-pattern audit; the default library footprint was not accepted automatically. Controllers, bias, bulk capacitors, input fault isolation, output terminals and reset/OVP/OCP are still interfaces, so this sheet cannot operate as a complete converter by itself. The working-parts CSV contains incomplete/provisional items and is not a purchasable dual-source BOM. No PCB placement/routing or manufacturing outputs are released.

## Six-phase functional simulation

The new diagnostic instantiates three official encrypted LTC3890 models, all six phases, common feedback/ITH/soft start, clock chaining and an explicitly slew-limited200→1800W load. It uses ideal switches and linear charge-equivalent gate loads. It completed6ms in185.6s with a300s limit. It is not a transistor-loss, regulator-limit, source-impedance or thermal proof.

Nominal ramp window:6.234004–6.249089V; final average6.248340V. Phase averages are approximately47.96–48.09A at1800W. Measured switching frequency124.998kHz; relative phases0/179.97/60.49/240.53/121.05/301.10degrees, consistent with the intended paired chain. Exported-window signals checked finite. The full result exceeded automatic global-scan coverage, so no all-trace validity claim is made.

The model stays inside31.25mV dynamic headroom after the ramp with an assumed additional1.5% static reserve. This is a nominal functional observation only. Gate-bias capacity fails the separate ADI screen, actual FETs are not modeled, the preferred TI implementation is not simulated, and downward/full-rated/repeated-ramp/component/source/fault corners are not qualified. Successful nominal regulation therefore does not approve either controller implementation or release the design.

## Next implementation work

1. Finish the TI controller, current-sense filter,5V/3.3V bias and clock/reset sheets; verify the6-phase parallel-mode connections from the vendor application circuits.
2. Obtain or construct a suitable TI dynamic model and qualify compensation at the actual gate loads and current-sense gain. Test both ramps, full2kW steady operation and complete corners.
3. Select real input/output capacitor banks and tighten the efficiency/thermal/volume model with their physical losses and sizes.
4. Audit selected/alternate package pin maps and land patterns, then place/routethe board with busbars and Kelvin sensing. Establish the actual40V FET voltage envelope.
5. Complete independent-manufacturer qualification for every reference and the missing fault/source/SOA work before fabrication or assembly release.

Primary sources: [TI CSD18540Q5B](https://www.ti.com/lit/ds/symlink/csd18540q5b.pdf),[TI CSD18510Q5B](https://www.ti.com/lit/ds/symlink/csd18510q5b.pdf),[ADI LTC3890](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf),[TI LM5143A-Q1](https://www.ti.com/lit/ds/symlink/lm5143a-q1.pdf),and the prior Würth/Bourns source register. Reviewed2026-11-23.

KiCad ERC currently reports zero errors and six isolated-label warnings at the unfinished TG driver interfaces. Project-local symbols and50mil connection-grid endpoints were corrected; the warnings are preserved, not suppressed. BG and other unfinished interfaces still need the controller circuit even where ERC does not warn. This is not full-circuit acceptance.

## Subsequent controller integration

This report preserves the step-4 selection. The current four-sheet, 196-component controller/bias/clock draft and its failed transient/conditional bias screens are documented in [step 5](../05-ti-controller-integration/controller_integration.md). Step-4 ADI model results do not qualify the TI implementation.
