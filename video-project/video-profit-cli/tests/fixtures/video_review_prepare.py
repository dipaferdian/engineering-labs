#!/usr/bin/env python3
"""Generate objective media metadata + frames for human/Codex independent review.

Outputs screenshots/contact sheet, ffprobe metadata and FFmpeg diagnostic logs.
Only prepares evidence; it does NOT analyze visual semantics or automatically
judge narrative quality. Run separately for every numbered render.
"""
from __future__ import annotations
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path


def run(args, allow_fail=False):
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode and not allow_fail:
        raise RuntimeError(f"Command failed: {' '.join(str(x) for x in args)}\n{proc.stderr[-1000:]}")
    return proc


def extract_at(video: Path, t: float, dest: Path):
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", str(dest)])


def main():
    p = argparse.ArgumentParser(description="Collect evidence from an existing MP4 for Video Profit Studio reviewers")
    p.add_argument("video", type=Path)
    p.add_argument("--timing", type=Path)
    p.add_argument("--overlays", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    for binary in ("ffmpeg", "ffprobe"):
        if not shutil.which(binary):
            p.error(f"{binary} is not installed or is missing from PATH")
    if not args.video.is_file():
        p.error(f"Rendered MP4 not found: {args.video}. Render video in Remotion first.")
    args.out.mkdir(parents=True, exist_ok=True)

    meta = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(args.video)])
    data = json.loads(meta.stdout)
    streams = data.get("streams", [])
    vids = [s for s in streams if s.get("codec_type") == "video"]
    auds = [s for s in streams if s.get("codec_type") == "audio"]
    if not vids:
        raise RuntimeError("No video stream in the MP4")
    duration = float(data.get("format", {}).get("duration") or vids[0].get("duration") or 0)
    if duration <= 0:
        raise RuntimeError("Unknown video duration")
    metadata = {
        "videoPath": str(args.video),
        "durationSeconds": duration,
        "videoCodec": vids[0].get("codec_name"),
        "width": vids[0].get("width"),
        "height": vids[0].get("height"),
        "fps": vids[0].get("avg_frame_rate"),
        "audioPresent": bool(auds),
        "audioCodec": auds[0].get("codec_name") if auds else None,
        "note": "FFmpeg checks are heuristic warnings, not proof of high production quality. Human or multimodal review is required."
    }
    (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

    # 1 fps montage for the complete hook; custom cue frames below are better
    # evidence for transient pointer/callout timing.
    sheet = run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(args.video),
                  "-vf", "fps=1,scale=480:-1,tile=5x5:nb_frames=25:padding=4:margin=8:color=black",
                  "-frames:v", "1", str(args.out / "contact_sheet.jpg")], allow_fail=True)
    if sheet.returncode:
        (args.out / "contact_sheet_error.txt").write_text(sheet.stderr, encoding="utf-8")

    timestamps = {0, round(max(0, duration - 0.1), 3)}
    if args.overlays and args.overlays.exists():
        cues = json.loads(args.overlays.read_text(encoding="utf-8")).get("cues", [])
        for cue in cues:
            start = float(cue["startSec"])
            end = float(cue["endSec"])
            for t in (max(0, start - 0.05), start + 0.04, (start + end) / 2, max(start, end - 0.05)):
                if t < duration:
                    timestamps.add(round(t, 3))
    shots = []
    if args.timing and args.timing.exists():
        timing = json.loads(args.timing.read_text(encoding="utf-8"))
        metadata["timingAlignmentStatus"] = timing.get("alignmentStatus")
        metadata["narrationFile"] = timing.get("audioFile")
        (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    cue_dir = args.out / "cue_frames"
    cue_dir.mkdir(exist_ok=True)
    for idx, t in enumerate(sorted(timestamps)):
        path = cue_dir / f"f{idx:03d}_{t:.3f}s.png"
        extract_at(args.video, t, path)
        shots.append({"t": t, "path": str(path)})
    (args.out / "cue_frame_index.json").write_text(json.dumps(shots, indent=2) + "\n", encoding="utf-8")

    # Report filter observations: black/frozen frames can be intentional.
    # Do not treat them as automatic failures without editorial context.
    filters = ["blackdetect=d=0.4:pix_th=0.10", "freezedetect=n=-60dB:d=0.8"]
    vscan = run(["ffmpeg", "-hide_banner", "-i", str(args.video), "-vf", ",".join(filters),
                 "-an", "-f", "null", "-"], allow_fail=True)
    (args.out / "video_diagnostics.log").write_text(vscan.stderr, encoding="utf-8")
    if auds:
        ascan = run(["ffmpeg", "-hide_banner", "-i", str(args.video), "-vn", "-af", "volumedetect,silencedetect=noise=-35dB:d=0.6", "-f", "null", "-"], allow_fail=True)
        (args.out / "audio_diagnostics.log").write_text(ascan.stderr, encoding="utf-8")
    else:
        (args.out / "audio_diagnostics.log").write_text("NO AUDIO STREAM - voice synchronization cannot be approved.\n", encoding="utf-8")
    print(f"Evidence created: {args.out} ({len(shots)} cue/frame samples, audio_present={bool(auds)})")


if __name__ == "__main__":
    main()
