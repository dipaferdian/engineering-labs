#!/usr/bin/env python3
"""Structural + semantic validation for Video Profit Studio demo data.

Requires `jsonschema`; intentionally uses no paid API and does not render media.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
    from jsonschema.exceptions import SchemaError
except ImportError:
    print('Missing jsonschema. Run: python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt', file=sys.stderr)
    sys.exit(2)

from narration import file_digest, inspect_wav, validate_recording
from validate_people_clips import to_frame, validate_manifest_documents

SCHEMAS = {
    'script': 'script.schema.json',
    'timing': 'timing.schema.json',
    'storyboard': 'storyboard.schema.json',
    'overlays': 'overlays.schema.json',
}
EPS = 1e-5


def read(path: Path):
    with path.open(encoding='utf-8') as f:
        return json.load(f)


def normalize(s: str) -> str:
    # Preserve digits inside tokens such as 1.6 while removing edge punctuation.
    return re.sub(r'^[^a-z0-9]+|[^a-z0-9]+$', '', s.casefold())


def find_phrase_words(words: list[dict], phrase: str):
    target = [normalize(t) for t in phrase.split()]
    for i in range(len(words) - len(target) + 1):
        if [normalize(w['token']) for w in words[i:i + len(target)]] == target:
            return words[i:i + len(target)]
    return None


def find_phrase(words: list[dict], phrase: str):
    span = find_phrase_words(words, phrase)
    return span[0]['startSec'] if span else None


def check_production_assets(root, directory, story, script, timing):
    """Compare the active edit with this project's rights and sound records."""
    errors = []
    public = (root / 'public').resolve()
    config = read(directory / 'project.json')
    manifest = read(directory / 'assets.json')
    for document in (config, manifest):
        if document['projectId'] != story['projectId']:
            errors.append('Production metadata projectId mismatch')
    if config['durationSec'] != story['durationSec'] or config['language'] != script['language']:
        errors.append('Production duration/language differs from script')
    assets = {item['filePath']: item for item in manifest['assets']}
    if len(assets) != len(manifest['assets']):
        errors.append('Duplicate file paths in the project asset manifest')
    for name in {shot['assetPath'] for shot in story['shots']}:
        item = assets.get(name)
        if not item or item['approvalStatus'] != 'approved':
            errors.append(f'ASSET_REQUIRED — no cleared manifest entry for {name}')
            continue
        path = (public / name).resolve()
        if not path.is_relative_to(public) or not path.is_file() or file_digest(path) != item['sha256']:
            errors.append(f'ASSET_REQUIRED — file differs from reviewed asset: {name}')
        if not all(item.get(key) for key in ('license', 'creator', 'sourceUrl', 'attribution')):
            errors.append(f'ASSET_REQUIRED — incomplete rights evidence: {name}')
    for shot in story['shots']:
        if shot['assetLicense']['permission'] != 'approved-for-commercial-use':
            errors.append(f'Shot {shot["id"]} needs production rights clearance')
    if not timing['audioFile'] or timing['alignmentStatus'] == 'illustrative-only':
        errors.append('A narrated production needs a narration file and actual word timings')
    mix_duration = inspect_wav(public / config['mixPath'], public)
    if abs(mix_duration - story['durationSec']) > 1 / story['fps']:
        errors.append('The sound mix must cover the project duration within one frame')
    return errors


