import assert from 'node:assert/strict';
import {existsSync, readFileSync} from 'node:fs';
import test from 'node:test';
import {buildTimeline, coverMediaRect, findTrigger, mediaNeedingReview, mediaRect, narrationVolume, projectBox, toFrame, trackedBox} from './timeline.js';

const demo = Object.fromEntries(['script', 'timing', 'storyboard', 'overlays'].map((name) => [
  name, JSON.parse(readFileSync(new URL(`../tests/fixtures/illustrative-demo/${name}.json`, import.meta.url), 'utf8')),
]));

test('five shots cover the 750 output frames at the exact rounded edit points', () => {
  const {shots, durationInFrames, width, height, fps} = buildTimeline(demo);
  assert.deepEqual([width, height, fps, durationInFrames], [1920, 1080, 30, 750]);
  assert.deepEqual(shots.map(({start, end}) => [start, end]), [[0, 161], [161, 275], [275, 461], [461, 666], [666, 750]]);
  for (let frame = 0; frame < durationInFrames; frame++) {
    assert.equal(shots.filter(({start, end}) => start <= frame && frame < end).length, 1);
  }
});

test('all ten cues use their matched word onset and a half-open end', () => {
  const {shots} = buildTimeline(demo);
  const cues = shots.flatMap(({cues}) => cues);
  assert.equal(cues.length, 10);
  assert.deepEqual(cues.map(({from, until}) => [from, until]), [
    [30, 65], [54, 120], [127, 157], [167, 236], [302, 371],
    [358, 456], [468, 522], [517, 580], [575, 666], [674, 750],
  ]);
  for (const {start, end, cues} of shots) {
    for (const cue of cues) {
      assert.ok(cue.from >= start && cue.until <= end);
      assert.ok(Math.abs(cue.from - toFrame(cue.startSec, 30)) <= 1);
    }
  }
});

test('matching respects segment, apostrophes, decimal amounts and contiguous words', () => {
  const {words} = demo.timing;
  assert.equal(findTrigger(words, 'seg-crisis', "“Elon Musk's”").startSec, 1.013);
  assert.equal(findTrigger(words, 'seg-nasa', '1.6 BILLION,').startSec, 19.152);
  assert.equal(findTrigger(words, 'seg-crisis', '1.6 billion'), undefined);
  assert.equal(findTrigger(words, 'seg-nasa', 'NASA SpaceX'), undefined);
});

test('a configured offset within tolerance still uses the word onset', () => {
  const edited = structuredClone(demo);
  edited.overlays.cues[0].startSec += 1 / 30;
  assert.equal(buildTimeline(edited).shots[0].cues[0].from, 30);
});

test('object references resolve in the current shot, and mismatches fail', () => {
  for (const shot of buildTimeline(demo).shots) {
    for (const cue of shot.cues.filter((cue) => cue.targetObjectId)) {
      assert.ok(shot.visibleObjects.includes(cue.target));
    }
  }
  const edited = structuredClone(demo);
  edited.overlays.cues.find(({id}) => id === 'cue-spacex').targetObjectId = 'tesla-title';
  assert.throws(() => buildTimeline(edited), /tesla-title is missing from shot shot-spacex/);
});

test('motion and authored box keyframes project onto the same pixel rectangle as media', () => {
  const object = {bbox: {x: 0.1, y: 0.25, w: 0.25, h: 0.2}, bboxKeyframes: [
    {atSec: 2, bbox: {x: 0.125, y: 0.25, w: 0.25, h: 0.25}},
    {atSec: 4, bbox: {x: 0.375, y: 0.5, w: 0.25, h: 0.25}},
  ]};
  assert.deepEqual(trackedBox(object, 1), object.bboxKeyframes[0].bbox);
  assert.deepEqual(trackedBox(object, 3), {x: 0.25, y: 0.375, w: 0.25, h: 0.25});
  assert.deepEqual(trackedBox(object, 5), object.bboxKeyframes[1].bbox);
  const media = mediaRect('pan-right', 1, 1920, 1080);
  const result = projectBox(trackedBox(object, 3), media);
  assert.equal(result.x, media.left + media.width * 0.25);
  assert.equal(result.y, media.top + media.height * 0.375);
  assert.ok(media.left < 0 && media.left + media.width > 1920);
});

