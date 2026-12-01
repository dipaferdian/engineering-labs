import React from 'react';
import {Composition, registerRoot} from 'remotion';
import project from '../data/demo/storyboard.json?hook-project';
import {DocumentaryHookComposition} from './DocumentaryHookComposition.jsx';
import {buildTimeline} from './timeline.js';

let error = project.error;
let timeline;
if (!error) {
  try {
    timeline = buildTimeline(project.data);
  } catch (failure) {
    error = failure.message;
  }
}

function Root() {
  return (
    <Composition
      id="DocumentaryHookComposition"
      component={DocumentaryHookComposition}
      width={timeline?.width ?? 1920}
      height={timeline?.height ?? 1080}
      fps={timeline?.fps ?? 30}
      durationInFrames={timeline?.durationInFrames ?? 750}
      defaultProps={{timeline: timeline ?? null, timing: project.data?.timing ?? null, error}}
    />
  );
}

registerRoot(Root);
