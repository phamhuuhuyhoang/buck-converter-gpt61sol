// Export an explicitly unreleased, reproducible manufacturing review package.
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const R=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),run=promisify(execFile);
const py='/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3';
const cli='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli';
const out=path.join(R,'manufacturing/generated/ti_dfm_review'),k=path.join(R,'design-history/kicad/layout_review'),board=path.join(k,'buck_integrated.kicad_pcb');
const temp=await fs.mkdtemp(path.join(os.tmpdir(),'buck-cam-'));
const env={...process.env,BUCK_TI_DFM_DIR:out};
for(const d of ['gerber','drill','assembly'])await fs.mkdir(path.join(out,d),{recursive:true});
async function native(a){await run(cli,a,{timeout:120000,maxBuffer:3000000});}
await native(['pcb','export','gerbers','--layers','F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts','--no-protel-ext','--subtract-soldermask','-o',path.join(out,'gerber')+'/',board]);
await native(['pcb','export','drill','--format','excellon','--drill-origin','absolute','--excellon-units','mm','--excellon-separate-th','--generate-map','--generate-report','--report-path',path.join(out,'drill/drill_report.txt'),'-o',path.join(out,'drill')+'/',board]);
await native(['pcb','export','pos','--format','csv','--units','mm','--side','both','--exclude-dnp','-o',path.join(out,'assembly/native_all_positions.csv'),board]);
const alias=path.join(temp,'aliases.kicad_pcb');
await run(py,['design-history/13-ti-dfm-review/prepare_cam_registers.py',alias],{cwd:R,env,timeout:60000,maxBuffer:2000000});
await native(['pcb','export','ipcd356','-o',path.join(out,'buck_integrated.d356'),alias]);
await native(['sch','export','pdf','-o',path.join(k,'buck_integrated.pdf'),path.join(k,'buck_integrated.kicad_sch')]);
await run(process.execPath,['design-history/11-strict-45-routing/export_review.mjs'],{cwd:R,timeout:240000,maxBuffer:4000000});
await run(process.execPath,['design-history/13-ti-dfm-review/verify.mjs'],{cwd:R,env,timeout:240000,maxBuffer:12000000});
await run(py,['design-history/13-ti-dfm-review/package_review.py'],{cwd:R,env,timeout:90000,maxBuffer:3000000});
await fs.rm(temp,{recursive:true});
console.log('Created manufacturing/generated/buck_2kw_DFM_REVIEW_NOT_FOR_FAB.zip; electrical/engineering release HOLD.');
