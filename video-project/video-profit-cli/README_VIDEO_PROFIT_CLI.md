# Video Profit CLI — Codex Desktop / Ubuntu

**Version:** 1.0 · Add-on to the existing `video-profit-studio-starter` project · **Do not create another project**.

This package adds six `npm run video:*` commands. It **does not** contain a completed Remotion production engine, real narration recordings, licensed interviews, or a native AI reviewer. It operates on existing files and refuses to claim successful creative review without proof.

## 1. Install safely

From the existing project folder (check `pwd`):

```bash
# pwd should end with /video-profit-studio-starter
unzip -n ~/Downloads/Video-Profit-CLI-Addon.zip -d .
node install.mjs
npm run video:status
```

If your ZIP has been extracted elsewhere, copy `install.mjs`, `README_VIDEO_PROFIT_CLI.md`, and the entire hidden `.video-profit-cli/` folder into the root of `video-profit-studio-starter/`, then run `node install.mjs`.

`install.mjs` **preserves** existing package scripts and dependencies. If `package.json` exists and needs changes, it creates a dated backup under `.video-profit-cli/backups/`. It refuses to overwrite conflicting `video:*` scripts. It does not touch `AGENTS.md`, `.codex/`, `schemas/`, `data/demo`, `src/`, or media.

## 2. Commands

| Command | What it actually does |
|---|---|
| `npm run video:create -- --topic "The Rise and Fall of Nokia" --project nokia --duration 60` | Creates only the new project's brief, empty rights manifest, research document, and asset directories. No fake sources, no media. |
| `npm run video:render -- --project nokia` | Invokes the **existing locally installed** Remotion composition. Requires project-specific `remotion-props.json`, a working composition, and licensed assets. New numbered MP4, no overwrites. |
| `npm run video:review -- --project nokia` | Collects actual evidence from MP4 via your existing `video_review_prepare.py`; creates a **pending** review report and Codex Desktop work order. This is NOT an AI creative review by itself. |
| `npm run video:review -- --project nokia --ai` | Optionally invokes installed **Codex CLI** to attempt evidence-grounded review; requires Codex CLI and access; still not equal to independently watching/listening to every frame. Unverified criteria remain blocked. |
| `npm run video:fix -- --project nokia` | Runs QA gate on the existing independently filled review report, creates a fix work order; does not edit source code automatically. |
| `npm run video:fix -- --project nokia --ai` | Optionally invokes Codex CLI to edit *repairable* issues, if the gate returns `IMPROVE`. Does not use paid video APIs. |
| `npm run video:improve -- --project nokia` | Prepares review evidence and **stops** for an independent review. It does not pretend to run AI agents. |
| `npm run video:improve -- --project nokia --ai` | Optional bounded loop: review via Codex CLI → QA gate → if `IMPROVE`, fix → render new version → review. At most 3 repair iterations. Stops for incomplete evidence or required human approval. |
| `npm run video:status -- --project nokia` | Reports current tools, latest video, review report, gate state and Codex CLI availability. |

`--ai` is not a free video generator: Codex CLI access may consume your account's plan quota. It **does not call paid media APIs** itself.

Run `node .video-profit-cli/bin/video-profit.mjs help` for syntax.

## 3. Prerequisites and integration

- Ubuntu: `node`, `npm`, `python3`, `ffmpeg`, `ffprobe` installed.
- Existing Review Agents add-on must have `tools/video_review_prepare.py`, `tools/qa_gate.py`, `qa-policy.json` and `.codex/agents/*.toml`.
- For render: actual Remotion source code and locally installed package `@remotion/cli` in `node_modules`. A CLI is NOT a replacement for the composition.
- `.video-profit-cli.json` controls the composition ID, optional entry point and default Remotion props.
- **For custom topics**, `data/projects/<id>/remotion-props.json` is required so the renderer cannot silently reuse the Elon Musk demo. Implement your Remotion composition to read its props. CLI does not invent that composition.
- Create word-aligned `timing.json` from **real** narration to verify synchronised object callouts. Provide approved media and verifiable rights for final production.

Example of custom project Remotion input props (adapt to the existing composition's API):

```json
{
  "projectId": "nokia",
  "projectDataDir": "data/projects/nokia"
}
```

Codex must ensure the composition actually reads the props and project's storyboard; merely passing props does not prove that Nokia footage is rendered.

## 4. Output locations and deletion policy

```text
video-profit-studio-starter/
  .video-profit-cli/bin/video-profit.mjs    CORE CLI — keep
  .video-profit-cli.json                  CLI configuration — keep
  package.json                            npm commands — keep
  data/projects/<id>/brief.json           USER DATA — keep
  data/projects/<id>/research.md          SOURCE RESEARCH — keep
  data/projects/<id>/asset-manifest.json   LICENSES AND PROVENANCE — keep
  data/projects/<id>/remotion-props.json   RENDER INPUT — keep when present
  public/projects/<id>/                    LICENSED SOURCE MEDIA — keep
  output/<id>/hook-v0.mp4                  GENERATED VIDEO — keep until backup/approval
  output/<id>/hook-v1.mp4                  GENERATED VERSION — keep for rollback until approved
  reports/<id>/evidence-v0/               GENERATED EVIDENCE — may regenerate after saving review
  reports/<id>/review-v0.json             EDITORIAL HISTORY — keep
  reports/<id>/gate-v0.json               QA HISTORY — keep
  reports/<id>/review-work-order-v0.md    WORK ORDER — archive after task verified
  reports/<id>/fix-work-order-v0.md       WORK ORDER — archive after task verified
```

No command in this add-on automatically deletes media, user data, or old outputs.

## 5. Codex Desktop without Codex CLI

Use `npm run video:review -- --project nokia`, then open the **generated work order** (e.g. `reports/nokia/review-work-order-v0.md`) in your existing Codex Desktop project and say:

> Read this work order, AGENTS.md, the policy and extracted evidence. Assign independent visual, audio and story checks to the configured agents if available. Fill the pending `reports/nokia/review-v0.json` with truthful, evidence-based findings. Do not invent scores, confirm unverified rights, or approve on my behalf. Run the QA gate.

Once the reviewers have completed actual inspections, run `npm run video:fix -- --project nokia`. If the gate permits a fix, ask `video_fixer` in the Desktop chat to apply verified edits. Render a **new version** and review it again.

## 6. Production gates and honest limits

- `tools/video_review_prepare.py` extracts frame samples and ffprobe/ffmpeg diagnostics; it does not understand story or listen to a full narration.
- `tools/qa_gate.py` evaluates an independently completed review JSON. It cannot judge video quality on its own.
- A muted placeholder MP4 with no real voiceover cannot pass the final narration/alignment gates.
- Video sources must have verified rights; no fake permissions or source URLs.
- Final publishing ALWAYS requires human approval. The CLI never publishes.
- A high internal QA score is not a guarantee of YouTube retention or monetization.
- If a review is blocked or incomplete, the loop stops instead of fabricating a successful improvement.

## 7. Tests

From this extracted package, run:

```bash
node --test tests/*.test.mjs
```

These tests verify the CLI's create/status/error behavior on a simulated project; they **do not** verify your production Remotion composition or Codex agent activation on Ubuntu.

## Official references

- Codex non-interactive agent operations: https://developers.openai.com/codex/cli/reference
- Remotion rendering CLI: https://www.remotion.dev/docs/cli/render

