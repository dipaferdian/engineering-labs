#!/usr/bin/env python3
"""Validate the optional people and speaking-clip manifests and their active media."""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import unicodedata
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError, ValidationError


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def to_frame(seconds, fps):
    return math.floor(seconds * fps + 0.5)


def unique(items, label, errors):
    records = {item['id']: item for item in items}
    if len(records) != len(items):
        errors.append(f'Duplicate IDs: {label}')
    return records


def speech_words(value):
    normalized = unicodedata.normalize('NFKC', value).casefold().replace('\u2019', "'")
    words = []
    for token in normalized.split():
        word_characters = [i for i, character in enumerate(token)
                           if character.isalnum() or unicodedata.category(character).startswith('M')]
        if word_characters:
            words.append(token[word_characters[0]:word_characters[-1] + 1])
    return words


def local_media(root, name, require_clips=False):
    public = (root / 'public').resolve()
    path = Path(name)
    base = public / 'clips' if require_clips else public
    if path.is_absolute() or '..' in path.parts or '\\' in name:
        raise ValueError('media path must be relative to public/')
    candidate = (public / path).resolve()
    if not candidate.is_relative_to(base) or not candidate.is_file():
        raise ValueError(f'media not found inside {"public/clips/" if require_clips else "public/"}: {name}')
    extensions = {'.mp4', '.m4v', '.mov', '.webm'} if require_clips else {'.jpg', '.jpeg', '.png', '.webp', '.avif'}
    if candidate.suffix.lower() not in extensions:
        raise ValueError('use a local video file for clips or a raster image for photos')
    return candidate


def probe(path):
    result = subprocess.run(
        ['ffprobe', '-v', 'error', '-protocol_whitelist', 'file', '-show_streams', '-show_format',
         '-of', 'json', str(path)], capture_output=True, text=True, timeout=15, check=True)
    data = json.loads(result.stdout)
    video = next((s for s in data['streams'] if s['codec_type'] == 'video'
                  and not s.get('disposition', {}).get('attached_pic')), None)
    if not video or not video.get('width') or not video.get('height'):
        raise ValueError('no usable video or image stream')
    def span(stream):
        start = float(stream.get('start_time', 0))
        duration = float(stream.get('duration', data.get('format', {}).get('duration', 0)))
        return start, start + duration
    width, height = video['width'], video['height']
    rotation = next((item['rotation'] for item in video.get('side_data_list', []) if 'rotation' in item), 0)
    if rotation % 360:
        raise ValueError('apply rotation to the source pixels before annotating')
    aspect = video.get('sample_aspect_ratio')
    if aspect not in (None, 'N/A', '0:1', '1:1'):
        raise ValueError('use square-pixel media for accurate object positioning')
    audio = next((s for s in data['streams'] if s['codec_type'] == 'audio'), None)
    return {'width': width, 'height': height, 'videoSpan': span(video),
            'audioSpan': span(audio) if audio else None}


