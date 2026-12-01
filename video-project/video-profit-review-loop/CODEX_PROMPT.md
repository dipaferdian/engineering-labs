# Paste the following into Codex Desktop after installing the add-on

Implement and operate the Video Profit Studio Quality Improvement Loop in this existing repository.

Read AGENTS.md, AGENTS_REVIEW_APPEND.md if present, qa-policy.json, README.md, the existing data/demo JSON files and schemas.

First check whether DocumentaryHookComposition and a real numbered MP4 render already exist. If the composition has not yet been implemented, finish that implementation before attempting a review. Do not claim a video exists if it has not been rendered.

Use the project-scoped agents visual_reviewer, audio_reviewer, story_reviewer and video_fixer. Spawn the three read-only reviewers in parallel only AFTER a real MP4 has been rendered and its evidence generated. The parent thread acts as Quality Director.

Strict loop:
1. Validate input JSON and run tests.
2. Render `output/hook-v0.mp4` (or the next numbered revision) through Remotion.
3. Prepare objective evidence with `tools/video_review_prepare.py`.
4. Delegate three independent reviews of the actual MP4 evidence, wait for all results.
5. Merge findings with timestamps, evidence paths, priorities, and six weighted scores into `reports/review-vN.json`.
6. Run `tools/qa_gate.py` to decide BLOCKED / IMPROVE / READY_FOR_HUMAN_REVIEW / PASS.
7. If IMPROVE, delegate ONE scoped fix to video_fixer, then repeat from step 1 using a NEW output filename. Maximum three revisions, stop earlier for regressions or missing approvals.
8. If BLOCKED, report the exact missing input, including any narration/word-alignment/media-rights issues. Never fabricate QA evidence.
9. If READY_FOR_HUMAN_REVIEW, show the best video and findings to me and request final human review. Do NOT auto-publish.

Do not use paid APIs. Preserve backups and existing JSON schemas. Focus on cinematic storytelling, correct timing of labels/arrows to actual narrated object mentions, clear audio, factual grounding and understandable visuals. Respect current asset licenses.

If the project only contains illustrated word timings or no narration WAV, implement the pipeline and run the demo review of what exists, but report that synchronized narrated-video approval remains BLOCKED until real audio is available.
