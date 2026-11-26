# LTC3890 voltage-loop compensation trials

The two LTspice trials lower the impedance of the voltage compensation network on the common ITH node. They use the original extended overload fixture, with a 20 mΩ load stepped to 13.6 mΩ at 5 ms over 20 µs and returned to 20 mΩ at 16 ms. Measurements are taken from 15 to 16 ms, with individual phase peaks measured over the full overload hold.

| Case | RCOMP1 | CCOMP1 | CHF1 |
| --- | ---: | ---: | ---: |
| Original | 15.0 kΩ | 4.7 nF | 100 pF |
| Half compensation impedance | 7.50 kΩ | 9.4 nF | 200 pF |
| Quarter compensation impedance | 3.75 kΩ | 18.8 nF | 400 pF |

Dividing the resistor and multiplying both capacitors by the reciprocal factor keeps the compensation zero near 2.26 kHz and the high-frequency pole near 108 kHz. It scales the impedance, and therefore the voltage error amplifier's contribution to loop gain, across frequency. This also changes the impedance seen by the external current-limit sink connected to ITH. Both tests retain the same current-limit compensation, feedback divider, six current-sense channels, TRACK clamp, LTC3890 vendor macromodels, and power and fixture models. [ADI LTC3890 datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf)

Regenerate the two trial decks using `python3 build_voltage_loop_trials.py`. Open the generated decks alongside `protection_analog.inc` and run them in LTspice with the installed ADI `LTC3890.sub`. The original trace comes from `protection_switched_long_overload.cir`, documented in [protection validation](../docs/validation.md).

## Results

Both trials completed the full 18 ms transient in LTspice 26.0.2. Each suppressed the shared oscillation in the original run and reached the 384 A current-limit band. [Waveform comparison](voltage_loop_validation.png) · [Measurements](voltage_loop_validation.json)

| Measurement | Original | Half impedance | Quarter impedance |
| --- | ---: | ---: | ---: |
| Average load current, 15–16 ms | 385.90 A | 385.88 A | 385.88 A |
| Average summed inductor current, 15–16 ms | 382.97 A | 384.42 A | 384.43 A |
| Summed inductor current swing, 15–16 ms | 641.31 A p-p | 9.09 A p-p | 7.77 A p-p |
| Highest individual phase current during overload | 126.47 A | 94.66 A | 96.34 A |
| Common ITH swing, 15–16 ms | 2.254 V p-p | 6.80 mV p-p | 2.18 mV p-p |
| Output voltage ripple, 15–16 ms | 84.18 mV p-p | 11.86 mV p-p | 11.75 mV p-p |
| Time to enter and stay in the 6.125–6.375 V band after unload | 1.345 ms | 1.291 ms | 1.291 ms |

Recovery time is measured from 16.02 ms, when the load transition ends, through 18 ms. All three cases started the load step near 6.246 V. The half-impedance candidate gives the lowest phase peak and essentially the same voltage recovery as the quarter-impedance candidate, so it is the preferred candidate from this comparison. The late current ripple fell by about 99% with either candidate. Absolute phase-current limits, line and component corners, and the normal-load transient response remain qualification items.

The KiCad schematic and PCB now use the half-impedance network. See the [validation plan](../docs/validation.md) for the subsequent VIN-collapse decision and hardware qualification status.
