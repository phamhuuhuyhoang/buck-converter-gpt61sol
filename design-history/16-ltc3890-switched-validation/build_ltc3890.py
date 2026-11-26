"""Reproducible official-model LTC3890 six-phase functional benches.

No vendor model is copied into the repository. All hardware additions are
simulation proposals, not an ECO to the TI KiCad project.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
LIB = Path('/Applications/LTspice.app/Contents/SharedSupport/ltspice/support/ltspice/drive_c/users/crossover/AppData/Local/LTspice/lib')
PINS = []
for line in (LIB/'sym/PowerProducts/LTC3890.asy').read_text().splitlines():
    if line.startswith('PINATTR PinName'):
        name = line.split(None, 2)[2]
    if line.startswith('PINATTR SpiceOrder'):
        PINS.append((int(line.split()[-1]), name))
assert len(PINS) == 32


def build(name, vin=22.5, stop='7m', save='0', steady=False,
          cap=.1296, esr=.0001, inductance=1.2e-6, sense=.0006,
          source=False, gate_scale=1, aux=5.5, rcomp=15000, ccomp=4.7e-9,
          mismatch=False, startup_corner=False, adverse_pairing=False):
    sense_scales = [1.03, .97, 1.02, .98, 1.01, .99] if adverse_pairing else [.97, 1.03, .98, 1.02, .99, 1.01]
    s = [
        'LTC3890 six-phase manufacturer-macro functional validation',
        '* Proposed controller replacement; NOT the current TI PCB.',
        '* Ideal power switches, lumped gate charge, generic diodes; no loss/SOA/EMI proof.',
        '* Shared FB/ITH/SS. Three PHASMD=GND ICs; real CLKOUT chain, one ideal master clock.',
        '* 5.5V auxiliary with external Schottky bypass per LTC3890 Rev D p21.',
        f'.param VIN={vin} COUT={cap} ESR={esr} LPH={inductance} RS={sense}',
        f'.param GSCALE={gate_scale} RCOMP={rcomp} CCOMP={ccomp}',
        '.lib LTC3890.sub',
        'Vinput source 0 {VIN}',
        ('Rsource source cable 2m' if source else 'Rsource source cable 1u'),
        ('Lcable cable vin 400n Rser=2m' if source else 'Lcable cable vin 1n Rser=1u'),
        'Cin vin 0 1.56m Rser=2m',
        f'Vaux aux_source 0 {aux}', 'Raux aux_source aux 100m', 'Caux aux 0 100u Rser=10m',
        'Vrun run 0 PWL(0 0 100u 0 100.01u 5)',
        'Vmaster sync0 0 PULSE(0 5 0 10n 10n 3.98u 8u)',
        'Rtop out fb 6.8125k', 'Rbottom fb 0 1k',
        'Rcomp ith z {RCOMP}', 'Ccomp z 0 {CCOMP}', 'Cpar ith 0 100p',
        '* Six nominal 1uA SS sources give about 2ms to 0.8V with shared 15nF.',
        ('Css ss 0 22.392857n' if startup_corner else 'Css ss 0 15n'),
        '* Iteration2: smooth conductance transition, no artificial switch hysteresis.',
        '.model PWR_H SW(Ron=3.3m Roff=1G Vt=2.5 Vh=-.1)',
        '.model PWR_L SW(Ron=1.6m Roff=1G Vt=2.5 Vh=-.1)',
        '.model BODY D(Is=1n Rs=1m N=1.2 Cjo=1p)',
        '.model BOOT D(Is=1n Rs=.1 N=1.1 Cjo=1p)',
        '.model BYPASS D(Is=10u Rs=.1 N=1.05 Cjo=20p BV=30)',
    ]
    for ic in range(3):
        a, b = 2*ic+1, 2*ic+2
        nd = {'Sense1-':'out', 'Freq':f'freq{ic}', 'PHASEMD':'0',
              'CLKOUT':f'sync{ic+1}', 'PLLIN/Mode':f'sync{ic}', 'SGND':'0',
              'Run1':'run', 'Run2':'run', 'Sense2-':'out', 'Sense2+':f'csf{b}',
              'Vfb2':'fb', 'Ith2':'ith', 'Track/SS2':'ss', 'Pgood2':f'pg{b}',
              'TG2':f'tg{b}', 'SW2':f'sw{b}', 'Boost2':f'bst{b}', 'BG2':f'bg{b}',
              'INTVcc':f'ivcc{ic}', 'EXTVcc':'aux', 'PGND':'0', 'Vin':'vin',
              'BG1':f'bg{a}', 'Boost1':f'bst{a}', 'SW1':f'sw{a}', 'TG1':f'tg{a}',
              'Pgood1':f'pg{a}', 'Ilim':f'ilim{ic}', 'Track/SS1':'ss',
              'Ith1':'ith', 'Vfb1':'fb', 'Sense1+':f'csf{a}'}
        s += [f'XU{ic+1} '+' '.join(nd[n] for _, n in sorted(PINS))+' LTC3890',
              f'Rfreq{ic} freq{ic} 0 27.4k', f'Civcc{ic} ivcc{ic} 0 10u',
              f'Civlocal{ic} ivcc{ic} 0 1u', f'Rilim{ic} ilim{ic} 0 1T',
              f'Dbypass{ic} aux ivcc{ic} BYPASS']
        for ch in (a,b):
            s += [f'Rpg{ch} aux pg{ch} 100k',
                  f'Dboot{ch} ivcc{ic} bst{ch} BOOT', f'Cboot{ch} bst{ch} sw{ch} 4.7u',
                  f'VISH{ch} vin hd{ch} 0',
                  f'SH{ch} hd{ch} sw{ch} gh{ch} sw{ch} PWR_H',
                  f'SL{ch} sw{ch} 0 gl{ch} 0 PWR_L',
                  f'DH{ch} sw{ch} hd{ch} BODY', f'DL{ch} 0 sw{ch} BODY',
                  f'RGH{ch} tg{ch} gh{ch} 1', f'RGL{ch} bg{ch} gl{ch} .5',
                  f'CGH{ch} gh{ch} sw{ch} {{6.24n*GSCALE}}',
                  f'CGL{ch} gl{ch} 0 {{36n*GSCALE}}',
                  f'RPDH{ch} gh{ch} sw{ch} 100k', f'RPDL{ch} gl{ch} 0 50k',
                  (f'L{ch} sw{ch} cs{ch} {{LPH*{[.8,1.2,.9,1.1,.95,1.05][ch-1]}}} Rser=240u' if mismatch else f'L{ch} sw{ch} cs{ch} {{LPH}} Rser=240u'),
                  (f'Rsense{ch} cs{ch} out {{RS*{sense_scales[ch-1]}}}' if mismatch else f'Rsense{ch} cs{ch} out {{RS}}'),
                  f'Rcs{ch} cs{ch} csf{ch} 10', f'Ccs{ch} csf{ch} out 1n']
    s += ['Rsyncend sync3 0 1G', 'Cout out 0 {COUT} Rser={ESR}',
          '* Load startup behavior unspecified: resistive 200W equivalent until 2.7ms, then CPL.',
          ('Vpower power 0 2000' if steady else ('Vpower power 0 PWL(0 200 5.6m 200 5.60001m 2000)' if startup_corner else
           'Vpower power 0 PWL(0 200 3.2m 200 3.20001m 1800 4.4m 1800 4.40001m 200 5.6m 200 5.60001m 2000)')),
          'Cloadstate loadstate 0 1u IC=0', 'Rloadref loadstate 0 1T',
          ('Btrack 0 loadstate I=1u*limit((if(time<3.6m,max(0,V(out)/.1953125),V(power)/max(V(out),2))-V(loadstate))/100n,-3.5Meg,3.5Meg)' if startup_corner else 'Btrack 0 loadstate I=1u*limit((if(time<2.7m,max(0,V(out)/.1953125),V(power)/max(V(out),2))-V(loadstate))/100n,-3.5Meg,3.5Meg)'),
          'Bload out 0 I=max(V(loadstate),0)',
          '.options plotwinsize=0 reltol=.0003 abstol=1n vntol=1u',
          'Bsimtime simtime 0 V=time',
          '.save V(simtime) V(out) V(vin) V(ith) V(ss) V(aux) V(ivcc0) V(ivcc1) V(ivcc2) I(Bload) I(Vaux) I(Vinput)',
          '+ V(sync0) V(sync1) V(sync2) V(sync3)',
          '+ '+' '.join(f'V(sw{k}) I(L{k}) V(gh{k},sw{k}) V(gl{k}) I(VISH{k})' for k in range(1,7)),
          '+ I(Dbypass0) I(Dbypass1) I(Dbypass2)',
          f'.tran 0 {stop} {save} 100n startup',
          f'.meas tran vfinal AVG V(out) FROM {"13m" if steady else "6.5m"} TO {stop}',
          f'.meas tran vpp PP V(out) FROM {"13m" if steady else "6.5m"} TO {stop}']
    if not steady:
        s += [f'.meas tran startup_peak MAX V(out) FROM 0 TO {"3.6m" if startup_corner else "2.7m"}']
    for k in range(1,7):
        s += [f'.meas tran i{k} AVG I(L{k}) FROM {"13m" if steady else "6.5m"} TO {stop}']
    s += ['.end']
    path = ROOT/'spice'/f'{name}.cir'
    path.write_text('\n'.join(s)+'\n')
    return {'name':name, 'file':path.relative_to(ROOT).as_posix(), 'vin_V':vin, 'stop':stop, 'save':save,
            'C_F':cap, 'ESR_ohm':esr, 'L_H':inductance, 'Rsense_ohm':sense,
            'source_RL_sensitivity':source, 'gate_scale':gate_scale, 'aux_V':aux,
            'Rcomp_ohm':rcomp, 'Ccomp_F':ccomp, 'steady':steady,'mismatch':mismatch,
            'startup_charge_current_emulation':startup_corner,
            **({'adverse_sense_inductance_pairing':True} if adverse_pairing else {}),
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


if __name__ == '__main__':
    cases = [build('nominal_sequence'),
             build('low_line_min_storage',vin=20.925,cap=.10368,esr=.00015,
                   inductance=.96e-6,sense=.000618,source=True,gate_scale=1.2,aux=5.39),
             build('high_line_max_storage',vin=24.075,cap=.15552,esr=.00005,
                   inductance=1.44e-6,sense=.000582,source=True,gate_scale=1.2,aux=5.61),
             build('steady_10ms',stop='14m',save='0',steady=True),
             build('phase_mismatch',vin=24.075,cap=.10368,esr=.00015,
                   source=True,gate_scale=1.2,aux=5.39,mismatch=True),
             build('startup_low_line_max_storage',vin=20.925,cap=.15552,
                   esr=.00015,inductance=.96e-6,sense=.000618,source=True,
                   gate_scale=1.2,aux=5.39,startup_corner=True),
             build('phase_mismatch_adverse',vin=24.075,cap=.10368,esr=.00015,
                   source=True,gate_scale=1.2,aux=5.39,mismatch=True,adverse_pairing=True)]
    (ROOT/'results/cases.json').write_text(json.dumps(cases,indent=2)+'\n')
    (ROOT/'results/provenance.json').write_text(json.dumps({
        'manufacturer':'Analog Devices', 'model':'LTC3890',
        'source':'Official installed LTspice library; no vendor model redistribution',
        'testbench_iteration':2,
        'switch_model':'Smooth SW transition Vh=-0.1V; no interlock or controller modification',
        'model_path':str(LIB/'sub/LTC3890.sub'),
        'sha256':hashlib.sha256((LIB/'sub/LTC3890.sub').read_bytes()).hexdigest(),
        'port_order':[n for _, n in sorted(PINS)],
        'datasheet':'https://www.analog.com/media/en/technical-documentation/data-sheets/LTC3890.pdf',
        'limitations':['No asserted controller process/temperature corner coverage',
                       'Ideal switches and generic diodes do not qualify MOSFET loss or SOA',
                       'Cable R/L are sensitivity assumptions, not measured source parameters',
                       'External bias and compensation are proposals, not PCB changes']
    },indent=2)+'\n')
    print(json.dumps(cases,indent=2))
