# Codex Instructions — Video Profit Studio Starter

Build a local-first, editable documentary hook system. The **data schemas and demo already exist** in this directory. Inspect and reuse them; do not silently replace data with ungrounded guesses.

## Immediate implementation task

Create a Remotion composition named `DocumentaryHookComposition` at 1920x1080 and 30 fps, duration 750 frames. Load and validate `data/demo/*.json` according to `schemas/*.schema.json`. Use the demo SVG placeholders in `public/placeholders/` for a working preview. Compose:

1. Shot sequences driven by `storyboard.json`.
2. Label/callout/highlight/kinetic text overlays driven by `overlays.json`.
3. Pointer endpoints derived from `targetObjectId` and the matching object's normalized bounding box in the **same shot**.
4. Word triggers matched to `timing.json`; do not fake the sync when real audio is absent.
5. An editor-friendly preview and local MP4 render using free tools only.

Prevent labels from clipping. Keep callouts restrained (usually 1–2 primary elements per shot). Ensure smooth transitions, intentional pacing, contrast and readable typography. Respect user editing of JSON data.

## Mandatory checks

- Run `python tools/validate.py`; fix errors, do not mask them.
- The demo timing is `illustrative-only`, `audioFile` is null. Never claim the demo is precisely synced to a real voice-over.
- If a cue references a missing object, fail QA or convert to unpointed kinetic text **with an explicit warning**.
- If you add camera transformations, map tracked bounding boxes correctly into view coordinates. Do not point to empty space.
- Preserve source citations for narrative claims; do not use fabricated historical footage.
- Never call paid APIs or install proprietary services without approval.
- For media with ambiguous licensing, stop before publish/export and request review.
- Include automated tests for shot boundaries, cue start/end, object visibility, SVG path resolution, and word matching.

## Acceptance criteria

1. Remotion Studio displays all five placeholder shots for exactly 25 seconds.
2. All ten cues appear on their configured word start frames within one-frame tolerance for the _illustrative_ timing data.
3. Incorrect target IDs or malformed JSON produce a visible validation error.
4. The sample can be rendered to MP4 locally once the Remotion composition code is built.
5. Remaining blockers for genuine narrated sync (recording + real alignment) are clearly identified.

Do not imply a finished cinematic documentary or real narration is included in this starter package.

# Add this section to the existing project-root AGENTS.md

## Mandatory Video Review & Repair Loop

For any requested video render, do NOT declare success when the MP4 merely exists or JSON schemas pass.

1. Run `python tools/validate.py` and the existing regression tests. If actual narration is missing, clearly mark final quality as BLOCKED.
2. Render a **numbered** MP4 (`output/hook-v0.mp4`, `hook-v1.mp4`, etc.) using the project's existing Remotion composition. Never overwrite a prior version. If the composition is not implemented, report that blocker; do not hallucinate a render.
3. Run `python tools/video_review_prepare.py output/hook-vN.mp4 --timing data/demo/timing.json --overlays data/demo/overlays.json --out reports/qa-evidence/vN` to create FFprobe/FFmpeg diagnostics and visual evidence.
4. Spawn **three independent, read-only subagents** (`visual_reviewer`, `audio_reviewer`, `story_reviewer`) in parallel. Ensure they explicitly inspect real frame/audio evidence; asking them to review only code is prohibited. Wait for all three reviews.
5. The parent Quality Director consolidates observations into `reports/review-vN.json` using `reports/review-template.json`. Only fill scores from verified evidence. Use `qa-policy.json` for weights and hard gates.
6. Run `python tools/qa_gate.py --review reports/review-vN.json --policy qa-policy.json` and interpret its PASS / IMPROVE / BLOCKED decision. Unavailable or unverified evidence must block PASS.
7. If IMPROVE, delegate a **single** focused repair to `video_fixer`, then rerun validation, rendering, evidence collection, and a FRESH independent review. Stop at 3 revisions total. Stop earlier if score regresses or no fix is actionable.
8. If BLOCKED, stop and report precisely what is missing, for example narration audio, factual sourcing, licensed assets or human approval. Do not fabricate evidence to make the score pass.
9. Human review is a distinct publication gate. Even a technically passing render must remain `PENDING_HUMAN_APPROVAL` until the user genuinely approves it. Never auto-upload to YouTube.

### Editorial standards

