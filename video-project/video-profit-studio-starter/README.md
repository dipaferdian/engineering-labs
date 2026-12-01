# Video Profit Studio — Documentary Hook Starter

A local-first Remotion Studio composition with editable JSON for a 25-second English documentary hook. The composition renders five schematic shots and ten annotated cues at 1920×1080, 30 fps, and 750 frames.

- Four independent JSON Schemas (Draft 2020-12): script, word timing, storyboard and overlay cues
- Four matching demo JSON data files for a **25-second English documentary hook**
- Five **original schematic SVG placeholder images** in `public/placeholders/`
- A validator that checks both JSON Schema **and** cross-file relationships (shot/target/word cue, assets, timing)
- Regression tests, numbered local MP4 rendering, and FFmpeg review evidence

The demo exports a silent visual preview. Replace the illustrative timestamps with timings aligned to a recorded English narration before assessing spoken synchronization. The included illustrations are approved for local demo use.

## Files

```text
schemas/
  script.schema.json
  timing.schema.json
  storyboard.schema.json
  overlays.schema.json
data/demo/
  script.json
  timing.json
  storyboard.json
  overlays.json
public/placeholders/
  01-space.svg .. 05-question.svg
tools/
  validate.py
  test_validator.py
  video_review_prepare.py
  qa_gate.py
src/
  index.jsx
  DocumentaryHookComposition.jsx
  timeline.js
output/
  hook-v0.mp4
  hook-v1.mp4
  hook-v2.mp4
reports/
  review-template.json
  review-v0.json
  review-v1.json
  review-v2.json
requirements.txt
AGENTS.md
README.md
```

## Local setup and validation

Use Node.js 22 or newer, npm, Python 3, and FFmpeg. If you use `nvm`, run `nvm use` in the project root to select Node 22. Remotion can use an installed Chrome browser or its local Chrome Headless Shell.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm ci
python tools/validate.py
python -m unittest discover -s tools -p 'test_*.py' -v
npm test
```

Validation passes with warnings about illustrative word timestamps and missing narration audio. Studio and the renderer use the same Python validator. They look for `.venv` first, then `python3`. Set `HOOK_PYTHON` to use a specific Python executable.

## Preview and render

See [People & Speaking Clips](README_PEOPLE_CLIPS.md) for the clip catalog, JSON editor, person framing, quote audio and per-shot review.

```bash
npm run studio
npm run render -- output/hook-v0.mp4
```

Open `DocumentaryHookComposition` in Studio. JSON changes are revalidated when saved. Malformed input and unresolved targets display validator diagnostics in the composition. A render with validation errors or media requiring rights review fails.

Pick the next unused revision number when a file already exists. To use Chrome already installed on Linux, append `--browser-executable=/usr/bin/google-chrome` to the render command. Add `--concurrency=4` to limit parallel rendering.

```bash
python tools/video_review_prepare.py output/hook-v0.mp4 \
  --timing data/demo/timing.json --overlays data/demo/overlays.json \
  --storyboard data/demo/storyboard.json --out reports/qa-evidence/v0
