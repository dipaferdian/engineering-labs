# Paste into Codex Desktop — People & Speaking Clips integration

Read `README_PEOPLE_CLIPS.md` and `AGENTS_PEOPLE_APPEND.md`.

1. Keep the existing Video Profit Studio project; do not create a second project.
2. Run `tools/extend_storyboard_schema.py` and both validators, preserving existing JSON data and `AGENTS.md`.
3. Support `data/demo/people.json` and `data/demo/clips.json` using the new Draft 2020-12 schemas.
4. Implement a person/clip catalog, a clip selector, and an editor for role labels, quote in/out times, lower thirds and subtitles.
5. Implement `clipId` on storyboard shots and `personId` on visible objects, preserving old shots without those fields.
6. For approved video clips, use local media in `public/clips/` and media paths relative to `public/`. Do not download or add footage until provenance and rights are verified.
7. For visual-only, mute original clip audio and use narration. For quoted clips, pause/duck narration as editorially appropriate and retain only verified context-accurate quote audio.
8. Support editable object bounding boxes and keyframes for moving people. Never treat static face boxes as reliable tracking without verification.
9. Extend visual_reviewer, audio_reviewer and story_reviewer to check each person clip's identity, date/context, subtitle correctness and audio transition; instruct video_fixer to fix only verified and permitted issues.
10. Run tests and a preview if approved footage exists. If footage is missing, do not claim media review or a completed video; report ASSET_REQUIRED and test the code with safe test fixtures only.
11. Keep the pipeline local-first and do not use paid APIs.

Report changed files, tests, any missing clip sources, and whether a production render is blocked.
