# Video Profit Studio — Video Review & Self-Improvement Add-on (Codex Desktop / Ubuntu)

**This is a Codex configuration + evidence-collection + review-gate toolkit, not a finished video editor, automatic video understanding model, or cloud automation.** It extends the previously created 4-schema Video Profit Studio starter. It does not include real narration audio, licensed source footage, or a pre-rendered MP4.

## Install into your EXISTING project (don't replace your existing AGENTS.md)

1. Extract this add-on archive somewhere outside the project.
2. From the extracted root, copy `.codex/`, `tools/video_review_prepare.py`, `tools/qa_gate.py`, `qa-policy.json`, and `reports/review-template.json` into your **existing** `video-profit-studio-starter/` directory. Merge any existing `.codex/config.toml` rather than overwriting it.
3. Append the contents of `AGENTS_REVIEW_APPEND.md` to your existing `AGENTS.md` (do not erase the earlier instructions).
4. Restart/open the project in Codex Desktop to load project-scoped subagents.
5. Ensure `ffmpeg` and `ffprobe` exist, and test existing validator.

```bash
sudo apt update && sudo apt install -y ffmpeg
ffmpeg -version
ffprobe -version
python tools/validate.py
```

## What to request in Codex Desktop

Paste the prompt from `CODEX_PROMPT.md`. The parent Codex agent is the Quality Director; there are separate read-only visual, audio and storytelling reviewers plus a focused write-enabled fixer.

## After a real video render exists

First build the Remotion composition as instructed by your original `AGENTS.md` (the 4-schema starter does not ship the composition). When `output/hook-v0.mp4` exists:

```bash
python tools/video_review_prepare.py output/hook-v0.mp4 \
  --timing data/demo/timing.json \
  --overlays data/demo/overlays.json \
  --out reports/qa-evidence/v0

# The three independent Codex reviewers then visually inspect the evidence.
# The parent compiles a review JSON by replacing ALL placeholders with real findings.
python tools/qa_gate.py --review reports/review-v0.json --policy qa-policy.json
```

Output statuses: `BLOCKED` (missing evidence, license, voice, or revisions exhausted), `IMPROVE` (apply a focused fix, re-render, re-review), `READY_FOR_HUMAN_REVIEW` (quality gate passed, awaiting explicit user approval) or `PASS` (user approval confirmed). Non-passing statuses return exit code 2. `READY_FOR_HUMAN_REVIEW` returns 0 but is NOT publication authorization.

**Important:** The QA gate reads the independent reviewers' report; it does not see pixels or hear speech. An actual Codex agent (or human) must look at contact sheets/frames and listen to audio where supported. Screenshots alone cannot prove a fast transition looks natural or that voice sounds expressive. If audio listening is not possible in Codex, report limitations and require a human review instead of claiming success. Current Codex subagents can be asked to run in the app; project agents live in `.codex/agents/*.toml`.

## Review policy

- Proposed 85/100 weighted threshold is an initial **editorial target**, not measured YouTube retention or a validated business KPI.
- Three repair iterations maximum (revision 0 through revision 3). Stop early if quality decreases or fails to improve by one point.
- A final video needs *verified* narration timing, legally usable assets, factual checking and a real human approval. Do not substitute simulated audio data.
- Keep numbered MP4 renders. Never overwrite the prior working revision or publish automatically.
- No paid APIs required; Codex usage may still consume plan allowances/tokens, and rendering consumes computer resources.

## Suggested score weights

| Category | Weight |
|---|---:|
| Storytelling, hook, payoff | 25% |
| Voice-to-visual/object correspondence | 20% |
| Audio quality and real sync | 20% |
| Pacing/editing | 15% |
| Technical rendering quality | 10% |
| Facts and asset rights | 10% |

## Safety note

FFmpeg detectors can identify black frames, frozen frames, loudness/silence, and export metadata; **they cannot reliably judge storytelling or correct pointer targets on their own**. A thoughtful visual reviewer must inspect frames and dynamic cues. The plugin ecosystem is optional here: FFmpeg and Remotion run locally.
