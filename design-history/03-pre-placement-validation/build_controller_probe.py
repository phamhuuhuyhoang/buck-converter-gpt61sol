#!/usr/bin/env python3
"""Real ADI controller macro with explicit ideal-switch power-stage surrogate.
Two-phase 500W slice of the 8-phase study; not a complete 2kW controller design.
"""
from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parent
root=Path('/Applications/LTspice.app/Contents/SharedSupport/ltspice/support/ltspice/drive_c/users/crossover/AppData/Local/LTspice')
# Vendor symbol defines the encrypted macro's port order (40 ports; symbol omits package NC at SpiceOrder18).
pins=[];name=None
for l in (root/'lib/sym/PowerProducts/LTC3855.asy').read_text().splitlines():
 if l.startswith('PINATTR PinName'):name=l.split(None,2)[2]
 if l.startswith('PINATTR SpiceOrder'):pins.append((int(l.split()[-1]),name))
nodes={'TK/SS1':'ss','TK/SS2':'ss','Ith1':'ith','Ith2':'ith','FB1':'fb','FB2':'fb','SGND':'0','Sense2+':'cs2','Sense2-':'out','Diffp':'0','Diffn':'0','Diffout':'diffout','Run2':'run','Ilim1':'0','Ilim2':'0','Pgood1':'pg1','Pgood2':'pg2','SW2':'sw2','TG2':'tg2','Boost2':'bst2','PGND2':'0','BG2':'bg2','ExtVcc':'aux','IntVcc':'ivcc','Vin':'vin','BG1':'bg1','PGND1':'0','Boost1':'bst1','TG1':'tg1','SW1':'sw1','Clkout':'clkout','PhaseMD':'0','Mode/PLLIN':'clock','Freq':'freq','Itemp2':'itemp','Itemp1':'itemp','Run1':'run','Sense1+':'cs1','Sense1-':'out'}
assert len(pins)==len(nodes)==39
pins.append((18,'NC'));nodes['NC']='nc'
assert len(pins)==len(nodes)==40
lines=['LTC3855 2-phase 6.25V controller probe; ideal-switch stage, not MOSFET loss verification',
'* Fractional load/capacitance: 1/4 of full8phase assembly. 50->450W is200->1800W system.',
'* Explicit provisional load startup: resistor until3ms, then CPL only while Vout>5V.',
'.param VIN=22.5 RCOMP=15k CCOMP=4.7n CPAR=100p',
'Vinput vin 0 {VIN}','Vaux aux 0 5','Vrun run 0 5','Vitemp itemp 0 .2',
'Vclock clock 0 PULSE(0 5 0 10n 10n 1.646666667u 3.333333333u)',
'Rfreq freq 0 150k','Civcc ivcc 0 4.7u','Css ss 0 5n',
'Rtop out fb 94.17k','Rbottom fb 0 10k','Rcomp ith z {RCOMP}','Ccomp z 0 {CCOMP}','Cpar ith 0 {CPAR}',
'Rnc nc 0 1G','Rpg1 ivcc pg1 100k','Rpg2 ivcc pg2 100k','Rdiff diffout 0 1G','Rclk clkout 0 1G',
'Xcontrol '+' '.join(nodes[n] for _,n in sorted(pins))+' LTC3855',
'.lib LTC3855.sub','.model PWR SW(Ron=2m Roff=100Meg Vt=2.5 Vh=.1)',
'.model BODY D(Is=1n Rs=1m N=1.2 Cjo=500p Tt=20n BV=60)',
'.model BOOT D(Is=1n Rs=.1 N=1.1 Cjo=10p BV=60)']
for ch in [1,2]:
 lines += [f'Dboot{ch} ivcc bst{ch} BOOT',f'Cboot{ch} bst{ch} sw{ch} 220n',
 f'SH{ch} vin sw{ch} tg{ch} sw{ch} PWR',f'SL{ch} sw{ch} 0 bg{ch} 0 PWR',
 f'DH{ch} sw{ch} vin BODY',f'DL{ch} 0 sw{ch} BODY',
 f'CGH{ch} tg{ch} sw{ch} 5n',f'CGL{ch} bg{ch} 0 10n',
 f'L{ch} sw{ch} cs{ch} 1.2u Rser=.00024',f'Rsense{ch} cs{ch} out .00038']
lines += ['Cout out 0 25m Rser=1m','Vpower power 0 PWL(0 50 4m 50 4.073142857m 450 6m 450)',
'Bload out 0 I=if(time<3m,V(out)/.78125,if(V(out)>5,V(power)/V(out),0))',
'.options plotwinsize=0 reltol=.0003 abstol=1n vntol=1u',
'.save V(out) V(ith) V(fb) V(ss) V(tg1) V(bg1) V(sw1) I(L1) I(L2) V(vin)',
'.tran 0 6m 0 80n startup',
'.meas tran vpre AVG V(out) FROM 3.8m TO 3.99m',
'.meas tran vmin MIN V(out) FROM 4m TO 5m',
'.meas tran vmax MAX V(out) FROM 4m TO 5m',
'.meas tran vfinal AVG V(out) FROM 5.5m TO 6m',
'.meas tran i1 AVG I(L1) FROM 5.5m TO 6m',
'.meas tran i2 AVG I(L2) FROM 5.5m TO 6m','.end']
(R/'spice/ltc3855_probe.cir').write_text('\n'.join(lines)+'\n')
(R/'results/controller_model_provenance.json').write_text(json.dumps({'model':'LTC3855','source':'Installed official LTspice library; encrypted binary, not redistributed','model_sha256':hashlib.sha256((root/'lib/sub/LTC3855.sub').read_bytes()).hexdigest(),'ports_in_netlist_order':[n for _,n in sorted(pins)],'scope':'Real controller macro, ideal-switch power stage; only2phase slice; no full8phase clock/sharing or TI alternate verification.'},indent=2)+'\n')
