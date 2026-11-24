function calculateBudgets() {
 const vo=6.25,vinMax=24.075,vinMin=20.925,P=2000;
 const rtop=9417,rbot=1000, ref=.6, dt=100;
 const err=.0001+2e-6*dt+.0004;
 function accuracy(refFrac,lineSpan){
  const nominal=ref*(1+rtop/rbot);
  const lo=ref*(1-refFrac)*(1+rtop*(1-err)/(rbot*(1+err)));
  const hi=ref*(1+refFrac)*(1+rtop*(1+err)/(rbot*(1-err)));
  const allowance=50e-9*rtop*(1+err)+vo*(.0002*lineSpan+.001)+.005;
  return {divider_nominal_V:nominal,per_resistor_fraction:err,unallocated_kelvin_noise_reserve_V:.005,low_V:lo-allowance,high_V:hi+allowance,max_abs_error_V:Math.max(vo-lo+allowance,hi+allowance-vo),within_static_1pct:lo-allowance>=vo*.99&&hi+allowance<=vo*1.01,within_steady_2pct:lo-allowance>=vo*.98&&hi+allowance<=vo*1.02};
 }
 const protection=[{name:"ADI_low",threshold:[.025,.035],r:.0005},{name:"ADI_middle",threshold:[.045,.055],r:.0005},{name:"TI_candidate",threshold:[.066,.082],r:.001}].map(x=>{
 const rTol=.01+.0001*100+.01, lmin=1.2e-6*.56, delay=250e-9, di=vinMax/lmin*delay;
 return {...x,r_fraction:rTol,Rmin_ohm:x.r*(1-rTol),Rmax_ohm:x.r*(1+rTol),early_trip_A:x.threshold[0]/(x.r*(1+rTol)),late_trip_A:x.threshold[1]/(x.r*(1-rTol)),additional_current_in_assumed_delay_A:di,late_peak_A:x.threshold[1]/(x.r*(1-rTol))+di,delay_is_qualification_target_not_vendor_max:true,threshold_test_common_mode_qualification_open:true};
 });
 const source=[];
 for(const r of [.0001,.001,.01])for(const l of [.1e-6,1e-6,2e-6])for(const c of [.001,.01,.02])for(const esr of [.0005,.005,.02]){
 const g=2200/vinMin**2,a2=l*c*(1-g*esr),a1=-l*g+r*c*(1-g*esr)+c*esr,a0=1-r*g;
 const D=a1*a1-4*a2*a0, maxReal=D>=0?(-a1+Math.sqrt(D))/(2*a2):-a1/(2*a2);
 source.push({R_ohm:r,L_H:l,C_F:c,ESR_ohm:esr,a2,a1,a0,max_pole_real_per_s:maxReal,stable:a2>0&&a1>0&&a0>0,minimum_ESR_ohm:Math.max(0,(l*g/c-r)/(1-r*g))});
 }
 const volumeIn3=2000/42.25,volumeMm3=volumeIn3*25.4**3,boardArea=200*140;
 const loss=116.7516281265831,thermal=[];
 // Optimistic full-footprint sink. Fin geometry is an engineering sensitivity, not vendor performance.
 const finArea=14*2*.2*.020,baseArea=.2*.14-14*.0015*.2,effectiveArea=.9*finArea+baseArea;
 for(const h of [3,5,8,10])for(const ts of [80,90,100,110]){
 thermal.push({h_W_per_m2K:h,sink_C:ts,effective_area_m2:effectiveArea,convection_W:h*effectiveArea*(ts-40),supports_best_screen_loss:h*effectiveArea*(ts-40)>=loss});
 }
 const rho=1.724e-8,railArea=2*.020*.002,loopLength=.12;
 const busR=rho*loopLength/railArea*(1+.00393*80)+4*5e-6;
 const dg=2200/vinMin**2,dR=.0001,dL=2e-6,Cmain=.001,Cd=.01,Rd=.02;
 const dcoef={a3:dL*Cmain*Cd*Rd,a2:dL*(Cmain+Cd-dg*Cd*Rd)+dR*Cmain*Cd*Rd,a1:-dL*dg+dR*(Cmain+Cd-dg*Cd*Rd)+Cd*Rd,a0:1-dR*dg};
 const damper={R_ohm:dR,L_H:dL,Cmain_F:Cmain,Cd_F:Cd,Rd_ohm:Rd,g_S:dg,coefficients:dcoef,routh_margin:dcoef.a2*dcoef.a1-dcoef.a3*dcoef.a0,stable:Object.values(dcoef).every(x=>x>0)&&dcoef.a2*dcoef.a1>dcoef.a3*dcoef.a0,scope:"Hypothetical RC damper branch; no DC current through resistor in steady state. Ignores converter input capacitance ESR, supply control, startup/precharge and capacitor ripple/thermal ratings."};
 return {
 status:"Conditional calculations; assumptions do not establish qualification",
 accuracy:{assumptions:"LTC3855 reference hot +/-1%; resistor 0.01%,2ppm/C over100K; assumed0.04% life drift per resistor is typical70C/10kh data, not hot guaranteed lifetime. +/-5mV Kelvin/noise target unverified; resistor self-heating/TCR tracking included only within100K; no trim credit.",untrimmed_15V_reference:accuracy(.01,vinMax-15),factory_trimmed_22v5_line_span_only_sensitivity:accuracy(.01,vinMax-22.5)},
 protection,
 source:{scope:"Hypothetical passive RLC plus constant input power2200W at20.925V, infinite CPL bandwidth; not measured bench supply or closed converter impedance.",characteristic:"L*C*(1-g*ESR)*s^2 + [-L*g+R*C*(1-g*ESR)+C*ESR]*s + (1-R*g), g=Pin/Vin^2",count:source.length,unstable_count:source.filter(x=>!x.stable).length,worst:source.reduce((a,b)=>a.max_pole_real_per_s>b.max_pole_real_per_s?a:b),corners:source,parallel_RC_example:damper,source_current_A:2200/vinMin,input_caps_10mF_energy_J:.5*.01*vinMax**2,output_caps_100mF_energy_J:.5*.1*(vo*1.03)**2,active_source_150A_10us_energy_J:vinMax*150*10e-6,power_limit_3kW_10us_energy_J:.03,bench_stored_energy:"UNBOUNDED until measured/specified"},
 thermal:{volume_limit_in3:volumeIn3,volume_limit_cm3:volumeMm3/1000,height_at_200x140_mm:volumeMm3/boardArea,component_pcb_full_sink_stack_mm:22.55+1.6+3+20,assumed_full_sink_height_mm:23,conservative_screen_full_loss_W:loss,required_sink_theta_at90C_C_per_W:50/loss,radiation_credited_W:0,optimistic_sink_sensitivities:thermal,scope:"Rejects assumed stacking; does not prove every possible geometry infeasible. Full sink footprint is an optimistic allowance and leaves no component footprint at its side."},
 busbar:{description:"Proposed two parallel60x20x2mm copper bars per rail; four bars total; four loop contacts each target<=5uohm; no qualification.",copper_loop_R_100C_ohm:busR-20e-6,total_loop_R_100C_ohm:busR,volume_cm3:4*60*20*2/1000,half_load_saving_vs120u_W:(1000/6.125)**2*(.00012-busR),full_load_saving_vs120u_W:(2000/6.125)**2*(.00012-busR)},
 current_rating_A:P/(vo*.98)
 };
}
export { calculateBudgets };
if (typeof process !== "undefined" && process.argv[1] && import.meta.url === (await import('node:url')).pathToFileURL(process.argv[1]).href) {
 const fs=await import('node:fs/promises');const url=await import('node:url'); const path=await import('node:path');
 const root=path.dirname(url.fileURLToPath(import.meta.url)); await fs.mkdir(path.join(root,'results'),{recursive:true});
 await fs.writeFile(path.join(root,'results/worst_case_budgets.json'),JSON.stringify(calculateBudgets(),null,2)+'\n');
 console.log('Wrote conditional worst-case budgets');
}
