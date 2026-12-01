#!/usr/bin/env python3
"""Generate objective media metadata + frames for human/Codex independent review.

Outputs screenshots/contact sheet, ffprobe metadata and FFmpeg diagnostic logs.
Only prepares evidence; it does NOT analyze visual semantics or automatically
judge narrative quality. Run separately for every numbered render.
"""
from __future__ import annotations
import argparse
import json
import math
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

from person_shot_review import person_shots


def run(args, allow_fail=False):
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode and not allow_fail:
        raise RuntimeError(f"Command failed: {' '.join(str(x) for x in args)}\n{proc.stderr[-1000:]}")
    return proc


def extract_frames(video: Path, frames: list[int], directory: Path, fps: Fraction):
    select = '+'.join(f'eq(n\\,{frame})' for frame in frames)
    run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-threads', '2', '-i', str(video),
         '-filter_threads', '1', '-vf', f'select={select}', '-fps_mode', 'passthrough',
         '-threads:v', '1', '-start_number', '0', str(directory / '_sample%03d.png')])
    index = []
    for idx, frame in enumerate(frames):
        seconds = float(frame / fps)
        dest = directory / f'f{idx:03d}_{seconds:.3f}s.png'
        (directory / f'_sample{idx:03d}.png').replace(dest)
        index.append({'frame': frame, 't': round(seconds, 6), 'path': str(dest)})
    return index


def main():
    p = argparse.ArgumentParser(description="Collect evidence from an existing MP4 for Video Profit Studio reviewers")
    p.add_argument("video", type=Path)
    p.add_argument("--timing", type=Path)
    p.add_argument("--overlays", type=Path)
    p.add_argument("--storyboard", type=Path, help="Include frames around each shot boundary")
    p.add_argument("--clips", type=Path, help="Override the clip manifest beside the storyboard")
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
    fps = Fraction(vids[0]['avg_frame_rate'])
    frame_count = int(vids[0].get('nb_frames') or round(duration * fps))
    metadata = {
        "videoPath": str(args.video),
        "durationSeconds": duration,
        "videoCodec": vids[0].get("codec_name"),
        "width": vids[0].get("width"),
        "height": vids[0].get("height"),
        "fps": vids[0].get("avg_frame_rate"),
        "frameCount": frame_count,
        "audioPresent": bool(auds),
        "audioCodec": auds[0].get("codec_name") if auds else None,
        "note": "FFmpeg checks are heuristic warnings, not proof of high production quality. Human or multimodal review is required."
    }
    (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

    # 1 fps montage for the complete hook; custom cue frames below are better
    # evidence for transient pointer/callout timing.
    samples = max(1, math.ceil(duration))
    rows = math.ceil(samples / 5)
    sheet = run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-threads", "2", "-i", str(args.video),
                  "-filter_threads", "1", "-vf",
                  f"fps=1,scale=480:-1,tile=5x{rows}:nb_frames={samples}:padding=4:margin=8:color=black",
                  "-frames:v", "1", str(args.out / "contact_sheet.jpg")], allow_fail=True)
    if sheet.returncode:
        (args.out / "contact_sheet_error.txt").write_text(sheet.stderr, encoding="utf-8")

    frames = {0, frame_count - 1}
    cue_samples = {}
    if args.overlays and args.overlays.exists():
        cues = json.loads(args.overlays.read_text(encoding="utf-8")).get("cues", [])
        for cue in cues:
            start = math.floor(cue['startSec'] * fps + 0.5)
            end = math.floor(cue['endSec'] * fps + 0.5)
            samples = {'before': start - 1, 'onset': start, 'middle': (start + end) // 2,
                       'lastVisible': end - 1, 'firstAfter': end}
            cue_samples[cue['id']] = {label: frame for label, frame in samples.items() if 0 <= frame < frame_count}
            frames.update(cue_samples[cue['id']].values())
    storyboard_path = args.storyboard
    if storyboard_path is None and args.overlays:
        sibling = args.overlays.with_name('storyboard.json')
        if sibling.exists():
            storyboard_path = sibling
    person_samples = {}
    if storyboard_path:
        board = json.loads(storyboard_path.read_text(encoding='utf-8'))
        for shot in board['shots'][1:]:
            start = math.floor(shot['startSec'] * fps + 0.5)
            frames.update(frame for frame in (start - 1, start, start + 5) if 0 <= frame < frame_count)
        for shot, people, clip, quote, checks in person_shots(storyboard_path, args.clips):
            start = math.floor(shot['startSec'] * fps + 0.5)
            end = math.floor(shot['endSec'] * fps + 0.5)
            samples = {start - 1, start, (start + end) // 2, end - 1, end}
            for obj in shot['visibleObjects']:
                if obj.get('personId'):
                    samples.update(math.floor(keyframe['atSec'] * fps + 0.5)
                                   for keyframe in obj.get('bboxKeyframes', []))
            lower_third = shot.get('personPresentation', {}).get('lowerThird')
            if lower_third:
                for field in ('startSec', 'endSec'):
                    boundary = math.floor(lower_third[field] * fps + 0.5)
                    samples.update((boundary - 1, boundary))
            if quote:
                source_in = math.floor(clip['sourceInSec'] * fps + 0.5)
                for cue in quote.get('subtitles', []):
                    for field in ('startSec', 'endSec'):
                        boundary = start + math.floor(cue[field] * fps + 0.5) - source_in
                        samples.update((boundary - 1, boundary))
            samples = sorted(frame for frame in samples if 0 <= frame < frame_count)
            frames.update(samples)
            person_samples[shot['id']] = {
                'startSec': float(start / fps), 'endSec': float(end / fps), 'personIds': people,
                'assetPath': shot['assetPath'], 'clip': clip, 'presentation': shot.get('personPresentation'),
                'requiredChecks': checks, 'sampleFrames': samples,
            }
    if args.timing and args.timing.exists():
        timing = json.loads(args.timing.read_text(encoding="utf-8"))
        metadata["timingAlignmentStatus"] = timing.get("alignmentStatus")
        metadata["narrationFile"] = timing.get("audioFile")
        (args.out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    cue_dir = args.out / "cue_frames"
    cue_dir.mkdir(exist_ok=True)
    shots = extract_frames(args.video, sorted(frames), cue_dir, fps)
    by_frame = {sample['frame']: sample for sample in shots}
    (args.out / "cue_frame_index.json").write_text(json.dumps(shots, indent=2) + "\n", encoding="utf-8")
    cue_index = {cue_id: {name: by_frame[frame] for name, frame in samples.items()}
                 for cue_id, samples in cue_samples.items()}
    (args.out / 'cue_samples.json').write_text(json.dumps(cue_index, indent=2) + '\n', encoding='utf-8')

    if storyboard_path:
        for sample in person_samples.values():
            sample['sampleFrames'] = [by_frame[frame] for frame in sample['sampleFrames']]
        evidence = {'videoPath': str(args.video), 'shots': person_samples}
        (args.out / 'person_shots.json').write_text(json.dumps(evidence, indent=2) + '\n', encoding='utf-8')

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
