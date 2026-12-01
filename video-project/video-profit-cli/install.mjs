#!/usr/bin/env node
/** Safe installer. Run from the EXISTING video-profit-studio-starter directory. */
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const packageRoot=path.dirname(fileURLToPath(import.meta.url));
const target=process.cwd();
if (!fs.existsSync(path.join(target,'AGENTS.md')) || !fs.existsSync(path.join(target,'schemas'))) {
  console.error('ERROR: Open your existing video-profit-studio-starter/ first (AGENTS.md + schemas/ required).');
  process.exit(2);
}
const tool=path.join(target,'.video-profit-cli','bin','video-profit.mjs');
if (!fs.existsSync(tool)) {
  console.error('ERROR: .video-profit-cli files missing. Extract the entire ZIP into the project root first.');
  process.exit(2);
}
const commands=['create','render','review','fix','improve','status'];
const pkgPath=path.join(target,'package.json');
const before=fs.existsSync(pkgPath)?fs.readFileSync(pkgPath,'utf8'):null;
let pkg=before?JSON.parse(before):{name:'video-profit-studio',private:true,version:'0.1.0'};
pkg.scripts??={};
const skipped=[];const added=[];
for(const name of commands){
  const key='video:'+name;
  const val=`node .video-profit-cli/bin/video-profit.mjs ${name}`;
  if(pkg.scripts[key] && pkg.scripts[key]!==val){skipped.push(key);continue;}
  if(!pkg.scripts[key]) {pkg.scripts[key]=val;added.push(key);}
}
if(added.length){
  if(before!==null){
    const folder=path.join(target,'.video-profit-cli','backups');
    fs.mkdirSync(folder,{recursive:true});
    const backup=path.join(folder,`package.${new Date().toISOString().replace(/[:.]/g,'-')}.json`);
    fs.writeFileSync(backup,before,{flag:'wx'});
    console.log('Backed up existing package.json:',path.relative(target,backup));
  }
  fs.writeFileSync(pkgPath,JSON.stringify(pkg,null,2)+'\n');
}
const cfg=path.join(target,'.video-profit-cli.json');
if(!fs.existsSync(cfg)){
  const example=path.join(packageRoot,'.video-profit-cli','templates','cli-config.example.json');
  fs.copyFileSync(example,cfg,fs.constants.COPYFILE_EXCL);
}
console.log('Video Profit CLI installed. New npm scripts:', added.join(', ')||'none needed');
if(skipped.length) console.log('Existing scripts NOT overwritten:',skipped.join(', '));
console.log('Run: npm run video:status');
console.log('To render, connect a working Remotion composition and valid project props.');
