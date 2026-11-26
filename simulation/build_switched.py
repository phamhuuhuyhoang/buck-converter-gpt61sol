"""Build the short overload transient from the official six-phase base macro deck."""
from pathlib import Path

here = Path(__file__).resolve().parent
original = here.parent / 'design-history/16-ltc3890-switched-validation' / 'spice' / 'nominal_sequence.cir'
source = original.read_text().splitlines()
source = [line for i, line in enumerate(source)
          if i > 4 and not line.startswith(('* Six nominal', 'Vaux ', 'Raux ', 'Caux ', 'Vrun ', 'Vmaster '))]
joined = '\n'.join(source)
joined = joined[:joined.index('* Load startup behavior')]
joined = joined.replace('6.8125k', '6.81k').replace('Css ss 0 15n', 'Css ss 0 10n')
joined = joined.replace('.lib LTC3890.sub', '.lib LTC3890.sub\n.include protection_analog.inc')
peripherals = """
* Regulated VIN-derived rails approximated here. Separate bias-collapse test covers startup and backfeed.
Baux_target atarget 0 V=limit(V(vin)-.8,0,5.5)*tanh(time/100u)
Raux atarget aux .1
Caux aux 0 144u Rser=10m
Blogic logic 0 V=limit(V(aux)-.25,0,3.3)
Bcsref csref 0 V=.5*limit(V(logic)/3.3,0,1)
Bref ref2v5 0 V=limit(V(aux)-.4,0,2.5)
Ril_top ref2v5 iset 9.72k
Ril_bot iset 0 10k
Vrun_req run_req 0 PWL(0 0 250u 0 250.01u 1)
Brun run 0 V=3.3*V(run_req)*if(V(aux)>4.8,1,0)
Vclk clk 0 PULSE(0 1 0 10n 10n 3.98u 8u)
Bmaster sync0 0 V=V(clk)*V(logic)
* Accelerated TRACK command for the millisecond switched stress case.
* The separate firmware/plant case uses the full 100 ms sequence.
Vsscmd sscmd 0 PWL(0 0 250u 0 1.25m .8 1.27m .815)
Xtrack ss sscmd logic track_clamp
Xcc ith iavg iset logic current_ith
Cavg iavg 0 100n
"""
monitor = '\n'.join(
    f'Ximon{i} cs{i} out csref logic mon{i} monitor240\nRavg{i} mon{i} iavg 10k'
    for i in range(1, 7)
)
fixture = """
Vfault fault 0 PWL(0 0 3.5m 0 3.52m 1 7m 1 7.02m 0)
Bload out 0 I=max(V(out),0)*(50+V(fault)*(1/.0136-50))
Bphase phase_sum 0 V=I(L1)+I(L2)+I(L3)+I(L4)+I(L5)+I(L6)
.options plotwinsize=0 reltol=.0003 abstol=1n vntol=1u
.tran 0 9m 0 100n startup
.save V(out) V(vin) V(aux) V(logic) V(ith) V(ss) V(sscmd) V(phase_sum) V(iavg) V(iset) I(Bload)
.save I(L1) I(L2) I(L3) I(L4) I(L5) I(L6)
.meas tran pre_vout AVG V(out) FROM 3m TO 3.4m
.meas tran cc_out_a AVG I(Bload) FROM 6m TO 7m
.meas tran cc_inductor_a AVG V(phase_sum) FROM 6m TO 7m
.meas tran cc_out_v AVG V(out) FROM 6m TO 7m
.meas tran cc_out_min MIN V(out) FROM 6m TO 7m
.meas tran cc_out_max MAX V(out) FROM 6m TO 7m
.meas tran ith_overload AVG V(ith) FROM 6m TO 7m
.meas tran recovery_vout AVG V(out) FROM 8.6m TO 9m
"""
peaks = '\n'.join(f'.meas tran phase{i}_peak MAX I(L{i}) FROM 3.5m TO 7m' for i in range(1, 7))
(here / 'protection_switched_overload.cir').write_text(
    'LTC3890 six-phase switched overload with the board protection analog network\n'
    + joined + peripherals + monitor + fixture + peaks + '\n.end\n'
)

switched_base = ('LTC3890 six-phase switched overload with the board protection analog network\n'
                 + joined + peripherals + monitor + '\n')
