// Current CAD gate plus explicit, separately failing engineering release gate.
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const R=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),run=promisify(execFile);
const py='/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3';
const cli='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli';
const k=path.join(R,'design-history/kicad/layout_review'),sch=path.join(k,'buck_integrated.kicad_sch');
async function python(script,args=[]){const r=await run(py,[script,...args],{cwd:R,timeout:90000,maxBuffer:3000000});console.log('PASS '+script);return r;}
for(const args of [['sch','export','netlist','--format','kicadxml','-o',path.join(k,'buck_integrated.net'),sch],['sch','erc','--format','json','-o',path.join(k,'erc.json'),sch]])await run(cli,args,{timeout:90000,maxBuffer:2000000});
await python('design-history/12-feedback-correction/check_feedback.py');
await run(process.execPath,['design-history/11-strict-45-routing/verify.mjs'],{cwd:R,timeout:180000,maxBuffer:10000000});
await python('design-history/13-ti-dfm-review/make_drill_fixtures.py');
const fixture=JSON.parse(await fs.readFile(path.join(R,'design-history/13-ti-dfm-review/results/drill_fixture_path.json'),'utf8'));
const report=path.join(R,'design-history/13-ti-dfm-review/results/drill_rule_drc.json');
await run(cli,['pcb','drc','--all-track-errors','--format','json','-o',report,fixture.board],{timeout:90000});
const d=JSON.parse(await fs.readFile(report,'utf8'));
const drill=d.violations.filter(q=>q.type==='drill_out_of_range'),ring=d.violations.filter(q=>q.type==='annular_width');
if(drill.length!==1||!drill[0].items[0].description.includes('BAD_DRILL')||ring.length!==1||!ring[0].items[0].description.includes('BAD_RING'))throw Error('New native drill/annulus rules failed their negative controls');
if(d.violations.some(q=>q.type!=='via_dangling'&&q.items.some(i=>i.description.includes('GOOD_VIA'))))throw Error('Legal via rejected');
await fs.writeFile(path.join(R,'design-history/13-ti-dfm-review/results/drill_rule_verification.json'),JSON.stringify({negative_drill_detected:true,negative_annulus_detected:true,legal_0p25_0p55_via_pass:true,fixture_dangling_warnings_expected:3},null,2)+'\n');
await python('design-history/13-ti-dfm-review/check_cam.py');
await python('design-history/13-ti-dfm-review/release_gate.py');
let refused=false;
try{await python('design-history/13-ti-dfm-review/release_gate.py',['--require-release']);}catch(e){if(e.code!==2)throw e;refused=true;}
if(!refused)throw Error('An unresolved design was incorrectly released');
console.log('PASS: native/extended CAD, CAM consistency and release refusal. Engineering release remains HOLD.');