def validate_manifest_documents(root, board, timing=None, *, data_dir=None):
    errors, warnings, media = [], [], {}
    inputs = {}
    data_dir = data_dir if data_dir is not None else root / 'data/demo'
    names = ('people', 'clips')
    shots = board.get('shots', [])
    has_references = any(shot.get('clipId') or shot.get('personPresentation') or is_clip_path(shot)
                         or any(obj.get('personId') for obj in shot.get('visibleObjects', [])) for shot in shots)
    if not has_references and not any((data_dir / f'{key}.json').exists() for key in names):
        return errors, warnings, media
    for key in names:
        try:
            schema = load(root / 'schemas' / f'{key}.schema.json')
            Draft202012Validator.check_schema(schema)
            data = load(data_dir / f'{key}.json')
            for err in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(data):
                path = '/'.join(map(str, err.absolute_path))
                errors.append(f'{key}.json/{path}: {err.message}')
            inputs[key] = data
        except (OSError, ValueError, SchemaError) as exc:
            errors.append(f'{key}: cannot read or validate: {exc}')
    if errors:
        return errors, warnings, media
    pd, cd = (inputs[key] for key in names)
    if pd['projectId'] != cd['projectId']:
        errors.append('people.json and clips.json projectId mismatch')
    if board and board.get('projectId') != pd['projectId']:
        errors.append('Storyboard projectId mismatch')
    people = unique(pd['people'], 'people', errors)
    clips = unique(cd['clips'], 'clips', errors)
    fps = board.get('fps', 30)

    def inspect(name, label, require_clips=False):
        try:
            path = local_media(root, name, require_clips)
            if name not in media:
                media[name] = probe(path)
            return media[name]
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            errors.append(f'{label}: media preflight failed for {name}: {exc}')
            return None

    for person in people.values():
        if person['verificationStatus'] != 'verified':
            warnings.append(f'Person {person["id"]}: information needs editorial verification')
    for clip in clips.values():
        label = f'Clip {clip["id"]}'
        person = people.get(clip['personId'])
        if person is None:
            errors.append(f'{label}: missing personId {clip["personId"]}')
        start, end = clip['sourceInSec'], clip['sourceOutSec']
        if start is not None and end is not None and end <= start:
            errors.append(f'{label}: sourceOutSec must exceed sourceInSec')
        if clip['clipMode'] == 'quoted':
            quote = clip['quote']
            if not quote['transcriptVerified'] or not quote['contextVerified'] or not speech_words(quote['text']):
                errors.append(f'{label}: quoted speech requires verified transcript and context')
            subtitles = quote.get('subtitles')
            if subtitles:
                previous = to_frame(start, fps)
                for cue in subtitles:
                    caption_start = to_frame(cue['startSec'], fps)
                    caption_end = to_frame(cue['endSec'], fps)
                    if cue['startSec'] < start or cue['endSec'] > end or not previous <= caption_start < caption_end:
                        errors.append(f'{label}: subtitles must be ordered, non-overlapping and within the quote')
                    previous = caption_end
                if speech_words(' '.join(cue['text'] for cue in subtitles)) != speech_words(quote['text']):
                    errors.append(f'{label}: subtitles must reproduce the verified quote')
            elif len(quote['text']) > 120:
                errors.append(f'{label}: split long quotes into timed subtitle cues')
        if clip['approvalStatus'] != 'approved':
            warnings.append(f'{label}: {clip["approvalStatus"].upper().replace("-", "_")} — unavailable for storyboard use')
            continue
        if person and person['verificationStatus'] != 'verified':
            errors.append(f'{label}: approved clips require a verified speaker record')
        if not all(value and value.strip() for value in (
                clip['sourceUrl'], clip['sourceTitle'], clip['relevanceNotes'],
                clip['rights']['licenseName'], clip['rights']['evidenceUrl'])):
            errors.append(f'{label}: approval requires source, relevance, license and rights evidence')
        if clip['recordedAt'] is None or clip['datePrecision'] == 'unknown':
            errors.append(f'{label}: approval requires a recording date and declared precision')
        info = inspect(clip['mediaPath'], label, require_clips=True)
        if info and clip['clipMode'] == 'quoted' and not info['audioSpan']:
            errors.append(f'{label}: quoted clip has no original audio stream')

    for shot in shots:
        label = f'Shot {shot["id"]}'
        clip_id = shot.get('clipId')
        clip = clips.get(clip_id)
        if clip_id and not clip:
            errors.append(f'{label}: references unknown clip {clip_id}')
        objects = {obj['id']: obj for obj in shot.get('visibleObjects', [])}
        person_objects = [obj for obj in objects.values() if 'personId' in obj]
        for obj in person_objects:
            if obj['personId'] not in people:
                errors.append(f'{label}: object {obj["id"]} unknown person {obj["personId"]}')
        if not clip_id and (is_clip_path(shot) or (shot['assetKind'] == 'video' and person_objects)):
            errors.append(f'{label}: PERSON_CLIP_REQUIRED — select an approved clipId')
        if clip:
            if shot['assetKind'] != 'video':
                errors.append(f'{label}: clipId requires video assetKind')
            if clip['approvalStatus'] != 'approved':
                errors.append(f'{label}: PERSON_CLIP_REQUIRED — cannot render unapproved clip {clip_id}')
            if clip['mediaPath'] != shot['assetPath']:
                errors.append(f'{label}: assetPath does not match clip mediaPath')
            if not approved_asset(shot):
                errors.append(f'{label}: clip requires commercial permission review')
            if not any(obj['personId'] == clip['personId'] for obj in person_objects):
                errors.append(f'{label}: annotate the visible speaker {clip["personId"]}')
            info = media.get(clip['mediaPath'])
            if info:
                verify_excerpt(shot, clip, info, timing, fps, errors)
        presentation = shot.get('personPresentation')
        if presentation:
            obj = objects.get(presentation['objectId'], {})
            person = people.get(obj.get('personId'))
            if not person:
                errors.append(f'{label}: personPresentation must reference a visible person object')
            elif person['verificationStatus'] != 'verified':
                errors.append(f'{label}: verify the person before adding a presentation')
            if clip and obj.get('personId') != clip['personId']:
                errors.append(f'{label}: personPresentation must reference the clip speaker')
            third = presentation.get('lowerThird')
            if third:
                start, end = third['startSec'], third['endSec']
                if not (shot['startSec'] <= start < end <= shot['endSec'] and to_frame(start, fps) < to_frame(end, fps)):
                    errors.append(f'{label}: lower third must occupy at least one frame inside the shot')
                if 'roleIndex' in third and person and third['roleIndex'] >= len(person['roles']):
                    errors.append(f'{label}: lower third references an unknown person role')
            if 'photoSource' in presentation and shot['assetKind'] != 'image':
                errors.append(f'{label}: photoSource is only available for person photos')
        if person_objects and shot['assetKind'] == 'image':
            if not (presentation and presentation.get('photoSource') and approved_asset(shot)):
                errors.append(f'{label}: ASSET_REQUIRED — person photo requires provenance and cleared rights')
            else:
                inspect(shot['assetPath'], label)
    return errors, warnings, media


