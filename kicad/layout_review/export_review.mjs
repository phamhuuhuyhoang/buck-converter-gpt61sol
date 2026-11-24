// Native KiCad review plots only. This does not produce a fabrication release.
import {execFile} from 'node:child_process';
import {promisify} from 'node:util';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const run=promisify(execFile),root=path.dirname(fileURLToPath(import.meta.url));
const cli=process.env.KICAD_CLI||'/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli';
const board=path.join(root,'buck_integrated.kicad_pcb');
const jobs=[
 ['pcb','export','pdf','--mode-single','--layers','F.Cu,F.Fab,Edge.Cuts','--scale','0','-o',path.join(root,'layout_top.pdf'),board],
 ['pcb','export','pdf','--mode-single','--layers','B.Cu,B.Fab,Edge.Cuts','--mirror','--scale','0','-o',path.join(root,'layout_bottom.pdf'),board],
 ['pcb','export','pdf','--mode-multipage','--layers','F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu','--common-layers','Edge.Cuts','--scale','0','-o',path.join(root,'layout_copper_layers.pdf'),board],
 ['pcb','export','pdf','--mode-single','--layers','F.Cu,Edge.Cuts','--scale','0','-o',path.join(root,'power_copper_top.pdf'),board],
 ['pcb','render','-o',path.join(root,'placement_3d.png'),'--width','1800','--height','1200','--background','opaque','--quality','high','--rotate','-35,0,25','--zoom','.85',board]
];
for(const args of jobs){const r=await run(cli,args,{timeout:120000,maxBuffer:2000000});console.log(r.stdout.trim());}
