# 2 kW six-phase buck converter

22.5 V nominal input, 6.25 V output, 2 kW continuous design target. The current design uses three LTC3890 controllers and an STM32G031 protection supervisor. **Status: engineering review. Fabrication, assembly and energizing are on hold.**

## Open the design

Open [`buck_integrated.kicad_pro`](kicad/ltc3890_protection/buck_integrated.kicad_pro) with KiCad 10.0.3. Keep the whole project directory together so KiCad can resolve its schematic sheets, custom symbols, footprints and 3D models. The [design overview](kicad/ltc3890_protection/README.md) explains the circuit and protection sequence.

| Directory | Contents |
| --- | --- |
| [`kicad/`](kicad/README.md) | Current schematic, PCB, project rules, local libraries and input harness |
| [`firmware/`](firmware/README.md) | STM32G031 supervisor source, host tests and reference HEX |
| [`simulation/`](simulation/README.md) | LTspice testbenches, model requirements and saved results |
| [`docs/`](docs/) | [Requirements](docs/requirements.md), [input source](docs/input_source_interface.md), [load profile](docs/load_transient_profile.md) and [validation plan](docs/validation.md) |
| [`manufacturing/`](manufacturing/README.md) | DFM review packages, mechanical CAD, sourcing and [release hold](manufacturing/RELEASE_HOLD.md) |
| [`design-history/`](design-history/README.md) | Sixteen milestones, their engineering evidence and earlier KiCad projects |

## Run the checks

From the repository root, with KiCad CLI, Make and a host C compiler available:

```sh
project=kicad/ltc3890_protection/buck_integrated
kicad-cli sch erc --severity-all --exit-code-violations -o /tmp/buck-erc.rpt "$project.kicad_sch"
kicad-cli pcb drc --schematic-parity --exit-code-violations -o /tmp/buck-drc.rpt "$project.kicad_pcb"
make -C firmware test
```

See the [validation plan](docs/validation.md) for model limits and the evidence still needed for prototype qualification. Review the [DFM package](manufacturing/protection_dfm_review/README_NOT_FOR_FAB.md) for the mechanical assembly, CAM and parts candidates.

## Give feedback

Use the [review guide](CONTRIBUTING.md) to report a finding or propose a change. The [design timeline](design-history/README.md) links each major decision to its rationale and evidence.
