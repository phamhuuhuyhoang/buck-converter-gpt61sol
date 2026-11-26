# STM32G031 protection supervisor

The supervisor qualifies the input, commands the soft-start ramp, monitors output undervoltage and manages retries and latch-off. See the [hardware design](../kicad/ltc3890_protection/README.md) for the analog interfaces and timing.

From the repository root:

- Run `make -C firmware test` with Make and a host C compiler to exercise the state machine.
- Run `make -C firmware` with GNU Arm Embedded GCC and objcopy to build the STM32G031 image. This regenerates [`protection.hex`](protection.hex). The saved image was built with Clang and LLD.

The image awaits target and hardware verification. See the [prototype validation plan](../docs/validation.md).