python tools/qa_gate.py --review reports/review-v0.json --policy qa-policy.json
```

`output/hook-v3.mp4` is the latest silent preview. The numbered reports and their FFmpeg evidence are in `reports/`. Narrated QA remains `BLOCKED` until a recording and verified word alignment are available.

## Edit the demo

Change the assets and shots in `data/demo/storyboard.json` and the text, placement and animation of cues in `data/demo/overlays.json`. Paths are relative to `public/`. Shot edits and cue ends are rounded to frames. Cue starts use the first matching word in the specified segment of `timing.json`, within the configured tolerance of `overlays.json`.

Boxes use normalized media coordinates (`x`, `y`, `w`, `h` in 0–1). The image and annotations share the same camera transform. For moving subjects, provide `bboxKeyframes` on the project timeline in chronological order. The renderer interpolates between them and holds the nearest box outside that range.

## Align an English narration recording on Ubuntu

1. Record the English text in `data/demo/script.json` and save it as `public/narration/hook.wav`. Use a PCM WAV and keep the complete recording, including any lead-in and tail, within the 25-second edit. The aligner resamples a copy to mono at 16 kHz. Remotion plays the original recording.
2. With the project virtual environment active, install the open-source decoder and generate a proposal. Decoding happens locally. [PocketSphinx alignment API](https://pocketsphinx.readthedocs.io/en/stable/pocketsphinx.html#pocketsphinx.Decoder.set_align_text)

   ```bash
   python -m pip install -r requirements-alignment.txt
   python tools/align_narration.py propose
   ```

3. Listen to the WAV against the label ranges in `reports/narration-labels.tsv`. Audacity can import this as a label track. Use the cue and shot timestamps in `reports/narration-alignment.json` to verify that each cue starts within one frame of the spoken mention. Check the entire read for missing, repeated, or extra words. A decoder constrained to the script can still place a word incorrectly. If you hear a mismatch, correct the recording or spoken forms and generate a new proposal.
4. Once the recording and cue onsets are verified, apply the proposal and rerun validation. The command checks the alignment again before updating `timing.json` and `overlays.json`. It records hashes of the WAV, script, and timing data so Studio can detect later changes.

   ```bash
   python tools/align_narration.py apply --verified
   python tools/validate.py
   npm run studio
   ```

5. Render to the next unused numbered MP4 and follow the independent video review in `AGENTS.md`. The QA gate requires evidence from the narrated render and separate human approval.

The aligner maps spoken forms such as “one point six” back to the original script token `1.6`. Default demo pronunciations include “two thousand eight” for `2008` and “space x” for `SpaceX`. If your reading differs, pass `--spoken-overrides PATH` to `propose` with a JSON object such as `{"2008":"twenty oh eight"}`. Keep the pronunciation keys lowercase.

Cue starts follow the first aligned word. Cue ends cover the full spoken phrase and retain the authored display duration where the shot allows. If a phrase does not fit its assigned shot, adjust the recording or edit. You can also run `propose --retime-shots` for the demo: it fits adjacent shot cuts between the aligned narration segments and keeps the total runtime. This option requires one script segment per image shot and excludes video, timed person layers, and tracked boxes.

## Data contracts

- `script.json`: narration, segments, semantic entity mentions and claim→source links.
- `timing.json`: exact *eventually* word-level timing and `alignmentStatus`. Null `audioFile` means no audio yet.
- `storyboard.json`: non-overlapping shot intervals, assets and visible object boxes.
- `overlays.json`: cue timeline and the target object. `triggerPhrase` starts at the matched word onset.

Each file uses `projectId` and `schemaVersion = 1.0.0`. Cross-file referential integrity is enforced by `tools/validate.py` (not possible with the four JSON Schemas by themselves). For production, the editor should reject corrupted state and display error details instead of hiding them.

### Safe visual fallback

If an object is mentioned but is not visible, **do not draw a misleading pointer**. Switch to `kinetic-text` without a target and flag the shot for editorial review. Never assume that a still-image bounding box tracks a moving object through pan/zoom.

### Historical basis and licensing

The narration is an **original condensed demo**, not a reenactment. NASA documentation records that Falcon 1 reached orbit on its fourth launch on September 28, 2008 after three previous unsuccessful attempts, and NASA announced the US$1.6B CRS contract on December 23, 2008. The difference between those dates is **86 days**. Tesla's investor filing says the 2008 economic downturn made operating funds difficult to raise; this is separate from the NASA contract.

The included SVG images are original generic placeholders for internal demonstrations. They are **not original NASA/SpaceX/Tesla archival photographs** and must not be portrayed as such. Actual footage, third-party logos and music require separate license evaluation. **Original placeholders are not professional documentary source footage.**

References used for the script (also recorded in `data/demo/script.json`):
- NASA historical report: https://www.nasa.gov/wp-content/uploads/2023/09/sp-2014-617-1.pdf
- NASA CRS contract context: https://www.nasa.gov/history/10-years-ago-the-first-operational-cygnus-cargo-mission-to-the-space-station/
- NASA 2008 contract value: https://sma.nasa.gov/LaunchVehicle/assets/spacex-falcon-9-data-sheet.pdf
- Tesla investor SEC filing: https://ir.tesla.com/_flysystem/s3/sec/000119312510188792/d10q-gen_0.pdf
- JSON Schema spec: https://json-schema.org/draft/2020-12/
- Remotion static assets: https://www.remotion.dev/docs/videos/

### Important

- Local rendering may still require **Remotion licensing** depending on the business/team size and deployment. Check current official licensing before commercialization.
- No API keys are included. Keep secrets out of source control.
