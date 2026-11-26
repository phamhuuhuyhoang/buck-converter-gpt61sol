# LTC3890 six-phase protection revision

Open `buck_integrated.kicad_pro` in KiCad. This eight-layer review follows the original [LTC3890 pivot](../../design-history/kicad/ltc3890_review/README.md). Its eight schematic sheets include the VIN-derived bias converter, hardware enable and latch, MCU supervisor, and analog current regulator. Fabrication remains on hold.

| Protection | Design setting | Implementation |
| --- | --- | --- |
| Soft start | 100 ms to the 0.8 V TRACK command | The filtered STM32 PWM drives a sink-only clamp on the six TRACK/SS inputs. Every attempt starts with a zero command. The clamp releases after the ramp. |
| Constant-current limit | 384 A nominal | Six gain-20 INA240s measure the existing 0.6 mΩ phase shunts. The equal-weight sum is represented by `IAVG = 0.5 V + 0.002 V/A × total phase current`. The error amplifier sinks common ITH above 1.26775 V. |
| Output undervoltage | 4.375 V at the output Kelvin sense | Monitor arms 20 ms after the ramp and requires 10 consecutive low samples at 1 kHz. The supervisor retries up to three times at 1 s intervals after the initial attempt. A fourth failed attempt sets the hardware latch. |
| Input undervoltage | 18.0 V falling, 19.125 V rising | TLV1702 open-collector comparator and positive feedback gate the hardware enable. |
| Input overvoltage | 27.0 V rising, 25.875 V falling | The second comparator gates the same hardware enable. |
| Bias | 5.5 V and 3.3 V from JIN | LMR36520 generates AUX5V5 from the main bus. TPS7A20 generates LOGIC3V3. The former external bias inputs are removed. |

The nominal input is 22.5 V. The 5% hysteresis band is 1.125 V, measured inward from each trip point. Rated output current for setting protection is 2 kW ÷ 6.25 V = 320 A. The existing power-path rating basis is 326.53 A at minimum specified output voltage.

On a normal power-on reset, the external POR releases the hardware latch and the supervisor qualifies the input for 5 ms before enabling PWM conversion. A VIN window fault removes enable in hardware and does not consume an output-undervoltage retry. A new valid interval observed by the supervisor starts a full ramp. After one continuous second at or above 6.125 V, the retry counter clears. The latch persists through a debug or watchdog reset with intact supervisor bias. The retry count before latch-off resides in MCU RAM. The physical latch resets when the external POR asserts as LOGIC3V3 falls.

`LOAD_READY` on JCTRL1 indicates that the ramp and arming period completed and VOUT has been at or above 6.125 V for 20 ms. It is a logic status signal. Connect JCTRL1 pin 9 as SWD target-voltage sense only. The external source handles input precharge and its own retry policy. F1 is a 150 A Class T fuse in the positive branch before JIN1. [Input harness and BOM](input_harness/README.md)

## Prototype validation

The voltage-loop compensation uses RCOMP1 = 7.50 kΩ, CCOMP1 = 9.4 nF and CHF1 = 200 pF. The prototype constant-current loop uses CCC1 = 22 nF. The nominal switched overload measured a 9.09 A peak-to-peak summed current swing and a 94.66 A maximum phase current. [Compensation trials](../../simulation/VOLTAGE_LOOP_TRIAL.md) · [High-line current sharing and overload entry](../../docs/validation.md#high-line-phase-sharing-follow-up)

[Full validation plan](../../docs/validation.md) · [Rear probe map](probe_access_rear.png) · [Probe coordinates and nets](probe_access.csv) · [LTspice results](../../simulation/protection_validation.json)

The full-model EXTVCC excursion on hard VIN collapse was accepted for design continuation. P7 covers the production bias rail during controlled shutdown. [Decision and test plan](../../docs/validation.md#full-six-phase-vin-collapse-follow-up)

The rear face provides 56 exposed probe pads for protection timing, bias collapse, aggregate current and differential shunt measurements. The mechanical drawing reserves normal access from the rear. The custom busbar and heatsink CAD clears the modeled probe and lug approaches. Complete the physical fit and thermal check with the intended fixture. [Mechanical package](../../manufacturing/protection_dfm_review/mechanical/DESIGN.md)

## Inspect the assembly in 3D

Open `buck_integrated.kicad_pcb` in PCB Editor and choose **View → 3D Viewer**. The six locked, board-only footprints `MECH1` through `MECH6` load the heatsink, supports and thermal shoes, four busbars, insulating sheet and collector spacers. Copper, aluminum and the insulator use distinct STEP colors. The footprints have no pads and are excluded from BOM and placement exports. Keep the project-local `Review.3dshapes` folder beside the board. The model origins are the respective footprint anchors and +Z is above the front copper. [KiCad 3D preview](assembly_3d.png)

## Verification

- KiCad reports zero ERC, DRC, unconnected items and schematic parity findings. The geometry audit passes. The board audit checks all 1,062 electrical pads, all 46 inherited power-zone outlines and 552 double-tented through vias. See `erc.json`, `drc.json`, `geometry_drc.json` and `checks.json`.
- The firmware state tests run with `make -C firmware test`. The reference target build uses GNU Arm Embedded `make -C firmware`. The included `firmware/protection.hex` was cross-compiled with Clang and linked for STM32G031 Cortex-M0+ with LLD. The flash records were checked against the linked image, including the reset vector. The firmware awaits target programming and hardware verification.
- `simulation/protection_thresholds.cir` measured 18.046 V falling and 19.158 V rising for UV, 26.997 V rising and 25.872 V falling for OV, and 383.874 A at the current-sense crossing. It uses nominal passives and ideal comparators and current-sense gain.
- `simulation/soft_start_filter.cir` measured 0.7996 V at 100 ms and 3.33 mV peak-to-peak at mid-ramp. This test covers PWM quantization and the filter. The calculated RC command and digital tests describe the requested ramp independently of the power stage.

Release the fabrication package after the overload circuitry, current-sharing tolerances, the fused input harness, mechanical interfaces, stackup and orderable BOM are dispositioned. On the assembled prototype, verify the terminal ramp under load and prebias, hardware protection thresholds and retries, foldback, production bias collapse and reverse current, and actual source behavior. `IAVG` measures inductor current, which includes capacitor charging current during transients. Existing per-phase hardware limits can take precedence over aggregate constant current under severe faults. Also qualify the auxiliary filter, regulator thermal path, power-zone bottlenecks, EMI, and full-load thermal performance. The original switched LTspice results remain in the [converter validation report](../../design-history/16-ltc3890-switched-validation/ltc3890_validation.md).

Component sources [ADI LTC3890 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf) · [TI LMR36520 datasheet](https://www.ti.com/lit/ds/symlink/lmr36520.pdf) · [TI TLV1702 datasheet](https://www.ti.com/lit/ds/symlink/tlv1702.pdf) · [TI INA240 datasheet](https://www.ti.com/lit/ds/symlink/ina240.pdf) · [ST STM32G031 datasheet](https://www.st.com/resource/en/datasheet/stm32g031k8.pdf) · [ST reference manual](https://www.st.com/resource/en/reference_manual/rm0444-stm32g0x1-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)