- All visible pointers must land on objects, not empty space. Sample the start, middle, end of moving cues.
- Callout onset must match the _real_ spoken word onset within one frame wherever alignment has been verified. The initial starter's illustrative timestamps do **not** qualify.
- Storytelling matters more than generic cinematic effects. Verify script-to-scene relevance and real narrative payoff.
- Minimize noise, clipping, speech masking and legibility problems. Do not assume loudness normalization guarantees clear dialogue.
- Review factual correctness, original footage vs dramatization, and licensing separately from image sharpness.
- Prefer small fixes and transparent issue logs. Do not endlessly optimize a subjective score.
- `qa-policy.json` thresholds are initial local editorial targets, not proof of YouTube retention or business success.

### Custom 1

Extend the existing Video Profit Studio project with a new module called "Custom Storytelling & Asset Director".

Goal:
Allow users to create cinematic documentary videos about any topic using custom scripts, uploaded images, videos, and personalized storytelling styles.

Requirements:

1. Add a project creation interface with:
   - Topic and working title
   - Target audience
   - Language
   - Desired video duration
   - Storytelling style
   - Hook structure
   - Custom narration script

2. Support storytelling presets:
   - High-Stakes Documentary
   - Mystery Documentary
   - Rise and Fall
   - Investigative Documentary
   - Historical Documentary
   - Educational Explainer
   - Fully Custom

3. Allow users to upload images, video clips, narration audio, sound effects, and background music.

4. Implement an asset library where each uploaded asset can be assigned to specific narration segments or storyboard shots.

5. Allow manual selection of objects within images using editable bounding boxes.

6. Support animated labels, arrows, highlights, and callouts synchronized with the narration.

7. Build visual effects using Remotion:
   - Cinematic zoom and pan
   - Smooth transitions
   - Kinetic typography
   - Highlight animations
   - Optional parallax effects

8. Automatically generate a storyboard draft from the selected narrative structure and available assets, but never invent historical facts or missing evidence.

9. Implement editable timeline controls for shot duration, asset selection, object coordinates, text overlays, animations, and audio mixing.

10. Integrate with the existing review agents:

- Visual Reviewer
- Audio Reviewer
- Story Reviewer
- Video Fixer

11. Allow the review agents to suggest corrections without overwriting approved scripts or custom images.

12. Support multiple independent video projects without mixing assets or configuration.

13. Keep the existing JSON schemas compatible where possible. Use schema migrations if changes are necessary.

14. Use only free and locally available tools. Do not introduce paid APIs or unnecessary dependencies.

15. Build and test one custom-topic demonstration using placeholder media.

Do not stop at writing implementation plans. Implement the working feature, test the preview, and verify the video render.

## Reference-Inspired Visual Storytelling System

Use the publicly described production principles of kitabedah.id as a reference for developing original, high-quality visual explainers.

Do not copy proprietary code, paid skills, exact scripts, visual assets, or branded design elements.

### Production Requirements

1. Support user-selected topics and original storytelling.
2. Research and verify facts before producing visual explanations.
3. Support custom images, layered illustrations, and 3D assets.
4. Implement cutaway, exploded-view, and component-reveal animations.
5. Synchronize camera movements, labels, arrows, highlights, and sound effects to verified narration word timestamps.
6. Ensure the highlighted object corresponds to the object being discussed.
7. Support smooth camera tracking, zoom, and component animations.
8. Generate clear English narration with adjustable pacing.
9. Support both vertical 1080×1920 and horizontal 1920×1080 video.
10. Implement independent visual, audio, and storytelling reviews based on evidence extracted from the actual rendered MP4.
11. Allow the Video Fixer agent to address verified problems and render improved versions.
12. Preserve custom images, approved facts, and approved scripts.
13. Use Remotion and FFmpeg for rendering, with Blender or Three.js when genuine 3D animation is necessary.
14. Prioritize original visual storytelling, production efficiency, and professional video quality.

### Production Modes

- Cinematic Documentary
- Technical Explainer
- Product Cutaway Animation
- Historical Documentary
- Business Storytelling
- Fully Custom

The user must be able to select the production mode independently for each video project.

Do not require paid APIs without explicit approval.

## Professional Visual Asset Selection Policy

### Production Standard

Video Profit Studio must prioritize authentic, historically relevant, high-quality visual assets for documentary production.

The previous SVG placeholder illustrations are for technical testing only and must not be treated as production-ready assets.

### Asset Selection Rules

1. Prioritize authentic archival photographs and footage that depict the specific subject, product, company, location, event, and historical period discussed by the narrator.

2. Use the following priority order:
   - User-provided licensed images and footage
   - Verified historical archival media with appropriate usage rights
   - Licensed documentary photographs and stock footage
   - Custom-designed motion graphics based on verified information
   - AI-generated realistic reconstruction, only when explicitly approved

