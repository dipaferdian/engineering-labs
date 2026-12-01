export const toFrame = (seconds, fps) => Math.round(seconds * fps);

const normalize = (token) => token.toLowerCase().replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, '');

export function findTrigger(words, segmentId, phrase) {
  const segment = words.filter((word) => word.segmentId === segmentId);
  const terms = phrase.trim().split(/\s+/).map(normalize);
  return segment.find((_, index) => terms.every((term, offset) =>
    segment[index + offset] && term === normalize(segment[index + offset].token)));
}

export function buildTimeline({storyboard, timing, overlays, people, clips, media = {}}) {
  const {fps, width, height, durationSec} = storyboard;
  const peopleById = new Map(people?.people.map((person) => [person.id, person]));
  const clipsById = new Map(clips?.clips.map((clip) => [clip.id, clip]));
  const durationInFrames = toFrame(durationSec, fps);
  let nextFrame = 0;
  const shots = storyboard.shots.map((shot) => {
    const start = toFrame(shot.startSec, fps);
    const end = toFrame(shot.endSec, fps);
    if (start !== nextFrame || end <= start || end > durationInFrames) {
      throw new Error(`Shot ${shot.id}: invalid frame span ${start}–${end} (expected start ${nextFrame}).`);
    }
    nextFrame = end;
    const visibleObjects = shot.visibleObjects.map((object) => ({
      ...object, person: peopleById.get(object.personId) ?? null,
    }));
    const cues = overlays.cues.filter((cue) => cue.shotId === shot.id).map((cue) => {
      const word = findTrigger(timing.words, cue.segmentId, cue.triggerPhrase);
      if (!word) throw new Error(`Cue ${cue.id}: trigger phrase ${cue.triggerPhrase} has no word timing.`);
      const from = toFrame(word.startSec, fps);
      const until = toFrame(cue.endSec, fps);
      if (from < start || until > end || until <= from) {
        throw new Error(`Cue ${cue.id}: matched word start or end falls outside its usable shot frames.`);
      }
      const target = visibleObjects.find((object) => object.id === cue.targetObjectId) ?? null;
      if (!target && (cue.targetObjectId !== null || ['callout', 'highlight'].includes(cue.type))) {
        throw new Error(`Cue ${cue.id}: target ${cue.targetObjectId} is missing from shot ${shot.id}.`);
      }
      return {...cue, from, until, target};
    });
    const presentation = shot.personPresentation;
    const subject = visibleObjects.find((object) => object.id === presentation?.objectId);
    const third = presentation?.lowerThird;
    const lowerThird = third && {
      from: toFrame(third.startSec, fps) - start,
      until: toFrame(third.endSec, fps) - start,
      name: subject.person.name,
      details: [subject.person.roles[third.roleIndex]?.title,
        subject.person.roles[third.roleIndex]?.organization, third.event].filter(Boolean),
    };
    const clip = clipsById.get(shot.clipId);
    if (shot.clipId && !clip) throw new Error(`Shot ${shot.id}: clip ${shot.clipId} is missing.`);
    const trimBefore = toFrame(clip?.sourceInSec ?? 0, fps);
    const quote = clip?.clipMode === 'quoted' ? clip.quote : null;
    const subtitles = quote
      ? (quote.subtitles ?? [{startSec: clip.sourceInSec, endSec: clip.sourceOutSec, text: quote.text}])
        .map((cue) => ({
          text: cue.text, from: toFrame(cue.startSec, fps) - trimBefore,
          until: toFrame(cue.endSec, fps) - trimBefore,
        }))
      : [];
    return {
      ...shot, start, end, cues, visibleObjects, dimensions: media[shot.assetPath] ?? null,
      face: presentation?.followFace ? subject : null, lowerThird, trimBefore,
      quoted: Boolean(quote), subtitles,
    };
  });
  if (nextFrame !== durationInFrames) throw new Error(`Shots must cover all ${durationInFrames} frames.`);
  const quoteWindows = shots.filter((shot) => shot.quoted).map(({start, end}) => ({start, end}));
  return {shots, fps, width, height, durationInFrames, quoteWindows};
}

export function narrationVolume(frame, quoteWindows) {
  return quoteWindows.some(({start, end}) => start <= frame && frame < end) ? 0 : 1;
}

export function mediaRect(move, progress, width, height) {
  const ratio = Math.max(0, Math.min(1, progress));
  const smooth = ratio * ratio * (3 - 2 * ratio);
  let scale = 1;
  let offsetX = 0;
  switch (move) {
    case 'slow-zoom-in':
      scale += 0.055 * smooth;
      break;
    case 'slow-zoom-out':
      scale += 0.055 * (1 - smooth);
      break;
    case 'pan-left':
    case 'pan-right':
      scale = 1.08;
      offsetX = width * 0.026 * (2 * smooth - 1) * (move === 'pan-left' ? -1 : 1);
      break;
  }
  return {
    left: (width - width * scale) / 2 + offsetX,
    top: (height - height * scale) / 2,
    width: width * scale,
    height: height * scale,
  };
}

export function trackedBox(object, seconds) {
  const tracks = object.bboxKeyframes ?? [];
  const upper = tracks.findIndex((keyframe) => keyframe.atSec > seconds);
  if (tracks.length === 0) return object.bbox;
  if (upper === 0) return tracks[0].bbox;
  if (upper === -1) return tracks.at(-1).bbox;
  const before = tracks[upper - 1];
  const after = tracks[upper];
  const ratio = (seconds - before.atSec) / (after.atSec - before.atSec);
  return Object.fromEntries(['x', 'y', 'w', 'h'].map((key) =>
    [key, before.bbox[key] + ratio * (after.bbox[key] - before.bbox[key])]));
}

export function projectBox(box, media) {
  return {
    x: media.left + box.x * media.width,
    y: media.top + box.y * media.height,
    w: box.w * media.width,
    h: box.h * media.height,
  };
}

export function coverMediaRect(view, dimensions, face) {
  if (!dimensions) return view;
  const scale = Math.max(view.width / dimensions.width, view.height / dimensions.height);
  const width = dimensions.width * scale;
  const height = dimensions.height * scale;
  const centerX = face ? face.x + face.w / 2 : 0.5;
  const centerY = face ? face.y + face.h / 2 : 0.5;
  return {
    left: view.left + Math.max(view.width - width, Math.min(0, view.width / 2 - centerX * width)),
    top: view.top + Math.max(view.height - height, Math.min(0, view.height / 2 - centerY * height)),
    width, height,
  };
}

export function mediaNeedingReview(shots) {
  return shots.filter(({assetLicense}) => assetLicense.permission === 'needs-review' || assetLicense.type === 'unknown');
}
