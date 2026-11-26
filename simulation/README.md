# Protection simulation

Open the `.asc` and `.cir` files in LTspice. Keep the decks with their local `.inc` files. Cases that reference `LTC3890.sub` or `LT8620.sub` use the installed Analog Devices model library. The [validation plan](../docs/validation.md#ltspice-method) describes the scope and limits of each group of cases.

- [Saved protection results](protection_validation.json) and [waveform summary](protection_waveforms.png)
- [Voltage-loop trial](VOLTAGE_LOOP_TRIAL.md)
- [Six-phase bias-collapse schematic](full_six_phase_bias_collapse_lt8620.asc)

From the repository root, run `python3 simulation/build_sequence.py` with Python 3 and a host C compiler to rebuild the stimulus from the supervisor source. Run `python3 simulation/build_switched.py` to rebuild the switched overload family from the [step 16 baseline deck](../design-history/16-ltc3890-switched-validation/spice/nominal_sequence.cir). These scripts replace generated files in this directory.
