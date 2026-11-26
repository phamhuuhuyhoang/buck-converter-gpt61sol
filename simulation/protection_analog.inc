* Shared analog approximation for protection validation.
* Amplifier: 100 dB DC gain / 10 MHz GBW, output rail limited.
* INA240A1: gain 20 and 400 kHz dominant pole. PWM recovery and offset are outside the model.
* Q20/Q21 are first-pass 2N7002 approximations. Temperature and production tolerance require bench data.
.subckt op9064 p m o vdd
Bgm 0 vstate I=limit(62.83185m*V(p,m),-2m,2m)
Cdom vstate 0 1n
Rdom vstate 0 1.59155Meg
Blow 0 vstate I=max(-V(vstate)-.03,0)*.05
Bhigh vstate 0 I=max(V(vstate)-V(vdd)+.03,0)*.05
Bout out_internal 0 V=limit(V(vstate),0,max(V(vdd)-.025,0))
Rout out_internal o 25
.ends op9064

.subckt track_clamp track command vdd
XU32C track err amp vdd op9064
Rin command err 10k
Cfb amp err 1n
Rg amp gate 1k
Mq track gate 0 0 TRACKFET
.model TRACKFET NMOS(Vto=1.65 Kp=.08 Lambda=.025 Rd=.3 Rs=.3 Cgso=20p Cgdo=5p)
.ends track_clamp

.subckt current_ith ith iavg iset vdd params: CCOMP_CC=47n
XU32B iavg err amp vdd op9064
Rcct iset err 10k
Rccz amp z 10k
Ccc z err {CCOMP_CC}
Rccl amp err 10Meg
Rccg amp gate 100
Mq ith gate source source CCFET
Rs source 0 100
.model CCFET NMOS(Vto=1.65 Kp=.08 Lambda=.025 Rd=.3 Rs=.3 Cgso=20p Cgdo=5p)
.ends current_ith

.subckt monitor240 sensep sensem ref vdd mon
Btarget raw 0 V=limit(V(ref)+20*V(sensep,sensem),.02,max(.02,V(vdd)-.05))
Rresponse raw mon 397.887
Cresponse mon 0 1n
.ends monitor240
