import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const pack=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const command=(cwd,...args)=>spawnSync('node',args,{cwd,encoding:'utf8'});
function setup(){
  const p=fs.mkdtempSync(path.join(os.tmpdir(),'vp-cli-test-'));
  fs.writeFileSync(path.join(p,'AGENTS.md'),'# Main instructions\n');
  fs.mkdirSync(path.join(p,'schemas'));
  fs.copyFileSync(path.join(pack,'install.mjs'),path.join(p,'install.mjs'));
  fs.cpSync(path.join(pack,'.video-profit-cli'),path.join(p,'.video-profit-cli'),{recursive:true});
  return p;
}
const cli=['.video-profit-cli/bin/video-profit.mjs'];

test('installer preserves package.json dependencies and existing scripts',()=>{
  const p=setup();
  const existing={name:'custom',scripts:{build:'echo ok','video:review':'custom-do-not-replace'},dependencies:{react:'1.2.3'}};
  fs.writeFileSync(path.join(p,'package.json'),JSON.stringify(existing));
  let r=command(p,'install.mjs'); assert.equal(r.status,0,r.stderr);
  const pkg=JSON.parse(fs.readFileSync(path.join(p,'package.json'),'utf8'));
  assert.equal(pkg.scripts['video:review'],'custom-do-not-replace');
  assert.equal(pkg.dependencies.react,'1.2.3');
  assert.ok(pkg.scripts['video:create']);assert.ok(pkg.scripts['video:improve']);
  assert.ok(fs.readdirSync(path.join(p,'.video-profit-cli','backups')).length);
  const before=fs.readFileSync(path.join(p,'package.json'),'utf8');
  r=command(p,'install.mjs');assert.equal(r.status,0);assert.equal(fs.readFileSync(path.join(p,'package.json'),'utf8'),before);
  fs.rmSync(p,{recursive:true,force:true});
});

test('project creation is isolated; no overwrites; no fictitious approvals',()=>{
  const p=setup();
  let r=command(p,...cli,'create','--project','nokia','--topic','The Rise and Fall of Nokia','--duration','60');
  assert.equal(r.status,0,r.stderr);
  const base=path.join(p,'data/projects/nokia');
  const brief=JSON.parse(fs.readFileSync(path.join(base,'brief.json'),'utf8'));
  assert.equal(brief.durationSeconds,60);assert.equal(brief.approvalStatus,'draft');
  assert.deepEqual(JSON.parse(fs.readFileSync(path.join(base,'asset-manifest.json'),'utf8')).assets,[]);
  assert.ok(fs.existsSync(path.join(p,'public/projects/nokia/clips')));
  r=command(p,...cli,'create','--project','nokia','--topic','Again');assert.notEqual(r.status,0);
  r=command(p,...cli,'status','--project','nokia');assert.equal(r.status,0);assert.match(r.stdout,/Videos: 0/);
  r=command(p,...cli,'render','--project','nokia');assert.notEqual(r.status,0);assert.match(r.stderr,/Remotion is not installed/);
  r=command(p,...cli,'review','--project','nokia');assert.notEqual(r.status,0);assert.match(r.stderr,/No MP4 found/);
  fs.rmSync(p,{recursive:true,force:true});
});

test('review makes actual evidence and pending report; does not invent score', {timeout:25000},()=>{
  const has = program => spawnSync('which',[program]).status===0;
  if(!has('ffmpeg')||!has('ffprobe')||!has('python3'))return;
  const p=setup();
  const files=path.join(pack,'tests','fixtures');
  if(!fs.existsSync(files))return; // CI bundle may omit integration fixtures; unit tests above remain valid
  fs.mkdirSync(path.join(p,'tools'));
  for(const f of ['video_review_prepare.py','qa_gate.py'])fs.copyFileSync(path.join(files,f),path.join(p,'tools',f));
  fs.copyFileSync(path.join(files,'qa-policy.json'),path.join(p,'qa-policy.json'));
  const d=path.join(p,'output/demo');fs.mkdirSync(d,{recursive:true});
  const video=path.join(d,'hook-v0.mp4');
  const ff=spawnSync('ffmpeg',['-y','-f','lavfi','-i','color=c=blue:s=320x180:r=10','-f','lavfi','-i','anullsrc=r=44100:cl=mono','-t','2','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',video],{encoding:'utf8'});
  assert.equal(ff.status,0,ff.stderr?.slice(-500));
  const r=command(p,...cli,'review','--project','demo');
  assert.equal(r.status,0,r.stderr);
  const review=JSON.parse(fs.readFileSync(path.join(p,'reports/demo/review-v0.json'),'utf8'));
  assert.equal(review.actualMp4Reviewed,false);
  assert.ok(Object.values(review.scores).every(v=>v===null));
  assert.ok(fs.existsSync(path.join(p,'reports/demo/evidence-v0/metadata.json')));
  const g=command(p,...cli,'fix','--project','demo');
  assert.equal(g.status,0,g.stderr);
  const gate=JSON.parse(fs.readFileSync(path.join(p,'reports/demo/gate-v0.json'),'utf8'));
  assert.equal(gate.status,'BLOCKED');
  fs.rmSync(p,{recursive:true,force:true});
});
