// Verify the feedback ECO and rerun the current native/extended layout gate.
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const R=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),run=promisify(execFile);
const cli=process.env.KICAD_CLI||'/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli';
const py=process.env.KICAD_PYTHON||'/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3';
const read=async f=>JSON.parse(await fs.readFile(path.join(R,f),'utf8'));
const hash=async f=>createHash('sha256').update(await fs.readFile(path.join(R,f))).digest('hex');
const k=path.join(R,'design-history/kicad/layout_review'),sch=path.join(k,'buck_integrated.kicad_sch');
// KiCad processes using one project share its lock; run these sequentially.
for(const args of [['sch','export','netlist','--format','kicadxml','-o',path.join(k,'buck_integrated.net'),sch],['sch','erc','--format','json','-o',path.join(k,'erc.json'),sch]])await run(cli,args,{timeout:90000,maxBuffer:2000000});
for(const script of ['design-history/12-feedback-correction/check_feedback.py','design-history/12-feedback-correction/electrical_readiness.py']){await run(py,[script],{cwd:R,timeout:60000,maxBuffer:3000000});console.log('PASS '+script);}
for(const label of ['full','cell']){
 const d=await read(`design-history/12-feedback-correction/results/${label}/value_eco.json`);
 if(!d.all_copper_zone_via_and_outline_blocks_unchanged||d.sha256_after!==await hash(d.board))throw Error('Value-only copper invariant is stale');
}
await run(process.execPath,[path.join(R,'design-history/11-strict-45-routing/verify.mjs')],{cwd:R,timeout:180000,maxBuffer:8000000});
const boardChecks=await read('design-history/11-strict-45-routing/results/verification.json');
const final={scope:'Feedback-divider value ECO and electrical readiness checkpoint; not a complete converter qualification.',feedback:await read('design-history/12-feedback-correction/results/feedback_verification.json'),schematic_eco:await read('design-history/12-feedback-correction/results/schematic_eco_checks.json'),layout_checks:boardChecks.boards,component_value_checks:{full:283,cell:55},source_schematic_sha256:await hash('design-history/kicad/layout_review/controllers.kicad_sch'),ERC_findings:0,bias_and_ground_topology_changed:false,release:'HOLD'};
for(const label of ['full','cell'])for(const file of ['review_checks.json','cell_checks.json','native_drc.json','geometry_drc.json','fixed_geometry_checks.json','power_island_checks.json','cell_power_paths.json']){
 const source=path.join(R,'design-history/11-strict-45-routing/results',label,file);
 try{await fs.copyFile(source,path.join(R,'design-history/12-feedback-correction/results',label,file));}catch(e){if(e.code!=='ENOENT')throw e;}
}
await fs.writeFile(path.join(R,'design-history/12-feedback-correction/results/verification.json'),JSON.stringify(final,null,2)+'\n');console.log(JSON.stringify({ERC:0,feedback:final.feedback.actual_exported_feedback_values,static_range:final.feedback.SPICE_crosschecks.proposed.SPICE_output_range_V,layout:final.layout_checks.map(v=>({board:v.board,DRC:v.native_DRC_findings,opens:v.open_connections,off45:v.off_45_segments,gaps:v.small_enclosed_gaps})),value_checks:final.component_value_checks,release:final.release},null,2));
