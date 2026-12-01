#!/usr/bin/env node
/** Video Profit Studio CLI — local-first, fail-closed, no paid API calls. */
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';

const root = process.cwd();
const addon = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const cmd = argv.shift() || 'help';
const flags = {};
for (let i = 0; i < argv.length; i++) {
  if (argv[i].startsWith('--')) {
    const [key, inline] = argv[i].slice(2).split('=', 2);
    flags[key] = inline ?? ((argv[i + 1] && !argv[i + 1].startsWith('--')) ? argv[++i] : true);
  }
}
const out = (...args) => console.log(...args);
const err = (...args) => console.error(...args);
const die = (msg, code = 2) => {throw Object.assign(new Error(msg), {exitCode: code});};
const file = (...parts) => path.join(root, ...parts);
const exists = (...parts) => fs.existsSync(file(...parts));
const readJson = p => JSON.parse(fs.readFileSync(p, 'utf8'));
const writeJson = (p, data) => {fs.mkdirSync(path.dirname(p), {recursive:true}); fs.writeFileSync(p, JSON.stringify(data,null,2) + '\n', {flag:'wx'});};
const writeText = (p, str) => {fs.mkdirSync(path.dirname(p),{recursive:true}); fs.writeFileSync(p,str,{flag:'wx'});};
const absInside = value => {
  const p = path.resolve(root, value);
  if (p !== root && !p.startsWith(root + path.sep)) die(`Path outside project blocked: ${value}`);
  return p;
};
const slug = text => String(text||'').trim().toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,64);
const id = () => {
  const val = flags.project || flags.id || 'demo';
  if (!/^[a-z0-9][a-z0-9-]{0,63}$/.test(val)) die('Use --project with lowercase letters, numbers or hyphens (max 64).');
  return val;
};
const cfg = exists('.video-profit-cli.json') ? readJson(file('.video-profit-cli.json')) : {
  remotion:{compositionId:'DocumentaryHookComposition',entryPoint:null,propsFile:null}, maxIterations:3
};
const policy = exists('qa-policy.json') ? readJson(file('qa-policy.json')) : null;
const run = (program, args, options={}) => {
  const r = spawnSync(program,args,{cwd:root,encoding:'utf8',maxBuffer:8*1024*1024,...options});
  if (r.error) die(`${program} failed: ${r.error.message}`);
  if (r.status !== 0) die(`${program} exited ${r.status}:\n${(r.stderr||r.stdout||'').slice(-1800)}`);
  return (r.stdout || '').trim();
};
const versionFrom = p => Number(path.basename(p).match(/-v(\d+)\.mp4$/)?.[1] || 0);
const projectOutput = project => file('output',project);
const projectReports = project => file('reports',project);
const listVideos = project => {
  const dirs = project==='demo' ? [projectOutput(project),file('output')] : [projectOutput(project)];
  const list=[];
  for(const d of dirs) if(fs.existsSync(d)) for(const name of fs.readdirSync(d)) {
    if(/^hook-v\d+\.mp4$/.test(name) && fs.statSync(path.join(d,name)).isFile()) list.push(path.join(d,name));
  }
  return list.sort((a,b)=>versionFrom(b)-versionFrom(a)||fs.statSync(b).mtimeMs-fs.statSync(a).mtimeMs);
};
const latestVideo = project => {
  if (flags.video) {const video=absInside(flags.video); if(!fs.existsSync(video)) die(`MP4 not found: ${flags.video}`);return video;}
  const list=listVideos(project);
  if(!list.length) die(`No MP4 found for ${project}. Use video:render or --video <path>.`);
  return list[0];
};
const evidenceDir = (project, v) => path.join(projectReports(project),'evidence-v'+v);
const reviewPath = (project, v) => path.join(projectReports(project),'review-v'+v+'.json');
const gatePath = (project, v) => path.join(projectReports(project),'gate-v'+v+'.json');
const versionLabel = v => 'v'+v;
const projectDataFile = (project, basename) => file('data','projects',project,basename);
const scriptOrDemo = (project,name) => {
  const p=projectDataFile(project,name);
  return fs.existsSync(p) ? p : (project==='demo' && exists('data','demo',name) ? file('data','demo',name) : null);
};
const relative = p => path.relative(root,p).replaceAll(path.sep,'/');

