from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
lib=Path('/Applications/LTspice.app/Contents/SharedSupport/ltspice/support/ltspice/drive_c/users/crossover/AppData/Local/LTspice/lib')
pins=[];name=None
for line in (lib/'sym/PowerProducts/LTC3890.asy').read_text().splitlines():
 if line.startswith('PINATTR PinName'):name=line.split(None,2)[2]
 if line.startswith('PINATTR SpiceOrder'):pins.append((int(line.split()[-1]),name))
assert len(pins)==32
s=['Selected six-phase125kHz LTC3890 functional diagnostic; ideal switches, not loss/SOA proof',
'* Three real dual-controller macros; common ITH/FB/SS; clock chain0/60/120 degrees.',
'* ILIM floating75mV; Rsense0.6mohm. Load slope limited to3.5A/us at full output.',
'.param VIN=22.5 RCOMP=15k CCOMP=4.7n CPAR=100p',
'Vinput vin 0 {VIN}','Vaux aux 0 5','Vrun run 0 5',
'Vmaster sync0 0 PULSE(0 5 0 10n 10n 3.98u 8u)',
'Rtop out fb 6.8125k','Rbottom fb 0 1k','Rcomp ith z {RCOMP}','Ccomp z 0 {CCOMP}','Cpar ith 0 {CPAR}',
'Css ss 0 15n','.lib LTC3890.sub',
'.model PWR SW(Ron=2m Roff=100Meg Vt=2.5 Vh=.1)',
'.model BODY D(Is=1n Rs=1m N=1.2 Cjo=500p Tt=20n BV=60)',
'.model BOOT D(Is=1n Rs=.1 N=1.1 Cjo=10p BV=60)']
for ic in range(3):
 a=2*ic+1;b=a+1
 nd={'Sense1-':'out','Freq':f'freq{ic}','PHASEMD':'0','CLKOUT':f'sync{ic+1}','PLLIN/Mode':f'sync{ic}','SGND':'0','Run1':'run','Run2':'run','Sense2-':'out','Sense2+':f'cs{b}','Vfb2':'fb','Ith2':'ith','Track/SS2':'ss','Pgood2':f'pg{b}','TG2':f'tg{b}','SW2':f'sw{b}','Boost2':f'bst{b}','BG2':f'bg{b}','INTVcc':f'ivcc{ic}','EXTVcc':'aux','PGND':'0','Vin':'vin','BG1':f'bg{a}','Boost1':f'bst{a}','SW1':f'sw{a}','TG1':f'tg{a}','Pgood1':f'pg{a}','Ilim':f'ilim{ic}','Track/SS1':'ss','Ith1':'ith','Vfb1':'fb','Sense1+':f'cs{a}'}
 s += [f'XU{ic+1} '+' '.join(nd[n] for _,n in sorted(pins))+' LTC3890',f'Rfreq{ic} freq{ic} 0 27.4k',f'Civcc{ic} ivcc{ic} 0 4.7u',f'Rilim{ic} ilim{ic} 0 1T']
 for ch in [a,b]:
  s += [f'Rpg{ch} aux pg{ch} 100k',f'Dboot{ch} ivcc{ic} bst{ch} BOOT',f'Cboot{ch} bst{ch} sw{ch} 220n',f'SH{ch} vin sw{ch} tg{ch} sw{ch} PWR',f'SL{ch} sw{ch} 0 bg{ch} 0 PWR',f'DH{ch} sw{ch} vin BODY',f'DL{ch} 0 sw{ch} BODY',f'CGH{ch} tg{ch} sw{ch} 6.24n',f'CGL{ch} bg{ch} 0 36n',f'L{ch} sw{ch} cs{ch} 1.2u Rser=.00023554',f'Rsense{ch} cs{ch} out .0006']
s += ['Rsyncend sync3 0 1G','Cout out 0 100m Rser=250u','Vpower power 0 PWL(0 200 4m 200 4.073142857m 1800 6m 1800)',
'Cloadstate loadstate 0 1u IC=0','Rloadref loadstate 0 1T','Btrack 0 loadstate I=1u*limit((if(time<3m,max(0,V(out)/.1953125),if(V(out)>5,V(power)/max(V(out),.5),0))-V(loadstate))/100n,-3.5Meg,3.5Meg)','Bload out 0 I=V(loadstate)',
'.options plotwinsize=0 reltol=.0003 abstol=1n vntol=1u','.save V(out) V(ith) V(ss) V(sync1) V(sync2) V(sw1) V(sw2) V(sw3) V(sw4) V(sw5) V(sw6) I(Bload) '+ ' '.join(f'I(L{i})' for i in range(1,7)),
'.tran 0 6m 0 100n startup','.meas tran vpre AVG V(out) FROM 3.8m TO 3.99m','.meas tran vmin MIN V(out) FROM 4m TO 5m','.meas tran vmax MAX V(out) FROM 4m TO 5m','.meas tran vfinal AVG V(out) FROM 5.5m TO 6m']
for ch in range(1,7):s.append(f'.meas tran i{ch} AVG I(L{ch}) FROM 5.5m TO 6m')
s += ['.end'];(R/'spice/selected_six_phase_up.cir').write_text('\n'.join(s)+'\n')
(R/'results/controller_provenance.json').write_text(json.dumps({'controller':'LTC3890','model_sha256':hashlib.sha256((lib/'sub/LTC3890.sub').read_bytes()).hexdigest(),'model_source':'Installed official LTspice library; encrypted model not redistributed','symbol_port_order':[n for _,n in sorted(pins)],'gate_load_note':'Linear charge-equivalent loads only; no Miller/commutation loss verification','clock_chain':'PHASMD GND each; dual phase180deg, CLKOUT+60deg; controller pairs0/180,60/240,120/300'},indent=2)+'\n')
