import React from 'react';
import {Audio, Video} from '@remotion/media';
import {
  AbsoluteFill, Img, Sequence, cancelRender, getRemotionEnvironment,
  staticFile, useCurrentFrame, useVideoConfig,
} from 'remotion';
import {coverMediaRect, mediaNeedingReview, mediaRect, narrationVolume, projectBox, trackedBox} from './timeline.js';

const palette = {
  'clean-doc': {accent: '#92dcee', ink: '#081926'},
  'business-doc': {accent: '#f1c77f', ink: '#221809'},
  'dramatic-tech': {accent: '#9fe3be', ink: '#0a201c'},
};
const systemFont = 'Inter, Arial, sans-serif';
const displayFont = 'Georgia, serif';
const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const easeOut = (value) => 1 - (1 - value) ** 3;

function animation(animation, progress, exiting) {
  if (animation.type === 'none' || animation.durationFrames === 0) {
    return {opacity: 1, x: 0, y: 0, scale: 1};
  }
  const distance = (1 - progress) * (exiting ? -1 : 1);
  return {
    // A readable first frame makes the visible onset match the word onset.
    opacity: exiting ? progress : 0.72 + 0.28 * progress,
    x: animation.type === 'slide-left' ? distance * 24 : 0,
    y: animation.type === 'fade-up' ? distance * 14 : 0,
    scale: animation.type === 'pop' ? 0.92 + 0.08 * progress : 1,
  };
}

function CueOverlay({cue, media}) {
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  const duration = cue.until - cue.from;
  const entering = easeOut(clamp(frame / Math.max(1, cue.animationIn.durationFrames - 1), 0, 1));
  const remaining = clamp((duration - frame) / Math.max(1, cue.animationOut.durationFrames), 0, 1);
  const motionIn = animation(cue.animationIn, entering, false);
  const motionOut = animation(cue.animationOut, remaining, true);
  const {accent, ink} = palette[cue.style];
  const isCallout = cue.type === 'callout';
  const isHighlight = cue.type === 'highlight';
  const compact = isCallout || isHighlight || cue.type === 'lower-third';
  const unit = Math.min(width / 1920, height / 1080);
  const maxWidth = Math.min(width * 0.7, (compact ? 470 : 1030) * unit);
  const gutter = 72 * unit;
  const left = clamp(cue.labelPosition.x * width, gutter, width - gutter - maxWidth);
  const top = clamp(cue.labelPosition.y * height, gutter, height - gutter - (compact ? 115 : 190) * unit);
  const x = left + (motionIn.x + motionOut.x) * unit;
  const y = top + (motionIn.y + motionOut.y) * unit;
  const targetBox = cue.target && (isCallout || isHighlight)
    ? projectBox(trackedBox(cue.target, (cue.from + frame) / fps), media)
    : null;
  const originX = x + 26 * unit;
  const originY = y + 29 * unit;
  const targetX = targetBox && targetBox.x + targetBox.w / 2;
  const targetY = targetBox && targetBox.y + targetBox.h / 2;
  const connected = isCallout && targetBox && targetX >= 0 && targetX < width && targetY >= 0 && targetY < height;
  const textSize = (isHighlight ? 84 : compact ? 31 : cue.type === 'counter' ? 55 : 72) * unit;

  return (
    <AbsoluteFill style={{opacity: motionIn.opacity * motionOut.opacity}}>
      {targetBox && (
        <svg width={width} height={height} style={{position: 'absolute', inset: 0}} aria-hidden="true">
          {connected && (
            <g fill="none" strokeLinecap="round">
              <path d={`M ${originX} ${originY} L ${targetX} ${targetY}`} stroke="#08111f" strokeWidth={6 * unit} />
              <path d={`M ${originX} ${originY} L ${targetX} ${targetY}`} stroke={accent} strokeWidth={2.5 * unit} />
              <circle cx={targetX} cy={targetY} r={(10 + 4 * (1 - entering)) * unit} fill="#0b1624" stroke={accent} strokeWidth={2.5 * unit} />
              <circle cx={targetX} cy={targetY} r={3 * unit} fill={accent} />
            </g>
          )}
          {isHighlight && (
            <rect
              x={targetBox.x}
              y={targetBox.y}
              width={targetBox.w}
              height={targetBox.h}
              rx={36 * unit * media.width / width}
              fill={`${accent}13`}
              stroke={accent}
              strokeWidth={6 * unit}
            />
          )}
        </svg>
      )}
      <div
        data-cue-id={cue.id}
        style={{
          position: 'absolute', left: x, top: y, maxWidth, boxSizing: 'border-box',
          scale: motionIn.scale * motionOut.scale, transformOrigin: 'top left',
          background: isHighlight ? 'transparent' : compact ? '#091627f2' : '#081322ea',
          border: isHighlight ? 'none' : `${unit}px solid ${compact ? `${accent}70` : '#93afc13b'}`,
          borderLeft: isHighlight ? 'none' : `${(compact ? 5 : 6) * unit}px solid ${accent}`,
          boxShadow: isHighlight ? 'none' : '0 8px 28px #050a136e', borderRadius: 4 * unit,
          padding: isHighlight ? 0 : `${(compact ? 13 : 16) * unit}px ${(compact ? 22 : 28) * unit}px`,
          fontFamily: compact || cue.type === 'counter' ? systemFont : displayFont,
          fontSize: textSize, lineHeight: 1.05, fontWeight: 700,
          letterSpacing: (compact ? 1.6 : -0.6) * unit,
          color: compact ? accent : '#f3f6fa', overflowWrap: 'anywhere',
        }}
      >
        {cue.type === 'counter' && /^\d+\s/.test(cue.text) ? (
          <>
            <span style={{color: ink, background: accent, padding: `0 ${12 * unit}px`, marginRight: 14 * unit}}>
              {cue.text.match(/^\d+/)[0]}
            </span>
            {cue.text.replace(/^\d+\s+/, '')}
          </>
        ) : cue.text}
      </div>
    </AbsoluteFill>
  );
}