function ensureProjectFolder(project){
  const d=projectDataFile(project,'brief.json');
  if(!fs.existsSync(d)) die(`Project ${project} not found. Create with video:create -- --topic ... --project ${project}`);
}
function create() {
  const topic=flags.topic;
  if(typeof topic!=='string' || !topic.trim()) die('Provide --topic "Your video topic"');
  const project=flags.project || slug(topic);
  if(!/^[a-z0-9][a-z0-9-]{0,63}$/.test(project)) die('Invalid project ID');
  const duration=Number(flags.duration||30);
  if(!Number.isFinite(duration)||duration<=0||duration>3600) die('Duration must be 1..3600 seconds');
  const dst=file('data','projects',project);
  if(fs.existsSync(dst)) die(`Project already exists: ${relative(dst)}. No files overwritten.`);
  fs.mkdirSync(dst,{recursive:true});
  const base=file('public','projects',project);
  for(const name of ['images','clips','narration','music','sfx']) fs.mkdirSync(path.join(base,name),{recursive:true});
  const brief={projectId:project,topic:topic.trim(),title: flags.title || topic.trim(),language:'en',durationSeconds:duration,style:flags.style||'cinematic-documentary',audience:['US','UK','CA','AU'],approvalStatus:'draft',notes:'Script, research, narration and media must be approved before final export.'};
  writeJson(path.join(dst,'brief.json'),brief);
  writeJson(path.join(dst,'asset-manifest.json'),{projectId:project,assets:[],note:'Do not treat media found online as licensed without verification.'});
  writeJson(path.join(dst,'production.json'),{projectId:project,stage:'research',approvedForPublish:false,notes:[]});
  writeText(path.join(dst,'research.md'),`# ${brief.title}\n\n## Verified facts and primary sources\n\nTo research. No source claims approved yet.\n\n## Asset candidates and rights\n\nTo verify.\n`);
  out(`CREATED ${relative(dst)}\nASSETS ${relative(base)}\nNext: research, approve script/assets and provide narration before final export.`);
}
function render(project) {
  const remotion=cfg.remotion||{};
  if(!exists('node_modules','@remotion','cli') && !exists('node_modules','.bin','remotion')) die('Remotion is not installed locally. Ask Codex to install/verify the existing Remotion project first.');
  if(!remotion.compositionId) die('Set remotion.compositionId in .video-profit-cli.json');
  const vids=listVideos(project);
  const version = flags.version!==undefined ? Number(flags.version) : (vids.length? Math.max(...vids.map(versionFrom))+1:0);
  if(!Number.isInteger(version)||version<0||version>10000) die('Invalid --version');
  const target=path.join(projectOutput(project),`hook-v${version}.mp4`);
  if(fs.existsSync(target)) die(`Render already exists: ${relative(target)}. Versions are never overwritten.`);
  fs.mkdirSync(path.dirname(target),{recursive:true});
  const args=['--no-install','remotion','render'];
  if(remotion.entryPoint) args.push(absInside(remotion.entryPoint));
  args.push(remotion.compositionId,target,'--codec=h264','--overwrite=false');
  const projectProps=projectDataFile(project,'remotion-props.json');
  const props=flags.props || (fs.existsSync(projectProps)?relative(projectProps):null) || remotion.propsFile;
  if(project!=='demo' && !props) die(`Missing ${relative(projectProps)}. Codex must connect the composition to this project's storyboard; refusing to render the demo for another topic.`);
  if(props) {const p=absInside(props);if(!fs.existsSync(p)) die(`Missing Remotion props file: ${props}`);args.push(`--props=${p}`);}
  out(`Rendering ${relative(target)} (Remotion composition: ${remotion.compositionId})`);
  run('npx',args,{stdio:'inherit'});
  if(!fs.existsSync(target)||fs.statSync(target).size===0) die('Render command exited without producing a usable file.');
  out(`RENDERED ${relative(target)}`);return {video:target,version};
}
function prepareEvidence(project,video,version){
  const prep=file('tools','video_review_prepare.py');
  if(!fs.existsSync(prep)) die('Missing tools/video_review_prepare.py from Review Agents add-on.');
  const dir=evidenceDir(project,version);
  if(fs.existsSync(path.join(dir,'metadata.json'))) {out(`Existing evidence: ${relative(dir)} (not overwritten)`);return dir;}
  fs.mkdirSync(dir,{recursive:true});
  const args=[prep,video,'--out',dir];
  const timing=scriptOrDemo(project,'timing.json'); if(timing) args.push('--timing',timing);
  const overlays=scriptOrDemo(project,'overlays.json'); if(overlays) args.push('--overlays',overlays);
  out(run('python3',args));
  return dir;
}
function ensureTemplate(project,video,version){
  const dest=reviewPath(project,version);
  if(!fs.existsSync(dest)) {
    const src=file('reports','review-template.json');
    const template=fs.existsSync(src) ? readJson(src) : {};
    template.revision=version;template.videoFile=relative(video);
    template.actualMp4Reviewed=false;template.visualEvidenceInspected=false;
    template.humanApproval=false;
    template.scores=Object.fromEntries(Object.keys(policy?.weights||{}).map(k=>[k,null]));
    template.unverified=['Independent visual, audio, and story review not yet performed'];
    template.issues=[{severity:'BLOCKER',timecodeSec:null,description:'Pending independent review of actual media',evidence:null,recommendedFix:'Inspect evidence and provide a source-grounded review.'}];
    writeJson(dest,template);
  }
  return dest;
}
function reviewerWorkOrder(project,video,version,dir){
  const text=`# Video Review Work Order — ${project} / v${version}\n\n`+
   `Source MP4: \`${relative(video)}\`\nEvidence: \`${relative(dir)}\`\nReport to fill: \`${relative(reviewPath(project,version))}\`\n`+
   `Quality policy: \`qa-policy.json\`\n\n`+
   `Review the ACTUAL generated cue frames and contact sheet, audio diagnostic logs, storyboard, timed narration (if genuine), facts and license manifest. Use visual_reviewer, audio_reviewer, story_reviewer where available. NEVER claim to listen to audio if only logs/frames were inspected. Incomplete rights, identities, timing, spoken audio or evidence must remain unverified. Fill scores only where supportable. Do not set humanApproval=true; only the user can approve. Write the JSON report and run tools/qa_gate.py. Fix only verified and permitted issues.\n`;
  const p=path.join(projectReports(project),`review-work-order-v${version}.md`);
  if(!fs.existsSync(p)) writeText(p,text);
  return p;
}
function codexExec(prompt, writable=false){
  const bin=spawnSync('which',['codex'],{encoding:'utf8'});
  if(bin.status!==0) die('Codex CLI not installed. Use Codex Desktop chat and the generated review/fix work order, or install Codex CLI.');
  const args=['exec','--sandbox',writable?'workspace-write':'read-only',prompt];
  out(`Launching Codex CLI (${writable?'workspace-write':'read-only'})...`);
  run('codex',args,{stdio:'inherit',timeout:600000});
}
function runReview(project,video,version,allowAI=(flags.ai===true || flags.ai==='true')) {
  const evidence=prepareEvidence(project,video,version);
  const report=ensureTemplate(project,video,version);
  const order=reviewerWorkOrder(project,video,version,evidence);
  out(`REVIEW READY: ${relative(order)}\nREPORT: ${relative(report)}`);
  if(allowAI) codexExec(`Read ${relative(order)} and AGENTS.md. Inspect real evidence. Use configured independent reviewers if available. Create or update ${relative(report)} with grounded review values. Do not claim unobserved audio, facts or rights, do not approve on user's behalf. Use only local files; no paid APIs or network.`,true);
  return {report,evidence,order};
}
function qualityGate(project,version){
  const pathReview=reviewPath(project,version);
  if(!fs.existsSync(pathReview)) die(`Missing review report for v${version}`);
  if(!exists('tools','qa_gate.py')||!policy) die('qa_gate.py or qa-policy.json missing.');
  const r=spawnSync('python3',[file('tools','qa_gate.py'),'--review',pathReview,'--policy',file('qa-policy.json')],{cwd:root,encoding:'utf8'});
  if(r.error) die(r.error.message);
  let decision;try{decision=JSON.parse(r.stdout);}catch{die(`Invalid gate response: ${r.stderr||r.stdout}`);}
  const p=gatePath(project,version);
  fs.mkdirSync(path.dirname(p),{recursive:true});
  fs.writeFileSync(p,JSON.stringify({...decision,reviewFile:relative(pathReview)},null,2)+'\n');
  out(`GATE: ${decision.status} ${decision.overallScore??'unscored'} /100\nDETAILS: ${relative(p)}`);
  if(decision.blockers?.length) out('BLOCKERS: '+decision.blockers.join(' | '));
  return decision;
}
function makeFixOrder(project,version){
  const p=path.join(projectReports(project),`fix-work-order-v${version}.md`);
  const review=reviewPath(project,version);
  if(!fs.existsSync(review)) die(`No review report: ${relative(review)}`);
  const doc=`# Focused Fix — ${project} / v${version}\n\nReview: \`${relative(review)}\`\nGate: \`${relative(gatePath(project,version))}\`\nVideo: \`${relative(latestVideo(project))}\`\n\nOnly fix verified actionable issues. Do not replace approved scripts/people/assets, invent media or rights, mark unverified evidence verified, or use paid APIs. Preserve previous MP4. Check the existing AGENTS.md, JSON schema, Remotion components and review policy. After changes, render a NEW version and independently review it. If no confirmed actionable issues, stop and report missing inputs.\n`;
  if(!fs.existsSync(p)) writeText(p,doc);
  return p;
}
function fix(project,version,allowAI=(flags.ai===true || flags.ai==='true')){
  const gate=qualityGate(project,version);
  const order=makeFixOrder(project,version);
  if(gate.status!=='IMPROVE') {out(`NO AUTOMATIC FIX: ${gate.status}. Work order: ${relative(order)}`);return false;}
  out(`FIX ORDER: ${relative(order)}`);
  if(!allowAI) {out('Codex Desktop: read this fix work order; resolve verified issues, then run video:render. Use --ai only if Codex CLI is installed and approved.');return false;}
  codexExec(`Read ${relative(order)} and AGENTS.md. As video_fixer, make only minimal repairable code/timing/visual fixes supported by the review. Run tests. NEVER change approved assets/scripts or permissions and do not render, do not fabricate observations. Report changed files.`,true);
  return true;
}
function status(project){
  const vids=listVideos(project);
  const dirs=['AGENTS.md','.codex/agents','schemas','data/demo','tools/video_review_prepare.py','tools/qa_gate.py','qa-policy.json','node_modules/.bin/remotion','public/narration'];
  out(`VIDEO PROFIT STUDIO — ${project}\nRoot: ${root}\n`);
  for(const name of dirs) out(`${exists(...name.split('/'))?'OK':'MISSING'}  ${name}`);
  out(`Videos: ${vids.length}; latest: ${vids.length?relative(vids[0]):'none'}`);
  if(vids.length){const v=versionFrom(vids[0]);const rp=reviewPath(project,v);if(fs.existsSync(rp)){const review=readJson(rp);out(`Latest review: ${relative(rp)} | actualMp4Reviewed=${review.actualMp4Reviewed===true?'true':'not confirmed'}`);}else out('Latest review: none'); const g=gatePath(project,v);if(fs.existsSync(g))out('Latest gate: '+readJson(g).status);}
  out(`Codex CLI: ${spawnSync('which',['codex'],{encoding:'utf8'}).status===0?'available':'not detected'} (Desktop chat can still be used)`);
}
function help(){
  out(`Video Profit CLI (from the project root)\n\n`+
    `npm run video:create -- --topic "The Rise and Fall of Nokia" --project nokia --duration 60\n`+
    `npm run video:render -- --project nokia\n`+
    `npm run video:review -- --project nokia [--ai]\n`+
    `npm run video:fix -- --project nokia [--ai]\n`+
    `npm run video:improve -- --project nokia [--ai]\n`+
    `npm run video:status -- --project nokia\n\n`+
    `--ai uses Codex CLI (optional; may consume plan quota). Without it, review prepares real evidence and manual Codex Desktop work orders; fix is conservative. Max 3 revisions per qa-policy. No publishing; no fake score; no API keys.`);
}
function improve(project){
  let video=latestVideo(project);
  const max=Math.min(3,Number(policy?.maxRevisions??cfg.maxIterations??3));
  if(flags.ai!==true && flags.ai!=='true') {
    runReview(project,video,versionFrom(video),false);
    out('STOP: technical evidence prepared. AI review/fix requires --ai and Codex CLI, or run work order in Codex Desktop.');return;
  }
  for(let i=0;i<=max;i++) {
    const v=versionFrom(video);
    runReview(project,video,v,true);
    const gate=qualityGate(project,v);
    if(['PASS','READY_FOR_HUMAN_REVIEW'].includes(gate.status)) {out(`STOP: ${gate.status}; never publish without explicit human approval.`);return;}
    if(gate.status!=='IMPROVE'){out(`STOP: ${gate.status}; missing inputs or nonrepairable issues need user attention.`);return;}
    if(i===max){out('STOP: maximum repair iterations reached.');return;}
    const changed=fix(project,v,true);if(!changed)return;
    video=render(project).video;
  }
}
try {
  if(cmd==='create') create();
  else if(cmd==='render') render(id());
  else if(cmd==='review'){const p=id(),v=latestVideo(p);runReview(p,v,versionFrom(v));}
  else if(cmd==='fix'){const p=id(),v=latestVideo(p);fix(p,versionFrom(v));}
  else if(cmd==='improve') improve(id());
  else if(cmd==='status') status(id());
  else if(cmd==='help'||cmd==='--help'||cmd==='-h')help();
  else die(`Unknown command: ${cmd}. Run video:status or video:help.`);
}catch(e){err('ERROR:',e.message);process.exitCode=e.exitCode||1;}
