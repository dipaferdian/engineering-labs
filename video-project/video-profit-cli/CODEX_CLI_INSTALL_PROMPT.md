# One-time setup request for Codex Desktop

Read `AGENTS.md`, `BLUEPRINT_VIDEO_PROFIT_STUDIO.md` (if present), and `README_VIDEO_PROFIT_CLI.md`.

1. Check and run `node install.mjs` in the **existing** project directory. Do not create another project.
2. Preserve package.json dependencies, AGENTS.md, source assets, reviews and the existing Codex agent config.
3. Run `npm run video:status` and verify Node, FFmpeg, Python, Review Agents add-on and Remotion source code.
4. Connect `.video-profit-cli.json` to the actual composition ID and entry point; do not assume `DocumentaryHookComposition` exists until verified.
5. Adapt the existing Remotion composition to accept a per-project `remotion-props.json` and load assets/script/storyboard for that exact project, without fallback to unrelated demo assets.
6. Create a TEST project (not a final video), using `npm run video:create -- --topic "Test Documentary" --project cli-test`.
7. Verify the `create`, `status`, and safe refusal paths. Only test rendering if a working composition with proper media inputs exists.
8. Explain to the user how to run `video:review` with Codex Desktop work orders. `--ai` requires a separately available Codex CLI; do not claim the Desktop UI automatically runs CLI agents.
9. Do not fabricate quality scores, override review gates, spend money or publish videos.
10. Report actual commands executed and which steps are still incomplete.

For new production video:
`npm run video:create -- --topic "[TOPIC]" --project [slug] --duration 60`

Do not repeat this installation prompt every new chat after the CLI has been verified.
