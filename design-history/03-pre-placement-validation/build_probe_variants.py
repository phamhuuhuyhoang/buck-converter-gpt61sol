#!/usr/bin/env python3
"""Generate diagnostic variants from the validated40-port vendor-controller probe."""
from pathlib import Path
R=Path(__file__).resolve().parent/'spice'
base=(R/'ltc3855_probe.cir').read_text()
short='\n'.join(l for l in base.splitlines() if not l.startswith(('.tran','.meas')))
short=short.replace('.end','.tran 0 100u 0 100n startup\n.meas tran vend FIND V(out) AT=100u\n.meas tran ss_end FIND V(ss) AT=100u\n.meas tran imax MAX I(L1) FROM 0 TO 100u\n.end')+'\n'
down=base.replace('LTC3855 2-phase 6.25V controller probe;','LTC3855 2-phase 6.25V downward-load controller probe;').replace('PWL(0 50 4m 50 4.073142857m 450 6m 450)','PWL(0 450 4m 450 4.073142857m 50 6m 50)').replace('* Reconstructed from observed local deck before environment loss. Vendor macro not redistributed.','* Derived from revalidated local probe. Vendor macro not redistributed.')
stress=base.replace('VIN=22.5','VIN=24.075').replace('1.646666667u 3.333333333u','1.831851852u 3.703703704u').replace('1.2u Rser=.00024','.672u Rser=.00033432').replace('out .00038','out .0003914').replace('25m Rser=1m','20m Rser=2.4m').replace('* Reconstructed from observed local deck before environment loss. Vendor macro not redistributed.','* Stress point only: Vinmax,Lmin,Cmin,ESRmax,fmin; not a global worst-case proof.')
def slew(s):
 old='Bload out 0 I=if(time<3m,V(out)/.78125,if(V(out)>5,V(power)/V(out),0))'
 new='* Normalized load-current state:1V represents1A; quarter-system slope limit0.875A/us.\nCloadstate loadstate 0 1 IC=0\nRloadref loadstate 0 1T\nBtrack 0 loadstate I=limit((if(time<3m,max(0,V(out)/.78125),if(V(out)>5,V(power)/max(V(out),.5),0))-V(loadstate))/100n,-875k,875k)\nBload out 0 I=V(loadstate)'
 assert old in s
 return s.replace(old,new).replace('.save V(out)','.save I(Bload) V(loadstate) V(out)')
for name,s in [('ltc3855_startup_100us',short),('ltc3855_down',down),('ltc3855_up_stress',stress),('ltc3855_up_slew',slew(base)),('ltc3855_down_slew',slew(down))]:
 p=R/(name+'.cir')
 if p.exists() and p.read_text()!=s:raise ValueError('Existing variant differs: '+name)
 p.write_text(s)
print('Five diagnostic decks regenerated without changes')
