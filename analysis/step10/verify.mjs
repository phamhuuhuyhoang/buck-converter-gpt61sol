// Run with Node on the Mac; each KiCad Python process loads one board only.
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const R=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const py='/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3';
const cli='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli';
const run=promisify(execFile),read=async f=>JSON.parse(await fs.readFile(path.join(R,f),'utf8'));
async function python(file,args=[]){await run(py,[file,...args],{cwd:R,timeout:90000,maxBuffer:10000000});console.log('PASS '+file);}
for(const [folder,stem,label] of [['layout_review','buck_integrated','full'],['controller_cell_review','controller_cell','cell']]){
 const board=`kicad/${folder}/${stem}.kicad_pcb`,out=`analysis/step10/results/${label}`;
 await python('analysis/step10/routing_quality.py',[board,out,'--check']);
 await run(cli,['pcb','drc','--all-track-errors','--format','json',...(label==='full'?['--schematic-parity']:[]),'-o',path.join(R,`kicad/${folder}/drc.json`),path.join(R,board)],{timeout:90000});
 const d=await read(`kicad/${folder}/drc.json`);
 if(d.violations.length||d.unconnected_items.length||(d.schematic_parity||[]).length)throw Error('Native DRC/parity failed: '+board);
 await python('kicad/layout_review/audit_power_copper.py',[board,label==='full'?'after':'cell',out]);
 const c=await read(out+'/copper_audit_'+(label==='full'?'after':'cell')+'.json');
 if(c.acute_outline_features.length||c.kelvin_pour_boundary_violations.length)throw Error('Copper audit failed: '+board);
}
await python('kicad/layout_review/audit_conventional_vias.py');
await python('kicad/layout_review/check_power_islands.py');
await python('kicad/controller_cell_review/check_power_paths.py');
await fs.copyFile(path.join(R,'analysis/step10/results/cell/copper_audit_cell.json'),path.join(R,'analysis/step9/results/copper_audit_cell.json'));
await python('kicad/layout_review/check_review.py');
await python('analysis/step6/check_functional.py');
await python('kicad/controller_cell_review/check_cell.py');
await python('analysis/step10/test_routing_quality.py');
for(const [from,to] of [['analysis/step8/results/conventional_via_audit.json','full/conventional_via_audit.json'],['analysis/step8/results/power_island_checks.json','full/power_island_checks.json'],['analysis/step9/results/cell_checks.json','cell/cell_checks.json'],['analysis/step9/results/cell_power_paths.json','cell/cell_power_paths.json'],['kicad/layout_review/review_checks.json','full/review_checks.json']])await fs.copyFile(path.join(R,from),path.join(R,'analysis/step10/results',to));
const reg=await read('analysis/step10/results/regression.json');
await run(cli,['pcb','drc','--all-track-errors','--format','json','-o',path.join(R,'analysis/step10/results/native_fixture_drc.json'),reg.native_rule_fixture_board],{timeout:90000});
const native=await read('analysis/step10/results/native_fixture_drc.json');
const results={scope:'Routing geometry only; fabrication and energizing remain on HOLD.',native_fixture_types:native.violations.reduce((a,v)=>(a[v.type]=(a[v.type]||0)+1,a),{}),native_warning_coverage:'Native angle/short-segment rules did not detect these fixtures in the installed KiCad. The independent --check audit is mandatory and regression-tested.',boards:[]};
for(const [folder,stem,label] of [['layout_review','buck_integrated','full'],['controller_cell_review','controller_cell','cell']]){
 const board=`kicad/${folder}/${stem}.kicad_pcb`,q=await read(`analysis/step10/results/${label}/routing_quality.json`);
 const bytes=await fs.readFile(path.join(R,board));const hash=createHash('sha256').update(bytes).digest('hex');
 if(q.board_sha256!==hash)throw Error('Stale quality audit');
 results.boards.push({board,sha256:hash,native_violations:0,open_connections:0,simplifiable_segments:q.removable_segments,acute_junctions_outside_lands:q.acute_junctions_outside_lands.length,short_segments_for_review:q.short_segment_review.length,constrained_local_candidates:q.constrained_local_candidates.length});
}
await fs.writeFile(path.join(R,'analysis/step10/results/verification.json'),JSON.stringify(results,null,2)+'\n');console.log(JSON.stringify(results,null,2));
