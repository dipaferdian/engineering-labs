# People & Speaking Clips

Video Profit Studio uses separate people and clip catalogs alongside the existing script, timing, storyboard, and overlays. The bundled clip candidate has status `ASSET_REQUIRED`. It has no video, source, verified interview date, or clearance. The original five-shot composition remains available in Studio.

## Validation and editing

Activate the existing Python environment, then run:

```bash
python tools/validate.py
python tools/validate_people_clips.py
python -m unittest discover -s tools -p 'test_*.py'
npm test
npm run studio
```

Use Node 22 or newer and local FFmpeg/FFprobe for active person media. Studio watches the six JSON inputs and shows validation errors on the canvas. The storyboard schema already includes the optional `clipId` and `personId` fields. Older projects with neither manifest and no references still validate.

Browse the catalog and open a staged edit in your terminal editor:

```bash
python tools/people_clips.py catalog
EDITOR=nano python tools/people_clips.py edit people clips storyboard
```

The editor validates the staged project before saving. Include `timing` or `overlays` when changing edit points affects narration gaps or existing annotations. Direct JSON edits also work. Review each authored box against the new media before reusing any overlay.

### Choose a clip

After confirming the speaker, context, date, source and specific usage rights, place the video under `public/clips/` and register it in `data/demo/clips.json`. Keep the path relative to `public/`. Use square-pixel media with rotation applied to the pixels. H.264 video and AAC audio in MP4 work with the local preview and renderer. Use the approved source and rights evidence URLs in the manifest. The schema and validator check the data and local streams. Reviewers verify that the evidence supports the actual asset and use.

Select an approved clip for an unannotated shot with the catalog IDs and an authored box:

```bash
python tools/people_clips.py select-clip SHOT_ID CLIP_ID --object-id SPEAKER_OBJECT_ID --bbox X Y W H
```

Use `edit storyboard overlays` for shots that already have objects or pointers. Set the shot's `clipId`, `assetKind: video`, asset path matching the chosen clip and cleared `assetLicense`. Add the speaking person's `personId` to a visible object in the same shot. If only a candidate exists, leave it in the catalog as `asset-required` with `mediaPath: null`. The validator reports `PERSON_CLIP_REQUIRED` if an unavailable candidate is assigned to a shot.

### Choose a photo and frame the person

For a local archival photo, use `assetKind: image`, the photo's public-relative path, a cleared `assetLicense` and a visible object with the person's ID. Add `personPresentation` for that object's ID. Its `photoSource` records `sourceUrl`, `rightsEvidenceUrl`, `credit`, `context` and optional `dateNote`. The person's catalog entry must be verified when it supplies the presentation.

Boxes use normalized source coordinates in `bbox`. Add `bboxKeyframes` with project-time `atSec` and a box at each authored point for moving subjects. Enable `personPresentation.followFace` to center the crop on the authored box as far as the source permits. The same crop applies to the media and pointer coordinates. Use `personPresentation.lowerThird` with project-time `startSec` and `endSec`, optional `roleIndex` into the person's `roles`, and optional `event`. Verify that the selected role fits the depicted date.

### Choose how the clip sounds

- **Visual-only.** Set `clipMode: visual-only`, `audioUsage: muted`, and `quote: null`. Narration continues where the timing file provides it. The shot can use part of the selected source interval.
- **Verified quote.** Set `clipMode: quoted`, `audioUsage: original-quote`, and the verified `quote.text`, transcript and context flags. Use `sourceInSec` and `sourceOutSec` matching project frame boundaries. The shot duration must equal the complete verified excerpt. Set aside an actual gap in narration where the quote plays so the renderer can mute the narration track over that interval without cutting any aligned spoken words.
- **Subtitles.** A short quote can use one caption for the entire excerpt. For word groups and pauses, add `quote.subtitles` entries with `text`, `startSec` and `endSec` measured in seconds from the start of the **source clip**. Cues must be chronological and non-overlapping, remain within the verified excerpt, and reproduce its words. Review actual caption timing and audible speech from the MP4.

## Review

Use the existing numbered render and review loop. Give `tools/video_review_prepare.py` the storyboard with `--storyboard` or pass its sibling overlays file. The tool writes `person_shots.json` with the rendered frame samples, manifest entries and required checks for each person shot. Pass the same storyboard to `tools/qa_gate.py --storyboard` when reviewing another project.

The consolidated report uses `personShotReviews` keyed by shot ID. Set `identity`, `relevanceAndContext`, `visualComposition`, and `usageRights` only when verified. Speaking clips also require `audioSynchronization`, and quotes require `subtitleAccuracy`. Each entry requires an `evidence` string with rendered timecodes and evidence references. Missing evidence blocks the gate. Human approval remains separate.

The example shot is a format reference with an intentionally unavailable media path. The bundled demo still needs an actual licensed photo or speaking clip, verified source and rights records, and recorded narration with real word alignment before production review.