test('every demo SVG resolves relative to public and carries demo approval', () => {
  for (const {assetPath} of demo.storyboard.shots) {
    const file = new URL(`../public/${assetPath}`, import.meta.url);
    assert.ok(existsSync(file), assetPath);
    assert.match(readFileSync(file, 'utf8'), /<svg\b[^>]*\bviewBox="0 0 1920 1080"/);
  }
  assert.deepEqual(mediaNeedingReview(demo.storyboard.shots), []);
  const [shot] = structuredClone(demo.storyboard.shots);
  shot.assetLicense.type = 'unknown';
  assert.deepEqual(mediaNeedingReview([shot]), [shot]);
});

test('speaking clips resolve the speaker, trim and source-time subtitles without moving narration', () => {
  const data = structuredClone(demo);
  const [shot] = data.storyboard.shots.slice(-1);
  Object.assign(shot, {
    assetKind: 'video', assetPath: 'clips/test.mp4', clipId: 'clip-test',
    personPresentation: {objectId: 'test-face', followFace: true, lowerThird: {
      startSec: 22.2, endSec: 23.2, roleIndex: 0, event: 'Fixture',
    }},
    visibleObjects: [{id: 'test-face', personId: 'person-test', bbox: {x: 0.25, y: 0.25, w: 0.1, h: 0.1}}],
  });
  data.people = {people: [{id: 'person-test', name: 'Test Subject', roles: [{title: 'Role', organization: 'Group'}]}]};
  const clip = {id: 'clip-test', sourceInSec: 1, sourceOutSec: 3.8, clipMode: 'quoted', quote: {
    text: 'First second',
    subtitles: [{text: 'First', startSec: 1, endSec: 1.5}, {text: 'second', startSec: 2, endSec: 3.8}],
  }};
  data.clips = {clips: [clip]};
  data.media = {'clips/test.mp4': {width: 320, height: 240}};
  const timeline = buildTimeline(data);
  const rendered = timeline.shots.at(-1);
  assert.equal(rendered.trimBefore, 30);
  assert.equal(rendered.face.person.name, 'Test Subject');
  assert.deepEqual(rendered.lowerThird, {from: 0, until: 30, name: 'Test Subject', details: ['Role', 'Group', 'Fixture']});
  assert.deepEqual(rendered.subtitles.map(({from, until}) => [from, until]), [[0, 15], [30, 84]]);
  assert.deepEqual(timeline.quoteWindows, [{start: 666, end: 750}]);
  assert.deepEqual([665, 666, 749, 750].map((frame) => narrationVolume(frame, timeline.quoteWindows)), [1, 0, 0, 1]);
  delete clip.quote.subtitles;
  assert.deepEqual(buildTimeline(data).shots.at(-1).subtitles, [{text: 'First second', from: 0, until: 84}]);
  clip.clipMode = 'visual-only';
  assert.equal(buildTimeline(data).shots.at(-1).quoted, false);
  assert.deepEqual(buildTimeline(data).quoteWindows, []);
});

test('cover crop follows authored faces and maps annotation coordinates to source pixels', () => {
  const view = mediaRect('static', 0, 1080, 1920);
  const face = {x: 0.70, y: 0.35, w: 0.1, h: 0.3};
  const rect = coverMediaRect(view, {width: 1920, height: 1080}, face);
  const projected = projectBox(face, rect);
  assert.ok(rect.left < 0 && rect.left + rect.width >= view.width);
  assert.ok(Math.abs(projected.x + projected.w / 2 - 540) < 0.01);
  assert.ok(Math.abs(projected.y + projected.h / 2 - 960) < 0.01);
});