function Shot({shot, first, last}) {
  const frame = useCurrentFrame();
  const {width, height, fps} = useVideoConfig();
  const duration = shot.end - shot.start;
  const view = mediaRect(shot.cameraMove, frame / Math.max(1, duration - 1), width, height);
  const face = shot.face && trackedBox(shot.face, (shot.start + frame) / fps);
  const media = coverMediaRect(view, shot.dimensions, face);
  const edge = Math.min(5, Math.floor(duration / 2));
  const fadeIn = first ? 0 : clamp(1 - frame / Math.max(1, edge), 0, 1);
  const fadeOut = last ? 0 : clamp(1 - (duration - 1 - frame) / Math.max(1, edge), 0, 1);
  const mediaStyle = {...media, position: 'absolute'};
  const unit = Math.min(width / 1920, height / 1080);
  const third = shot.lowerThird;

  return (
    <AbsoluteFill style={{overflow: 'hidden', background: '#090f1c'}}>
      {shot.assetKind === 'video' ? (
        <Video
          src={staticFile(shot.assetPath)}
          style={mediaStyle}
          objectFit="fill"
          trimBefore={shot.trimBefore}
          trimAfter={shot.clipId ? shot.trimBefore + duration : undefined}
          muted={!shot.quoted}
          premountFor={fps}
        />
      ) : (
        <Img src={staticFile(shot.assetPath)} style={{...mediaStyle, objectFit: 'fill'}} />
      )}
      <AbsoluteFill style={{background: 'linear-gradient(0deg, #080f1b48, transparent 34%)'}} />
      <AbsoluteFill style={{backgroundColor: '#090f1c', opacity: 0.36 * Math.max(fadeIn, fadeOut)}} />
      {shot.cues.map((cue) => (
        <Sequence
          key={cue.id}
          name={cue.text}
          from={cue.from - shot.start}
          durationInFrames={cue.until - cue.from}
          premountFor={fps}
        >
          <CueOverlay cue={cue} media={media} />
        </Sequence>
      ))}
      {third && (
        <Sequence name={third.name} from={third.from} durationInFrames={third.until - third.from} premountFor={fps}>
          <div style={{
            position: 'absolute', left: '5%', bottom: shot.quoted ? '20%' : '9%', maxWidth: '58%',
            background: '#091627f5', borderLeft: `${5 * unit}px solid #92dcee`,
            color: '#f3f6fa', padding: `${14 * unit}px ${22 * unit}px`,
            fontFamily: systemFont, fontSize: 40 * unit, fontWeight: 700, overflowWrap: 'anywhere',
          }}>
            {third.name}
            {third.details.length > 0 && (
              <div style={{fontSize: 25 * unit, fontWeight: 500, marginTop: 5 * unit}}>
                {third.details.join(' · ')}
              </div>
            )}
          </div>
        </Sequence>
      )}
      {shot.subtitles.map((cue) => (
        <Sequence key={cue.from} name="Quote subtitle" from={cue.from} durationInFrames={cue.until - cue.from} premountFor={fps}>
          <div style={{position: 'absolute', left: '10%', right: '10%', bottom: '6%', textAlign: 'center'}}>
            <span style={{
              display: 'inline-block', background: '#08111ff5', color: '#fff',
              padding: `${8 * unit}px ${18 * unit}px`, font: `600 ${38 * unit}px ${systemFont}`,
              overflowWrap: 'anywhere',
            }}>{cue.text}</span>
          </div>
        </Sequence>
      ))}
    </AbsoluteFill>
  );
}

