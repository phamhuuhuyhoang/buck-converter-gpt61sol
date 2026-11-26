"""Convert supervisor command samples to LTspice sources, preserving 1 ms timing."""
import csv
from pathlib import Path
import subprocess
import tempfile

here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as temp:
    exe = Path(temp) / 'export_supervisor'
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',
                    str(here/'export_supervisor.c'),str(here.parent/'firmware/protection.c'),
                    '-o',str(exe)], check=True)
    rows = list(csv.DictReader(subprocess.check_output([exe], text=True).splitlines()))

def source(name, field, scale):
    name = name.upper()
    previous = None
    points = []
    for row in rows:
        ms = int(row['ms'])
        value = int(row[field])*scale
        if value != previous:
            if previous is not None:
                points.append(f'{(ms-0.001)/1000:.6f} {previous:.8g}')
            points.append(f'{ms/1000:.6f} {value:.8g}')
            previous = value
    if len(points) == 1:
        return f'V{name} {name.lower()} 0 {previous:.8g}'
    return f'V{name} {name.lower()} 0 PWL(\n'+'\n'.join('+ '+' '.join(points[k:k+4]) for k in range(0,len(points),4))+'\n+)'

columns = [('permit','permit',3.3),('run','run',3.3),('latch','latch_n',3.3),
           ('por','por',3.3),('mcureset','reset',3.3),('senseout','adc_mv',.001),
           ('pwmean','pwm',3.3/512),('ready','load_ready',3.3)]
(here/'firmware_stimulus.inc').write_text(
    '* Generated from the actual supervisor; output-ADC stimulus is a prescribed fault.\n'
    +'\n'.join(source(*c) for c in columns)+'\n'
)
