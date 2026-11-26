function screen(cfg){
 const A=cfg.screen_assumptions;
 function losses(n,fs,m,hs,ls,mh,ml,p,vin,kname,bus=A.output_distribution_ohm){
 const k=A[kname],H=cfg.mosfets[hs],L=cfg.mosfets[ls],vo=6.125,i=p/vo,ip=i/n,d=vo/vin,f=fs*1.1,dr=vo*(1-d)/(m.L_H*.56*f),i2=ip*ip*1.01+dr*dr/12;
 const qh=H.Qoss_typ_C||A.missing_Qoss_assumption_C[hs],ql=L.Qoss_typ_C||A.missing_Qoss_assumption_C[ls];
 const terms={
 fet_conduction_W:n*i2*(d*H.rds_4v5_max_ohm*k.rds_hot_multiplier/mh+(1-d)*L.rds_4v5_max_ohm*k.rds_hot_multiplier/ml),
 switching_overlap_W:.5*vin*i*k.HS_overlap_s_for_one_device*(1+.5*(mh-1))*f,
 gate_drive_and_bias_conversion_W:n*(mh*(H.Qg_4v5_max_C||1.3*H.Qg_4v5_typ_C)+ml*(L.Qg_4v5_max_C||1.3*L.Qg_4v5_typ_C))*1.2*5*f/A.aux_efficiency,
 reverse_recovery_W:n*ml*(L.Qrr_typ_C||A.missing_Qrr_assumption_C[ls])*k.Qrr_multiplier*vin*f,
 Coss_screen_W:n*k.Qoss_energy_factor*vin*(mh*qh*Math.max(1,vin/(H.Qoss_test_V||vin))+ml*ql*Math.max(1,vin/(L.Qoss_test_V||vin)))*f,
 inductor_copper_W:n*i2*m.DCR_max_25C_ohm*(1+.00393*(k.device_C-25)),
 sense_shunts_W:n*i2*A.sense_shunt_ohm,
 core_loss_screen_W:n*k.core_W_per_phase_at_1uH_250k*(fs/250e3)**1.3*(1e-6/m.L_H)**.7,
 output_distribution_W:i*i*bus,
 controller_auxiliary_W:Math.ceil(n/2)*A.controller_overhead_W_per_dual+A.supervisor_bias_overhead_W,
 capacitor_screen_W:k.capacitor_loss_W};
 let total=Object.values(terms).reduce((a,b)=>a+b,0);terms.input_distribution_W=((p+total)/vin)**2*A.input_distribution_ohm;total+=terms.input_distribution_W;
 return {loss_W:total,eta:p/(p+total),terms};
 }
 let rows=[];
 for(const n of [6,8,10,12,14,16])for(const fs of [125e3,150e3,175e3,200e3,250e3,300e3])for(const m of cfg.inductors)for(const hs of ["TI60","IFX60"])for(const ls of ["TI40","TI40_18512","IFX40","TI60"])for(const mh of [1,2])for(const ml of [1,2,3]){
 const ripple=Math.max(...[6.125,6.375].flatMap(v=>[20.925,24.075].map(vin=>v*(1-v/vin)/(.56*m.L_H*.9*fs)))),ip=2000/6.125/n,peak=ip*1.1+ripple/2,rms=Math.hypot(ip*1.1,ripple/Math.sqrt(12));
 if(peak>m.Isat_typ_25C_A_at_30pct_drop||rms>m.Irms_40C_rise_A)continue;
 const row={phases:n,fs_Hz:fs,inductor:m.mpn,L_H:m.L_H,HS:hs,LS:ls,parallel_HS:mh,parallel_LS:ml,peak_A:peak,rms_A:rms,magnetic_floor_area_mm2:n*m.envelope_mm[0]*m.envelope_mm[1],common_controller_frequency:fs*.9>=250e3},ratios=[];
 for(const [frac,target]of [[.1,.9],[.2,.94],[.5,.96],[1,.91]]){
 const nom=losses(n,fs,m,hs,ls,mh,ml,frac*2000,22.5,"nominal");
 const bound=[20.925,22.5,24.075].map(v=>losses(n,fs,m,hs,ls,mh,ml,frac*2000,v,"bounding")).sort((a,b)=>b.loss_W-a.loss_W)[0],tag=frac*100;
 row["eta_nom_"+tag]=nom.eta;row["eta_bound_"+tag]=bound.eta;row["loss_bound_"+tag]=bound.loss_W;ratios.push(bound.loss_W/(frac*2000*(1/target-1)));
 }
 row.conditional_all_targets_pass=Math.max(...ratios)<=1;row.rank=Math.max(...ratios)+.003*n*(mh+ml)+.005*n;rows.push(row);
 }
 rows.sort((a,b)=>a.rank-b.rank);
 const best=rows[0],m=cfg.inductors.find(x=>x.mpn===best.inductor);
 const summary={scope:cfg.status,screened_survivors:rows.length,conditional_pass_count:rows.filter(x=>x.conditional_all_targets_pass).length,best_ranked:rows.slice(0,5),best_common:rows.filter(x=>x.common_controller_frequency).slice(0,3),best_each_magnetic:Object.fromEntries(cfg.inductors.map(m=>[m.mpn,rows.find(x=>x.inductor===m.mpn)])),best_half_load_terms_at24v075:losses(best.phases,best.fs_Hz,m,best.HS,best.LS,best.parallel_HS,best.parallel_LS,1000,24.075,"bounding"),busbar_sensitivity_at60uohm:losses(best.phases,best.fs_Hz,m,best.HS,best.LS,best.parallel_HS,best.parallel_LS,1000,24.075,"bounding",60e-6)};
 return {summary,shortlist:rows.slice(0,100)};
}
export { screen };
if (typeof process !== "undefined" && process.argv[1] && import.meta.url === (await import('node:url')).pathToFileURL(process.argv[1]).href) {
 const fs=await import('node:fs/promises'); const path=await import('node:path');
 const root=path.dirname((await import('node:url')).fileURLToPath(import.meta.url));
 const cfg=JSON.parse(await fs.readFile(path.join(root,'inputs.json'),'utf8'));
 const r=screen(cfg); await fs.mkdir(path.join(root,'results'),{recursive:true});
 await fs.writeFile(path.join(root,'results/loss_summary.json'),JSON.stringify(r.summary,null,2)+'\n');
 await fs.writeFile(path.join(root,'results/loss_shortlist.json'),JSON.stringify(r.shortlist,null,2)+'\n');
 console.log(JSON.stringify({count:r.summary.screened_survivors,passes:r.summary.conditional_pass_count}));
}