export function DocumentaryHookComposition({timeline, timing, error}) {
  const environment = getRemotionEnvironment();
  const {fps} = useVideoConfig();
  if (error) {
    if (environment.isRendering) cancelRender(new Error(error));
    return (
      <AbsoluteFill style={{padding: 90, background: '#101a29', color: '#ffe5d0', fontFamily: systemFont, overflow: 'auto'}}>
        <h1 style={{fontSize: 66, marginTop: 0}}>Project validation failed</h1>
        <pre style={{fontSize: 31, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere'}}>{error}</pre>
      </AbsoluteFill>
    );
  }
  const rights = mediaNeedingReview(timeline.shots);
  const rightsWarning = rights.length > 0 ? `Media rights review required for ${rights.map((shot) => shot.id).join(', ')}.` : null;
  if (rightsWarning && environment.isRendering) cancelRender(new Error(rightsWarning));
  const timingNotice = [
    timing.audioFile === null && (timeline.quoteWindows.length ? 'Narration missing' : 'Silent preview'),
    timing.alignmentStatus === 'illustrative-only' && 'Illustrative timing',
  ].filter(Boolean).join(' · ');

  return (
    <AbsoluteFill style={{background: '#090f1c'}}>
      {timeline.shots.map((shot, index) => (
        <Sequence key={shot.id} name={shot.id} from={shot.start} durationInFrames={shot.end - shot.start} premountFor={fps}>
          <Shot shot={shot} first={index === 0} last={index === timeline.shots.length - 1} />
        </Sequence>
      ))}
      {timing.audioFile && (
        <Audio src={staticFile(timing.audioFile)} volume={(frame) => narrationVolume(frame, timeline.quoteWindows)} />
      )}
      {environment.isStudio && (timingNotice || rightsWarning) && (
        <div style={{position: 'absolute', bottom: 24, right: 30, background: '#091624ee', color: '#dce6ee', padding: '10px 16px', borderRadius: 5, font: `22px ${systemFont}`}}>
          {[timingNotice, rightsWarning].filter(Boolean).join(' · ')}
        </div>
      )}
    </AbsoluteFill>
  );
}