long_case = switched_base
long_case += fixture.split('.options')[0].replace('3.5m','5m').replace('3.52m','5.02m').replace('7m 1 7.02m','16m 1 16.02m')
long_case += """
.options plotwinsize=0 reltol=.0003 abstol=1n vntol=1u
.tran 0 18m 0 100n startup
.save V(out) V(ith) V(ss) V(phase_sum) V(iavg) V(iset) I(Bload) I(L1) I(L2) I(L3) I(L4) I(L5) I(L6)
.meas tran pre_vout AVG V(out) FROM 4.5m TO 4.95m
.meas tran cc_early_out_a AVG I(Bload) FROM 7m TO 8m
.meas tran cc_final_out_a AVG I(Bload) FROM 15m TO 16m
.meas tran cc_final_inductor_a AVG V(phase_sum) FROM 15m TO 16m
.meas tran phase_sum_pkpk PP V(phase_sum) FROM 15m TO 16m
.meas tran cc_final_min MIN I(Bload) FROM 15m TO 16m
.meas tran cc_final_max MAX I(Bload) FROM 15m TO 16m
.meas tran cc_final_vpp PP V(out) FROM 15m TO 16m
.meas tran recovery_vout AVG V(out) FROM 17.6m TO 18m
"""
long_case += '\n'.join(f'.meas tran phase{i}_peak MAX I(L{i}) FROM 5.02m TO 16m' for i in range(1,7))
(here / 'protection_switched_long_overload.cir').write_text(long_case+'\n.end\n')

prebias = switched_base + """
* A current-limited source precharges the output, then disconnects before RUN.
* This is an accelerated switch-mode reverse-current screen.
Vpre pre 0 3.0
Vpre_ctl pre_ctl 0 PWL(0 1 190u 1 190.01u 0)
Bpre pre out I=V(pre_ctl)*limit(V(pre,out)/.0005,0,3500)
Cpre pre 0 100n
Bload out 0 I=max(V(out),0)*.16
Bphase phase_sum 0 V=I(L1)+I(L2)+I(L3)+I(L4)+I(L5)+I(L6)
.options plotwinsize=0 reltol=.0003 abstol=1n vntol=1u
.tran 0 3.5m 0 100n startup
.save V(out) V(ss) V(sscmd) V(phase_sum) V(ith) I(L1) I(L2) I(L3) I(L4) I(L5) I(L6)
.meas tran prebias_at_enable FIND V(out) AT=.25m
.meas tran lowest_vout MIN V(out) FROM .25m TO 1.25m
.meas tran negative_phase_sum MIN V(phase_sum) FROM .25m TO 1.25m
.meas tran final_vout AVG V(out) FROM 3.2m TO 3.5m
"""
(here / 'protection_switched_prebias.cir').write_text(prebias+'.end\n')

short = switched_base + """
* A resistive severe fault drives VOUT through the foldback threshold.
* The fixture stores energy in the original bulk output bank.
Vfault fault 0 PWL(0 0 3.7m 0 3.72m 1 6m 1)
Bload out 0 I=max(V(out),0)*(50+V(fault)*(1/.008-50))
Bphase phase_sum 0 V=I(L1)+I(L2)+I(L3)+I(L4)+I(L5)+I(L6)
.options plotwinsize=0 reltol=.0003 abstol=1n vntol=1u
.tran 0 6m 0 100n startup
.save V(out) V(ith) V(iavg) V(phase_sum) V(ss) I(Bload) I(L1) I(L2) I(L3) I(L4) I(L5) I(L6)
.meas tran uv_cross WHEN V(out)=4.375 FALL=1 TD=3.7m
.meas tran initial_fault_a MAX I(Bload) FROM 3.7m TO 4.3m
.meas tran final_out_v AVG V(out) FROM 5.5m TO 6m
.meas tran final_fault_a AVG I(Bload) FROM 5.5m TO 6m
.meas tran final_phase_a AVG V(phase_sum) FROM 5.5m TO 6m
.meas tran phase_sum_max MAX V(phase_sum) FROM 3.7m TO 6m
"""
(here / 'protection_switched_foldback.cir').write_text(short+'.end\n')
