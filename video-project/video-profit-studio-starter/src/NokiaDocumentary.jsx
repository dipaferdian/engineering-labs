import React from 'react';
import {Audio, Video} from '@remotion/media';
import {AbsoluteFill, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {DocumentaryHookComposition} from './DocumentaryHookComposition.jsx';
import {mediaRect, narrationVolume, projectBox, trackedBox} from './timeline.js';
import direction from '../projects/nokia/art-direction.json';

const ink = '#101d26';
const ivory = '#f5f1e5';
const gold = '#e8af58';
const muted = '#a6b5bc';
const font = 'Lato, Arial, sans-serif';
const serif = '"Bitstream Charter", Georgia, serif';
const mono = '"DejaVu Sans Mono", monospace';
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const ease = (v) => 1 - (1 - clamp(v, 0, 1)) ** 3;

const labelStyle = {fontFamily: mono, fontSize: 25, letterSpacing: 2.5, textTransform: 'uppercase'};
const absolute = (left, top, width, height) => ({position: 'absolute', left, top, width, height});

function photoGeometry(shot, asset, scene, progress) {
  const [x, y, w, h] = scene.aperture;
  const ratio = scene.fit === 'contain' ? Math.min(w / asset.width, h / asset.height) : Math.max(w / asset.width, h / asset.height);
  const width = asset.width * ratio;
  const height = asset.height * ratio;
  const motion = mediaRect(shot.cameraMove, progress, width, height);
  const [fx, fy] = scene.focus ?? [0.5, 0.5];
  return {
    left: x + (w - width) * fx + motion.left,
    top: y + (h - height) * fy + motion.top,
    width: motion.width,
    height: motion.height,
  };
}

function ArchiveImage({shot, scene, asset, media}) {
  const [x, y, w, h] = scene.aperture;
  const imageStyle = {...media, left: media.left - x, top: media.top - y, position: 'absolute', objectFit: 'fill'};
  const source = staticFile(shot.assetPath);
  const matte = scene.matte ?? '#0b141c';
  return <>
    <div style={{...absolute(x, y, w, h), overflow: 'hidden', background: matte}}>
      {shot.assetKind === 'video'
        ? <Video src={source} style={imageStyle} muted={!shot.quoted} trimBefore={shot.trimBefore} trimAfter={shot.trimBefore + shot.end - shot.start}/>
        : <Img src={source} style={imageStyle}/>}
    </div>
    <div style={{...absolute(x, y + h + 15, w, 65), fontFamily: font, color: muted, lineHeight: 1.25}}>
      <div style={{fontSize: 24, fontWeight: 700, color: ivory}}>{scene.caption}</div>
      <div style={{fontSize: 19, marginTop: 3}}>{asset.creator} · {asset.license}{scene.cropCredit === false ? '' : ' · Reframed'}</div>
    </div>
  </>;
}

function EditorialCue({cue, media, shot, tone}) {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const opening = ease(frame / Math.max(1, cue.animationIn.durationFrames));
  const closing = clamp((cue.until - cue.from - frame) / Math.max(1, cue.animationOut.durationFrames), 0, 1);
  const accent = tone === 'paper' ? '#8d4c08' : gold;
  const color = tone === 'paper' ? ink : ivory;
  const x = cue.labelPosition.x * width;
  const y = cue.labelPosition.y * height;
  const target = cue.target && projectBox(trackedBox(cue.target, (cue.from + frame) / fps), media);
  const valueStyle = {color, fontFamily: font, fontSize: 112, fontWeight: 800, lineHeight: 1, letterSpacing: -4};
  const words = cue.text.split('\n');
  const motionY = cue.animationIn.type === 'fade-up' ? (1 - opening) * 12 : 0;

  return <AbsoluteFill data-cue-id={cue.id} style={{opacity: (0.82 + opening * 0.18) * closing}}>
    {target && (cue.type === 'callout' || cue.type === 'highlight') && (() => {
      const tx = target.x + target.w / 2;
      const ty = target.y + target.h / 2;
      return <svg width={width} height={height} style={absolute(0, 0, width, height)}>
        {cue.type === 'highlight' ? <rect x={target.x} y={target.y} width={target.w} height={target.h} fill="none" stroke={accent} strokeWidth={4}/> :
          <g fill="none" strokeLinecap="round" strokeLinejoin="round">
            <path d={`M ${x + 2} ${y + 32} L ${x - 24} ${y + 32} L ${tx} ${ty}`} stroke={ink} strokeWidth="8"/>
            <path d={`M ${x + 2} ${y + 32} L ${x - 24} ${y + 32} L ${tx} ${ty}`} stroke={gold} strokeWidth="3"/>
            <circle cx={tx} cy={ty} r="10" stroke={ink} strokeWidth="7"/><circle cx={tx} cy={ty} r="10" stroke={gold} strokeWidth="3"/>
          </g>}
      </svg>;
    })()}
    <div style={{...absolute(x, y + motionY, Math.min(845, width - x - 85), 'auto')}}>
      {cue.type === 'counter' ? <>
        <div style={valueStyle}>{words[0]}</div>
        <div style={{fontFamily: font, fontSize: 34, marginTop: 10, color, lineHeight: 1.18}}>{words.slice(1).join(' ')}</div>
      </> : cue.type === 'callout' || cue.type === 'highlight' ? (
        <span style={{display: 'inline-block', background: ink, color: ivory, borderLeft: `4px solid ${gold}`, font: `700 31px ${font}`, padding: '13px 21px'}}>{cue.text}</span>
      ) : <div style={{font: `italic 50px/1.08 ${serif}`, color: accent, whiteSpace: 'pre-line'}}>{cue.text}</div>}
    </div>
  </AbsoluteFill>;
}

function Scene({shot, scene, asset, script}) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const progress = frame / Math.max(1, shot.end - shot.start - 1);
  const photo = photoGeometry(shot, asset, scene, progress);
  const [cx, cy, cw] = scene.copy;
  const paper = scene.tone === 'paper';
  const color = paper ? ink : ivory;
  const accent = paper ? '#874a0c' : gold;
  const enter = ease(frame / 16);
  const [topLine, ...rest] = scene.title;
  const source = script?.sources.find((item) => item.id === scene.source);

  return <AbsoluteFill style={{background: ink, fontFamily: font, overflow: 'hidden'}}>
    {paper && <div style={{...absolute(scene.panel[0], 0, scene.panel[1], 1080), background: '#f0ecdf'}}/>}
    <ArchiveImage shot={shot} scene={scene} asset={asset} media={photo}/>
    <div style={{...absolute(cx, cy, cw, 'auto'), color}}>
      <div style={{...labelStyle, color: accent, display: 'flex', alignItems: 'center', gap: 16}}><span style={{width: 42, height: 3, background: accent}}/>{scene.dateline}</div>
      <div style={{marginTop: 40, font: `400 ${scene.size ?? 98}px/0.99 ${serif}`, letterSpacing: -3.7, transform: `translateY(${(1 - enter) * 9}px)`, wordBreak: 'normal'}}>
        <div>{topLine}</div>
        {rest.map((line, i) => <div key={line} style={{fontStyle: scene.italic && i === rest.length - 1 ? 'italic' : 'normal'}}>{line}</div>)}
      </div>
      {scene.description && <div style={{marginTop: 28, maxWidth: cw - 15, font: `400 36px/1.24 ${font}`, color: paper ? '#344751' : '#c4cfd1'}}>{scene.description}</div>}
    </div>
    {source && <div style={{...absolute(cx, 949, cw, 65), borderTop: `1px solid ${paper ? '#b6b6a9' : '#46545a'}`, paddingTop: 13,
      font: `500 22px/1.3 ${font}`, color: paper ? '#46565d' : muted}}>
      Source · {scene.sourceCredit}
    </div>}
    {shot.cues.map((cue) => <Sequence key={cue.id} name={cue.text.replaceAll('\n',' ')} from={cue.from - shot.start}
      durationInFrames={cue.until - cue.from} premountFor={fps}>
      <EditorialCue cue={cue} shot={shot} media={photo} tone={scene.tone}/>
    </Sequence>)}
    {shot.lowerThird && <Sequence from={shot.lowerThird.from} durationInFrames={shot.lowerThird.until - shot.lowerThird.from} name={shot.lowerThird.name}>
      <div style={{...absolute(scene.aperture[0] + 26, scene.aperture[1] + scene.aperture[3] - 105, 'auto','auto'), color: ivory,
        borderLeft: `4px solid ${gold}`, background: ink, fontFamily: font, padding:'9px 18px'}}>
        <div style={{fontWeight: 800, fontSize: 30}}>{shot.lowerThird.name}</div>
        <div style={{fontSize: 23}}>{shot.lowerThird.details.join(' · ')}</div>
      </div>
    </Sequence>}
    {shot.subtitles.map((line) => <Sequence key={line.from} from={line.from} durationInFrames={line.until - line.from} name="Quote subtitle">
      <div style={{position:'absolute', textAlign:'center', bottom: 100, left:160, right:160}}>
        <span style={{background:ink,color:ivory,padding:'6px 16px',font:`600 40px ${font}`}}>{line.text}</span>
      </div>
    </Sequence>)}
  </AbsoluteFill>;
}

export function NokiaDocumentary({timeline, timing, error, assets, script, mixPath = 'projects/nokia/audio/mix.wav'}) {
  const {fps} = useVideoConfig();
  const byPath = new Map((assets?.assets ?? []).map((asset) => [asset.filePath, asset]));
  const missing = timeline?.shots.find((shot) => !byPath.has(shot.assetPath) || !direction[shot.id]);
  if (error || !timeline || missing) {
    return <DocumentaryHookComposition error={error || `Missing asset or art direction for ${missing?.id ?? 'Nokia timeline'}.`}/>;
  }
  return <AbsoluteFill style={{background:ink}}>
    {timeline.shots.map((shot) => <Sequence key={shot.id} from={shot.start} durationInFrames={shot.end - shot.start}
      name={shot.description} premountFor={fps}>
      <Scene shot={shot} scene={direction[shot.id]} asset={byPath.get(shot.assetPath)} script={script}/>
    </Sequence>)}
    {timing?.audioFile && <Audio src={staticFile(mixPath || timing.audioFile)} volume={(frame) => narrationVolume(frame, timeline.quoteWindows)} />}
  </AbsoluteFill>;
}
