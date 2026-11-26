"""Change only the voltage-loop ITH compensation in the matched overload test."""
from pathlib import Path

root = Path(__file__).resolve().parent
original = (root / 'protection_switched_long_overload.cir').read_text()
trials = (
    ('half', '7500', '9.4e-09', '200p'),
    ('quarter', '3750', '18.8e-09', '400p'),
)
for name, resistor, series_cap, shunt_cap in trials:
    title = original.splitlines()[0]
    substitutions = {
        title: f'LTC3890 matched overload with {name} voltage-loop compensation impedance',
        'RCOMP=15000 CCOMP=4.7e-09': f'RCOMP={resistor} CCOMP={series_cap}',
        'Cpar ith 0 100p': f'Cpar ith 0 {shunt_cap}',
    }
    deck = original
    for before, after in substitutions.items():
        assert deck.count(before) == 1, before
        deck = deck.replace(before, after)
    (root / f'protection_switched_voltage_loop_{name}.cir').write_text(deck)
