// Native review plots and CAD-derived GH3 detail; no fabrication release.
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const R=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..'),run=promisify(execFile);
const cli=process.env.KICAD_CLI||'/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli';
const py=process.env.KICAD_PYTHON||'/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3';
for(const [folder,stem,prefix,all,render] of [['layout_review','buck_integrated','layout','layout_copper_layers','placement_3d'],['controller_cell_review','controller_cell','controller_cell','controller_cell_copper','controller_cell_3d']]){
 const root=path.join(R,'kicad',folder),board=path.join(root,stem+'.kicad_pcb');
 for(const [name,layers,extra] of [[prefix+'_top','F.Cu,F.Fab,Edge.Cuts',[]],[prefix+'_bottom','B.Cu,B.Fab,Edge.Cuts',['--mirror']]])await run(cli,['pcb','export','pdf','--mode-single','--layers',layers,...extra,'--scale','0','-o',path.join(root,name+'.pdf'),board],{timeout:90000});
 await run(cli,['pcb','export','pdf','--mode-multipage','--layers','F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu','--common-layers','Edge.Cuts','--scale','0','-o',path.join(root,all+'.pdf'),board],{timeout:90000});
 if(folder==='layout_review')await run(cli,['pcb','export','pdf','--mode-single','--layers','F.Cu,Edge.Cuts','--scale','0','-o',path.join(root,'power_copper_top.pdf'),board],{timeout:90000});
 await run(cli,['pcb','render','-o',path.join(root,render+'.png'),'--width','1800','--height','1200','--background','opaque','--quality','high','--rotate','-35,0,25','--zoom','.85',board],{timeout:120000,maxBuffer:2000000});
 await run('/usr/bin/osascript',['-l','JavaScript',path.join(root,folder==='layout_review'?'render_review_previews.js':'render_previews.js'),root],{timeout:90000});
 console.log('Refreshed '+folder+' PDFs, PNGs and 3D illustration');
}
const temp=await fs.mkdtemp(path.join(os.tmpdir(),'buck-gh3-before-'));
const original=await run('git',['show','1707b0f:kicad/layout_review/buck_integrated.kicad_pcb'],{cwd:R,maxBuffer:10000000});
const before=path.join(temp,'before.kicad_pcb');await fs.writeFile(before,original.stdout);
const results=path.join(R,'design-history/11-strict-45-routing/results');
for(const [tag,board] of [['before',before],['after',path.join(R,'design-history/kicad/layout_review/buck_integrated.kicad_pcb')]]){
 const svg=path.join(results,'gh3_'+tag+'.svg');
 await run(py,[path.join(R,'design-history/10-routing-cleanup/plot_gate_detail.py'),board,svg],{timeout:90000});
 let content=await fs.readFile(svg,'utf8');content=content.replace(/viewBox="[^"]+"/,'viewBox="100 65 3 2.2"').replace('width="1040" height="640"','width="1000" height="733"');await fs.writeFile(svg,content);
 await run('/usr/bin/sips',['-s','format','png',svg,'--out',path.join(results,'gh3_'+tag+'.png')],{timeout:60000});
}
await fs.rm(temp,{recursive:true});console.log('Refreshed CAD-derived GH3 before/after detail');
