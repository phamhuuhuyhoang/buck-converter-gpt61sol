// Required acceptance gate for saved boards: native and extended DRC.
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
const R=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const py=process.env.KICAD_PYTHON||'/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3';
const cli=process.env.KICAD_CLI||'/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli';
const run=promisify(execFile),read=async f=>JSON.parse(await fs.readFile(path.join(R,f),'utf8'));
const hash=async f=>createHash('sha256').update(await fs.readFile(path.join(R,f))).digest('hex');
async function python(file,args=[]){await run(py,[file,...args],{cwd:R,timeout:120000,maxBuffer:10000000});console.log('PASS '+file+(args.length?' '+args[0]:''));}
const boards=[['layout_review','buck_integrated','full'],['controller_cell_review','controller_cell','cell']];
const summary={scope:'Strict octilinear routing and small copper-gap geometry revision. Electrical qualification and release remain HOLD.',boards:[]};
for(const [folder,stem,label] of boards){
 const board=`design-history/kicad/${folder}/${stem}.kicad_pcb`,out=`design-history/11-strict-45-routing/results/${label}`;
 await python('design-history/11-strict-45-routing/geometry_drc.py',[board,out,'--check']);
 await python('design-history/11-strict-45-routing/check_fixed_geometry.py',[board,out,label]);
 // Free-angle straight shortcuts from step 10 are not an acceptance criterion.
 await python('design-history/10-routing-cleanup/routing_quality.py',[board,out]);
 const routing=await read(out+'/routing_quality.json');
 if(routing.acute_junctions_outside_lands.length)throw Error('Exposed acute routing fold: '+board);
 await run(cli,['pcb','drc','--all-track-errors','--format','json',...(label==='full'?['--schematic-parity']:[]),'-o',path.join(R,`design-history/kicad/${folder}/drc.json`),path.join(R,board)],{timeout:90000});
 const drc=await read(`design-history/kicad/${folder}/drc.json`);
 if(drc.violations.length||drc.unconnected_items.length||(drc.schematic_parity||[]).length)throw Error('Native DRC/parity failed: '+board);
 await fs.copyFile(path.join(R,`design-history/kicad/${folder}/drc.json`),path.join(R,out,'native_drc.json'));
 await python('design-history/kicad/layout_review/audit_power_copper.py',[board,label==='full'?'current':'cell',out]);
 const copper=await read(out+'/copper_audit_'+(label==='full'?'current':'cell')+'.json');
 if(copper.acute_outline_features.length||copper.kelvin_pour_boundary_violations.length)throw Error('Filled copper/sense-boundary audit failed: '+board);
 const geometry=await read(out+'/geometry_drc.json'),fixed=await read(out+'/fixed_geometry_checks.json');
 const sha=await hash(board);if(geometry.board_sha256!==sha||fixed.board_sha256!==sha)throw Error('Stale audit');
 summary.boards.push({board,board_sha256:sha,custom_rules_sha256:await hash(`design-history/kicad/${folder}/${stem}.kicad_dru`),native_DRC_findings:0,open_connections:0,schematic_parity:label==='full'?0:'subset only',off_45_segments:geometry.off_45_tracks.length,track_arcs:geometry.track_arcs.length,small_enclosed_gaps:geometry.small_enclosed_gaps.length,unanchored_small_islands:geometry.small_unanchored_copper_islands.length,exposed_acute_two_track_junctions:0,acute_filled_copper_features:0,power_pour_sense_bypasses:0,footprints_unchanged:fixed.footprints_unchanged,vias_unchanged:fixed.via_geometry_and_process_unchanged,protected_sense_paths:fixed.protected_path_components_preserved,current_locked_segments:fixed.current_locked_segments,short_segments_for_review:routing.short_segment_review.length});
}
await python('design-history/kicad/layout_review/audit_conventional_vias.py');
await python('design-history/kicad/layout_review/check_power_islands.py');
await python('design-history/kicad/controller_cell_review/check_power_paths.py');
await fs.copyFile(path.join(R,'design-history/11-strict-45-routing/results/cell/copper_audit_cell.json'),path.join(R,'design-history/09-controller-cell-rework/results/copper_audit_cell.json'));
await python('design-history/kicad/layout_review/check_review.py');
await python('design-history/06-ti-board-layout/check_functional.py');
await python('design-history/kicad/controller_cell_review/check_cell.py');
await python('design-history/11-strict-45-routing/test_geometry_drc.py');
const reg=await read('design-history/11-strict-45-routing/results/regression.json');
for(const [folder,stem,label] of boards){
 for(const [tag,board] of [['bad',reg.native_bad_board],['good',reg.native_good_board]]){
  await fs.copyFile(path.join(R,`design-history/kicad/${folder}/${stem}.kicad_dru`),board.replace('.kicad_pcb','.kicad_dru'));
  await run(cli,['pcb','drc','--all-track-errors','--format','json','-o',path.join(R,`design-history/11-strict-45-routing/results/fixtures/native_${label}_${tag}.json`),board],{timeout:90000});
  const drc=await read(`design-history/11-strict-45-routing/results/fixtures/native_${label}_${tag}.json`);
  const failures=drc.violations.filter(v=>v.type==='assertion_failure');
  if(tag==='bad'&&(failures.length!==1||!failures[0].items[0].description.includes('[BAD_DIRECTION]')))throw Error('Native direction assertion missed its negative fixture: '+label);
  if(tag==='good'&&failures.length)throw Error('Native direction assertion rejected legal directions: '+label);
 }
}
summary.regressions={...reg,native_direction_failure_detected:true,native_legal_directions_pass:true,native_rule_files_tested:['full','cell'],fixture_note:'The minimal fixture has an intentional single-layer via warning; assertions and extended-DRC outcomes are tested separately.'};
for(const [from,to] of [['design-history/08-conventional-vias/results/conventional_via_audit.json','full/conventional_via_audit.json'],['design-history/08-conventional-vias/results/power_island_checks.json','full/power_island_checks.json'],['design-history/09-controller-cell-rework/results/cell_checks.json','cell/cell_checks.json'],['design-history/09-controller-cell-rework/results/cell_power_paths.json','cell/cell_power_paths.json'],['design-history/kicad/layout_review/review_checks.json','full/review_checks.json'],['design-history/06-ti-board-layout/results/functional_connectivity.json','functional_connectivity.json']])await fs.copyFile(path.join(R,from),path.join(R,'design-history/11-strict-45-routing/results',to));
summary.area_rule={enclosed_empty_gap_max_mm2:.10,minimum_resolved_polygon_area_mm2:1e-7,unanchored_copper_island_max_mm2:.02,polygon_approximation_mm:.001,origin:'Engineering review policy; not a fabricator specification.'};
summary.geometry_checker_sha256=await hash('design-history/11-strict-45-routing/geometry_drc.py');
await fs.writeFile(path.join(R,'design-history/11-strict-45-routing/results/verification.json'),JSON.stringify(summary,null,2)+'\n');console.log(JSON.stringify(summary,null,2));