def approved_asset(shot):
    license = shot['assetLicense']
    return license['permission'] == 'approved-for-commercial-use' and license['type'] in {'licensed', 'public-domain'}


def is_clip_path(shot):
    return Path(shot['assetPath']).parts[:1] == ('clips',)


def verify_excerpt(shot, clip, info, timing, fps, errors):
    label = f'Shot {shot["id"]}'
    start, end = (to_frame(shot[key], fps) for key in ('startSec', 'endSec'))
    source_in = to_frame(clip['sourceInSec'] or 0, fps)
    source_end = source_in + end - start
    quoted = clip['clipMode'] == 'quoted'
    if clip['sourceOutSec'] is not None:
        selected_end = to_frame(clip['sourceOutSec'], fps)
        if source_end > selected_end:
            errors.append(f'{label}: longer than selected source excerpt')
        elif quoted and source_end != selected_end:
            errors.append(f'{label}: quoted shot must play the full verified excerpt')
        if quoted and any(abs(seconds - to_frame(seconds, fps) / fps) > 0.001
                          for seconds in (clip['sourceInSec'], clip['sourceOutSec'])):
            errors.append(f'{label}: set verified quote boundaries on the project frame grid')
    for kind in ('videoSpan', 'audioSpan') if quoted else ('videoSpan',):
        span = info[kind]
        if span and not (span[0] <= source_in / fps + 1e-5 and source_end / fps <= span[1] + 1e-5):
            errors.append(f'{label}: selected excerpt exceeds the source {kind[:-4]} stream')
    if quoted and timing and timing['audioFile']:
        if timing['alignmentStatus'] == 'illustrative-only':
            errors.append(f'{label}: align narration before mixing a quoted clip')
        elif any(word['startSec'] < end / fps and word['endSec'] > start / fps for word in timing['words']):
            errors.append(f'{label}: reserve a narration gap for the quote so spoken words are not cut off')


def validate(root):
    try:
        paths = [root / 'data/demo' / f'{name}.json' for name in ('storyboard', 'timing')]
        board, timing = (load(path) if path.exists() else None for path in paths)
        if board is not None:
            schema_path = root / 'schemas/storyboard.schema.json'
            if schema_path.exists():
                schema = load(schema_path)
                Draft202012Validator(schema, format_checker=FormatChecker()).validate(board)
        errors, warnings, _ = validate_manifest_documents(root, board or {}, timing)
        return errors, warnings
    except (OSError, ValueError, KeyError, TypeError, SchemaError) as exc:
        return [f'Cannot validate project data: {exc}'], []
    except ValidationError as exc:
        return [f'Storyboard: {exc.message}'], []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    errors, warnings = validate(parser.parse_args().root)
    for msg in warnings:
        print('WARNING:', msg)
    for msg in errors:
        print('ERROR:', msg)
    print(f'{"FAIL" if errors else "PASS"}: people, clips and storyboard integrity ({len(errors)} errors, {len(warnings)} warnings)')
    return int(bool(errors))


if __name__ == '__main__':
    raise SystemExit(main())
