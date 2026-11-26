* Authored load only. Not a manufacturer controller or a qualified startup model.
* Nominal user OVP7V rising/1us interruption/6.25V falling automatic restart.
* Explicit100ns tracking assumption; normal actual current slew limited3.5A/us.
* OVP interruption bypasses the normal slew limit. Re-engagement is slew-limited
* here as an analysis assumption; the physical restart/inrush policy is unspecified.
.SUBCKT CPL_OVP_SLEW OUT RET PCMD BLOCKED PARAMS: VHI=7 VLO=6.25 TD=1u SLEW=3.5e6 TLOAD=100n
EDECIDE DRIVE RET VALUE={IF(V(OUT,RET)>VHI,1,IF(V(OUT,RET)<VLO,0,V(MEM,RET)))}
RMEM DRIVE MEM 1k
CMEM MEM RET 1p IC=0
EBUFFER TSOURCE RET MEM RET 2
RSOURCE TSOURCE TINPUT 1k
TDELAY TINPUT RET DELAYED RET Z0=1k TD={TD}
RTERM DELAYED RET 1k
EBLOCK BLOCKED RET VALUE={IF(V(MEM,RET)>.5,IF(V(DELAYED,RET)>.5,1,0),0)}
RBLOCK BLOCKED RET 1G
GTRACK RET ISTATE VALUE={LIMIT((IF(V(BLOCKED,RET)>.5,0,IF(V(OUT,RET)>2,V(PCMD,RET)/MAX(V(OUT,RET),2),0))-V(ISTATE,RET))/TLOAD,-SLEW,SLEW)}
CSTATE ISTATE RET 1 IC=0
RSTATE ISTATE RET 1e12
GLOAD OUT RET VALUE={IF(V(BLOCKED,RET)>.5,0,MAX(V(ISTATE,RET),0))}
.ENDS CPL_OVP_SLEW