3. Never substitute simple SVG sketches, generic icons, logos, question marks, abstract backgrounds, or unrelated stock footage for actual documentary evidence.

4. Before using an asset, verify its source, subject relevance, date where applicable, resolution, and license.

5. Maintain an asset manifest containing:
   - File path
   - Source URL
   - Creator or rights holder
   - License and attribution requirements
   - Historical relevance
   - Intended storyboard shot
   - Approval status

6. Prefer high-resolution sources suitable for 1920x1080 rendering. Do not upscale low-quality images and claim that original details were restored.

7. Ensure that visual assets match the actual words, objects, actions, and events described in the narration.

8. Animate real photographs with subtle camera movement, framing, highlights, object pointers, and cinematic transitions using Remotion.

9. Do not fabricate documentary evidence or present reconstructed scenes as genuine archival footage.

10. If an appropriate licensed asset cannot be found, mark the shot as ASSET_REQUIRED and request editorial review. Do not silently insert generic placeholders into production renders.

### Mandatory Visual Review

The visual_reviewer agent must reject production renders containing:

- Unapproved placeholder illustrations
- Irrelevant images
- Incorrect historical objects
- Poorly framed or excessively blurred assets
- Unreadable graphics
- Incorrect object pointers
- Misleading visual representations

The video_fixer agent must address these issues by improving asset selection, editing, framing, or animation, then render a new version.

Do not approve final production solely because the Remotion render completes successfully.

## Person Object and Speaking Clip Rules

1. Treat important people as primary documentary objects, just like products, companies, machines, and events.

2. Support the use of:
   - archival photographs of people,
   - video clips of people speaking,
   - interview footage,
   - keynote presentations,
   - public appearances,
   - hearings,
   - speeches,
   - stage footage,
   - press clips,
     when they are relevant to the topic.

3. When the narrator mentions a person, prefer showing one of the following:
   - that person's archival photo,
   - a relevant real video clip of that person,
   - a related close-up visual,
   - or a clearly labeled approved placeholder only if no real media is available.

4. Speaking clips must be topically relevant. Do not insert unrelated talking-head footage just to increase motion.

5. Read `schemas/people.schema.json`, `schemas/clips.schema.json`, `data/demo/people.json`, and `data/demo/clips.json` where present. Keep those manifests separate from the storyboard and preserve the original four schemas and datasets. Link approved clips through a shot's optional `clipId` and visible people through an object's optional `personId`. Maintain a media manifest for each person clip including:
   - file path
   - source URL
   - license / usage rights
   - speaker identity
   - approximate recording date
   - event or context
   - topic relevance
   - whether original clip audio is used

6. Support two speaking clip modes:
   - visual-only clip: used as muted B-roll while narration continues
   - quoted clip: mix the person's original spoken audio for a short excerpt with a verified transcript

7. If quoted clip mode is used:
   - clearly define the start and end time
   - keep the quote short
   - include subtitles
   - verify the spoken content
   - do not misquote, take speech out of context, fabricate soundbites or interviews, or create misleading lip-sync

8. Support labels and lower-thirds for people, including:
   - full name
   - role or title
   - company or affiliation
   - year or event when relevant

9. Allow face-aware framing and cinematic cropping so the person's face remains clear and prominent.

10. Allow object annotation on people:

- name labels
- highlight boxes
- arrows
- quote cards
- timeline markers

11. Prefer using authentic footage of the actual person over generic stock clips.

12. If no appropriate licensed footage is available, mark the shot as PERSON_CLIP_REQUIRED and request editorial review instead of silently substituting unrelated footage. Keep unknown or unlicensed candidates in the clip manifest as `asset-required` with `mediaPath: null`. Check source, usage rights, identity, date, context, and quote integrity before approval. Production renders may use only approved clips.

13. The visual_reviewer must reject:

- wrong person footage
- low relevance speaking clips
- poor face framing
- misleading context
- unlicensed or unverified clips

14. The story_reviewer must verify that each speaking clip supports the narrative and does not confuse the timeline or factual meaning. The reviewers must check subtitles, narrator overlap, person and clip metadata, and the supporting source and rights evidence. Block final approval if identity or rights are uncertain.

15. The video_fixer must improve clip choice, clip timing, lower-thirds, subtitles, framing, and transitions when reviewers identify problems.

The review and repair loop must preserve user-approved assets and scripts unless the user approves a change.

## Video Production Guide

Before starting any new video production task,
read guide_vodeo_creation.md.

Follow its operational checklist for:

- Manual production requirements
- Storytelling brief
- Custom images and speaking clips
- Asset folder structure
- Production and review workflow

Verify which features are implemented before using them.