def validate_project(root: Path, *, data_dir=None, media_metadata=None, overrides=None, narration_verification=None):
    """Return (errors, warnings) to make testing simple."""
    errors: list[str] = []
    warnings: list[str] = []
    inputs: dict[str, dict] = {}
    data_dir = data_dir if data_dir is not None else root / 'data/demo'
    for name, filename in SCHEMAS.items():
        try:
            schema = read(root / 'schemas' / filename)
            Draft202012Validator.check_schema(schema)
            obj = (overrides[name] if overrides and name in overrides
                   else read(data_dir / (name + '.json')))
            for e in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(obj):
                key = '/'.join(map(str, e.absolute_path)) or '<root>'
                errors.append(f'{name}.json /{key}: {e.message}')
            inputs[name] = obj
        except (OSError, ValueError, SchemaError) as e:
            errors.append(f'{name}: cannot load/validate: {e}')
    # The cross-file checks below assume all required schema fields and types.
    if errors:
        return errors, warnings
    script, timing, story, overlay = (inputs[k] for k in SCHEMAS)
    project_id = script.get('projectId')
    for name, obj in inputs.items():
        if obj.get('projectId') != project_id:
            errors.append(f'{name}: projectId mismatch')
    length = script['durationSec']
    fps = timing['fps']
    if any(abs(obj['durationSec'] - length) > EPS for obj in (timing, story)):
        errors.append('Duration mismatch across script/timing/storyboard')
    if fps != story['fps'] or fps != overlay['fps']:
        errors.append('FPS mismatch across timing/storyboard/overlays')

    def unique(records, label):
        ids = [record['id'] for record in records]
        if len(set(ids)) != len(ids):
            errors.append(f'Duplicate IDs in {label}')
        return {r['id']: r for r in records}

    segments = unique(script['segments'], 'script.segments')
    sources = unique(script['sources'], 'script.sources')
    claims = unique(script['claims'], 'script.claims')
    shots = unique(story['shots'], 'storyboard.shots')
    unique(overlay['cues'], 'overlays.cues')

    if script['narrationText'] != ' '.join(x['text'] for x in script['segments']):
        errors.append('script.narrationText must equal segments joined by a single space')

    for claim in claims.values():
        for source_id in claim['sourceIds']:
            if source_id not in sources:
                errors.append(f'Claim {claim["id"]}: missing source {source_id}')
        if claim['verificationStatus'] != 'verified':
            warnings.append(f'Claim {claim["id"]} still needs editorial verification')
    for s in segments.values():
        for cid in s['claimIds']:
            if cid not in claims:
                errors.append(f'Segment {s["id"]}: missing claim {cid}')
        for mention in s['entityMentions']:
            if find_phrase([{'token': w, 'startSec': 0} for w in s['text'].split()], mention['phrase']) is None:
                errors.append(f'Segment {s["id"]}: entity phrase missing from text: {mention["phrase"]}')

    word_groups: dict[str, list] = {s: [] for s in segments}
    prev_end = -1.0
    for i, w in enumerate(timing['words']):
        if w['segmentId'] not in segments:
            errors.append(f'Word {i}: missing segment {w["segmentId"]}')
        else:
            word_groups[w['segmentId']].append(w)
        if not (0 <= w['startSec'] < w['endSec'] <= length + EPS):
            errors.append(f'Word {i}: invalid timing')
        if w['startSec'] < prev_end - 0.001:
            errors.append(f'Word {i}: overlaps or goes backward in time')
        prev_end = w['endSec']
    for sid, seg in segments.items():
        actual = [w['token'] for w in word_groups[sid]]
        expected = seg['text'].split()
        if actual != expected:
            errors.append(f'Word timing token mismatch in {sid}: {actual} != {expected}')
    if timing['alignmentStatus'] == 'illustrative-only':
        warnings.append('Word timestamps are illustrative, NOT aligned to real narration; replace them before final export')
    if timing['audioFile'] is None:
        if timing['alignmentStatus'] == 'forced-aligned':
            errors.append('Forced alignment requires an actual narration audioFile')
        warnings.append('Narration audioFile is null; demo cannot produce synchronized real spoken audio until a recording is supplied')
    else:
        audio_path = Path(timing['audioFile'])
        p = root / 'public' / audio_path
        if audio_path.is_absolute() or '..' in audio_path.parts:
            errors.append('Narration audioFile must be relative to public/')
        elif not p.is_file():
            errors.append(f'Narration audio does not exist: {p}')
        elif audio_path.suffix.lower() == '.wav' and timing['alignmentStatus'] == 'forced-aligned':
            try:
                validate_recording(root, audio_path, script, timing, narration_verification)
            except (OSError, ValueError) as exc:
                errors.append(str(exc))

    previous_end = 0
    for shot in story['shots']:
        sid = shot['id']
        if shot['startSec'] < -EPS or shot['endSec'] > length + EPS or shot['endSec'] <= shot['startSec']:
            errors.append(f'Shot {sid}: invalid start/end')
        if abs(shot['startSec'] - previous_end) > 0.001:
            errors.append(f'Shot {sid}: timeline gap/overlap near {previous_end:.3f}s')
        start_frame = to_frame(shot['startSec'], fps)
        end_frame = to_frame(shot['endSec'], fps)
        if start_frame != to_frame(previous_end, fps) or end_frame <= start_frame:
            errors.append(f'Shot {sid}: gap, overlap or empty span on the frame grid')
        previous_end = shot['endSec']
        assets = root / 'public' / shot['assetPath']
        if '..' in Path(shot['assetPath']).parts or Path(shot['assetPath']).is_absolute():
            errors.append(f'Shot {sid}: unsafe assetPath')
        elif not assets.is_file():
            errors.append(f'Shot {sid}: missing asset {assets}')
        if shot['assetLicense']['permission'] == 'needs-review':
            warnings.append(f'Shot {sid}: asset license needs review')
        unique(shot['visibleObjects'], f'Shot {sid} visibleObjects')
        for v in shot['visibleObjects']:
            b = v['bbox']
            if b['x'] + b['w'] > 1 + EPS or b['y'] + b['h'] > 1 + EPS or b['w'] <= 0 or b['h'] <= 0:
                errors.append(f'Shot {sid}: object {v["id"]} bbox outside canvas')
            previous_keyframe = shot['startSec'] - 1
            for frame in v.get('bboxKeyframes', []):
                kb = frame['bbox']
                if not shot['startSec'] <= frame['atSec'] <= shot['endSec']:
                    errors.append(f'Shot {sid}: tracked object {v["id"]} keyframe outside shot')
                if frame['atSec'] <= previous_keyframe:
                    errors.append(f'Shot {sid}: tracked object {v["id"]} keyframes must be strictly chronological')
                previous_keyframe = frame['atSec']
                if kb['x'] + kb['w'] > 1 + EPS or kb['y'] + kb['h'] > 1 + EPS or kb['w'] <= 0 or kb['h'] <= 0:
                    errors.append(f'Shot {sid}: tracked bbox outside canvas')
        if shot['assetKind'] == 'video' and any(not o.get('bboxKeyframes') for o in shot['visibleObjects']):
            warnings.append(f'Shot {sid}: moving video asset may need tracked object positions')
    if abs(previous_end - length) > 0.001:
        errors.append(f'Shots must cover full {length:.3f}s; final end={previous_end:.3f}s')

    for cue in overlay['cues']:
        cid = cue['id']
        shot = shots.get(cue['shotId'])
        if not shot:
            errors.append(f'Cue {cid}: unknown shot {cue["shotId"]}')
            continue
        if cue['segmentId'] not in segments:
            errors.append(f'Cue {cid}: unknown segment {cue["segmentId"]}')
            continue
        if not (shot['startSec'] - EPS <= cue['startSec'] < cue['endSec'] <= shot['endSec'] + EPS):
            errors.append(f'Cue {cid}: cue timing falls outside target shot')
        if not (cue['endSec'] <= length + EPS):
            errors.append(f'Cue {cid}: cue exceeds project duration')
        target = cue['targetObjectId']
        visible = {obj['id'] for obj in shot['visibleObjects']}
        if cue['type'] in ('callout', 'highlight') and target is None:
            errors.append(f'Cue {cid}: pointer/highlight requires a targetObjectId')
        if target is not None and target not in visible:
            errors.append(f'Cue {cid}: target {target} not visible in shot {shot["id"]}')
        if target is not None and cue['type'] in ('kinetic-text', 'counter', 'lower-third'):
            warnings.append(f'Cue {cid}: target is unnecessary for {cue["type"]}')
        phrase = find_phrase_words(word_groups[cue['segmentId']], cue['triggerPhrase'])
        expected = phrase[0]['startSec'] if phrase else None
        if expected is None:
            errors.append(f'Cue {cid}: triggerPhrase absent from aligned words: {cue["triggerPhrase"]}')
        elif abs(cue['startSec'] - expected) > (overlay['timingToleranceFrames'] / fps + EPS):
            errors.append(f'Cue {cid}: onset {cue["startSec"]:.3f}s not word start {expected:.3f}s (tolerance={overlay["timingToleranceFrames"]} frames)')
        if phrase:
            onset, until = to_frame(expected, fps), to_frame(cue['endSec'], fps)
            shot_in, shot_out = to_frame(shot['startSec'], fps), to_frame(shot['endSec'], fps)
            if not shot_in <= onset < until <= shot_out:
                errors.append(f'Cue {cid}: matched onset or end falls outside its usable shot frames')
            if timing['alignmentStatus'] == 'forced-aligned' and cue['endSec'] + EPS < phrase[-1]['endSec']:
                errors.append(f'Cue {cid}: ends before the spoken trigger phrase finishes')
        if cue['endSec'] - cue['startSec'] < 0.33:
            warnings.append(f'Cue {cid}: label may be too brief to read')
        if cue['labelPosition']['x'] > 0.95 or cue['labelPosition']['y'] > 0.92:
            warnings.append(f'Cue {cid}: label near frame edge; verify safe area')
    people_errors, people_warnings, media = validate_manifest_documents(root, story, timing, data_dir=data_dir)
    errors.extend(people_errors)
    warnings.extend(people_warnings)
    if media_metadata is not None:
        media_metadata.update(media)
    if data_dir.resolve().parent == (root / 'projects').resolve():
        try:
            errors.extend(check_production_assets(root, data_dir, story, script, timing))
        except (ValueError, OSError, KeyError, TypeError) as exc:
            errors.append(f'Cannot verify production metadata or media: {exc}')
    return errors, warnings


def main():
    parser = argparse.ArgumentParser(description='Validate video hook schemas and cross-file demo integrity')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--data-dir', type=Path, help='Project documents (default: data/demo beneath --root)')
    parser.add_argument('--studio-json', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    media = {}
    errors, warnings = validate_project(args.root, data_dir=args.data_dir, media_metadata=media)
    if args.studio_json:
        print(json.dumps({'errors': errors, 'warnings': warnings, 'media': media}))
        return int(bool(errors))
    for w in warnings:
        print(f'WARNING: {w}')
    for e in errors:
        print(f'ERROR: {e}')
    if errors:
        print(f'FAILED: {len(errors)} error(s), {len(warnings)} warning(s)')
        return 1
    print(f'PASS: structural schemas + referential + timeline checks; {len(warnings)} expected warning(s)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
