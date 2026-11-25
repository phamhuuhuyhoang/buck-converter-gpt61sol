* Authored load-interface model, NOT a manufacturer controller model.
* Nominal user data: rising7V trip, about1us power interruption, falling6.25V restart.
* Load input/sensor remains connected to OUT; commanded CPL current becomes zero.
* No load crowbar, voltage clamp, input-capacitance disconnect or inrush is implied.
* RC memory adds about0.7ns numerical transition time; transmission line givesTD.
* Restart is immediate in this model; real restart latency/ramp remains unspecified.
.SUBCKT CPL_OVP OUT RET PCMD BLOCKED PARAMS: VHI=7 VLO=6.25 TD=1u
EDECIDE DRIVE RET VALUE={IF(V(OUT,RET)>VHI,1,IF(V(OUT,RET)<VLO,0,V(MEM,RET)))}
RMEM DRIVE MEM 1k
CMEM MEM RET 1p IC=0
EBUFFER TSOURCE RET MEM RET 2
RSOURCE TSOURCE TINPUT 1k
TDELAY TINPUT RET DELAYED RET Z0=1k TD={TD}
RTERM DELAYED RET 1k
EBLOCK BLOCKED RET VALUE={IF(V(MEM,RET)>.5,IF(V(DELAYED,RET)>.5,1,0),0)}
RBLOCK BLOCKED RET 1G
GLOAD OUT RET VALUE={IF(V(BLOCKED,RET)>.5,0,IF(V(OUT,RET)>2,V(PCMD,RET)/MAX(V(OUT,RET),2),0))}
.ENDS CPL_OVP
