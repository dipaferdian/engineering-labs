## Person objects & speaking clips

For each video, read `schemas/people.schema.json`, `schemas/clips.schema.json`, `data/demo/people.json`, and `data/demo/clips.json` where present. Treat these manifests as separate from the current storyboard. Link approved clips using optional `clipId` and visible people using optional `personId`; do not replace the original four schemas or their datasets.

Never show an unapproved clip in a production render. An unknown clip or unlicensed media must remain `asset-required` with `mediaPath: null`. Check source, usage rights, person identity, recording date, speaking context, and quote integrity before approval. For speaking footage use either muted visual-only b-roll or an original-quote excerpt with verified transcript and audio mixing. Never fabricate soundbites, misleading lip-sync, or fake interview footage.

The review agents must check people and clip metadata, subtitles, face framing, narrator overlap, temporal/context accuracy, and source/rights evidence. If rights or identity is uncertain, block final approval. Do not overwrite user-approved assets or scripts without approval.
