from pathlib import Path
import json
# Logic-level proposal:6MHz /8 ->750kHz,3-stage Johnson counter /6 ->125kHz.
# All three flip-flops must be reset to000 before enabling the converter.
state=(0,0,0);seq=[]
for _ in range(6):
 seq.append(state);state=(1-state[2],state[0],state[1])
assert state==(0,0,0) and len(set(seq))==6
rising=[]
for k in range(3):
 e=[j for j in range(6)if seq[j-1][k]==0 and seq[j][k]==1];assert len(e)==1;rising.append(e[0])
assert [(x-rising[0])%6 for x in rising]==[0,1,2]
assert all(sum(s[k]for s in seq)==3 for k in range(3))
d={'status':'Logic-level clock proposal only; no qualified oscillator/logic/POR BOM or timing verification','source_Hz':6000000,'divide_before_Johnson':8,'Johnson_states':seq,'output_clock_Hz':125000,'clock_phase_degrees':[0,60,120],'dual_controller_opposite_channels_degrees':[180,240,300],'power_on_reset_required':'All3flip-flops000; illegal010/101states form a separate2cycle and must be excluded by reset','physical_constraints':['Clock levels and edge rate must meet TI DEMB/SYNC requirements','XO and divider outputs require exact two-manufacturer candidates','Register outputs avoid combinational decode glitches','No spread spectrum or independent free-running clocks during interleaved operation']}
(Path(__file__).resolve().parent/'results/clock_plan.json').write_text(json.dumps(d,indent=2)+'\n')
print('Six-state Johnson clock plan checked;0/60/120degree outputs,50percent duty')
