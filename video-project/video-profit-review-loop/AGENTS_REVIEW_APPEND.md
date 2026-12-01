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
- Callout onset must match the *real* spoken word onset within one frame wherever alignment has been verified. The initial starter's illustrative timestamps do **not** qualify.
- Storytelling matters more than generic cinematic effects. Verify script-to-scene relevance and real narrative payoff.
- Minimize noise, clipping, speech masking and legibility problems. Do not assume loudness normalization guarantees clear dialogue.
- Review factual correctness, original footage vs dramatization, and licensing separately from image sharpness.
- Prefer small fixes and transparent issue logs. Do not endlessly optimize a subjective score.
- `qa-policy.json` thresholds are initial local editorial targets, not proof of YouTube retention or business success.
