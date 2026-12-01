#!/usr/bin/env python3
"""Force-align the English hook WAV locally, then apply a reviewed alignment."""
from __future__ import annotations

import argparse
import copy
import json
import os
import re
import subprocess
import tempfile
from array import array
from collections import defaultdict
from pathlib import Path

from narration import NARRATION_PATH, VERIFICATION_PATH, data_digest, file_digest, inspect_wav, verification_for
from validate import find_phrase_words, read, validate_project
from validate_people_clips import to_frame

REPORT = 'reports/narration-alignment.json'
LABELS = 'reports/narration-labels.tsv'
SAMPLE_RATE = 16000
FRAME_RATE = 100
SPOKEN = {'2008': 'two thousand eight', '1': 'one', '1.6': 'one point six', 'spacex': 'space x'}
DEMO_PRONUNCIATIONS = {'elon': 'IY L AA N', "musk's": 'M AH S K S'}
WORD = re.compile(r"[a-z]+(?:'[a-z]+)*")


def display_tokens(script):
    return [(segment['id'], word) for segment in script['segments'] for word in segment['text'].split()]


def spoken_tokens(script, overrides):
    groups = []
    for _, token in display_tokens(script):
        cleaned = token.lower().replace('’', "'").strip('.,!?;:()[]"“”‘’')
        spoken = overrides.get(cleaned, SPOKEN.get(cleaned, cleaned.replace('-', ' ')))
        if not isinstance(spoken, str) or not spoken.split() or any(not WORD.fullmatch(word) for word in spoken.split()):
            raise ValueError(f'Provide the spoken English expansion for {token!r} in --spoken-overrides')
        groups.append(spoken.split())
    return groups


def align_words(path, script, overrides):
    try:
        from pocketsphinx import Decoder
    except ImportError as exc:
        raise ValueError('Install the local decoder with python -m pip install -r requirements-alignment.txt') from exc

    pcm = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0', '-ac', '1', '-ar', str(SAMPLE_RATE),
         '-f', 's16le', '-'], capture_output=True, check=True, timeout=30).stdout
    if not pcm or max(map(abs, array('h', pcm))) < 16:
        raise ValueError('The narration recording is silent')
    duration = len(pcm) / 2 / SAMPLE_RATE
    groups = spoken_tokens(script, overrides)
    expected = [word for group in groups for word in group]
    decoder = Decoder(samprate=SAMPLE_RATE, frate=FRAME_RATE, lm=None, loglevel='ERROR')
    for word, pronunciation in DEMO_PRONUNCIATIONS.items():
        if word in expected and decoder.lookup_word(word) is None:
            decoder.add_word(word, pronunciation, False)
    unknown = sorted({word for word in expected if decoder.lookup_word(word) is None})
    if unknown:
        raise ValueError('Missing pronunciation for ' + ', '.join(unknown) +
                         '. Supply a spoken expansion with words found in the English dictionary.')
    try:
        decoder.set_align_text(' '.join(expected))
        for phone_pass in (False, True):
            if phone_pass:
                decoder.set_alignment()
            decoder.start_utt()
            decoder.process_raw(pcm, full_utt=True)
            decoder.end_utt()
        alignment = decoder.get_alignment()
        entries = [(re.sub(r'\(\d+\)$', '', entry.name), entry.start / FRAME_RATE,
                    (entry.start + entry.duration) / FRAME_RATE)
                   for entry in alignment if not entry.name.startswith('<')] if alignment is not None else []
    except (RuntimeError, ValueError) as exc:
        raise ValueError(f'PocketSphinx could not align this recording: {exc}') from exc

    if [entry[0] for entry in entries] != expected:
        raise ValueError('PocketSphinx did not align every spoken word in script order')
    previous_end = 0
    for word, start, end in entries:
        if not previous_end <= start < end <= duration + 1e-5:
            raise ValueError(f'Invalid acoustic boundary for {word!r}: {start:g}–{end:g}s')
        previous_end = end

    result = []
    offset = 0
    for (segment_id, token), group in zip(display_tokens(script), groups, strict=True):
        start = entries[offset][1]
        offset += len(group)
        result.append({'segmentId': segment_id, 'token': token, 'startSec': start, 'endSec': entries[offset - 1][2]})
    return result


def retime_shots(board, overlays, ordered_segments, words_by_segment):
    shots = board['shots']
    per_shot = defaultdict(set)
    for cue in overlays['cues']:
        per_shot[cue['shotId']].add(cue['segmentId'])
    if len(shots) != len(ordered_segments) or any(
            per_shot[shot['id']] != {segment_id} for shot, segment_id in zip(shots, ordered_segments)):
        raise ValueError('--retime-shots requires one script segment per shot in script order')
    if any(shot['assetKind'] != 'image' or shot.get('clipId') or shot.get('personPresentation') or
           any(obj.get('bboxKeyframes') for obj in shot['visibleObjects']) for shot in shots):
        raise ValueError('--retime-shots requires image shots without timed person layers or tracked keyframes')

    for left, right, left_id, right_id in zip(shots, shots[1:], ordered_segments, ordered_segments[1:]):
        previous_end = words_by_segment[left_id][-1]['endSec']
        next_start = words_by_segment[right_id][0]['startSec']
        boundary = round((previous_end + next_start) / 2, 6)
        left['endSec'] = boundary
        right['startSec'] = boundary


def retime_project(inputs, words, *, adjust_shots=False):
    storyboard, timing, overlays = (copy.deepcopy(inputs[name]) for name in ('storyboard', 'timing', 'overlays'))
    timing.update(words=words, audioFile=NARRATION_PATH, alignmentStatus='forced-aligned')
    words_by_segment = defaultdict(list)
    for word in words:
        words_by_segment[word['segmentId']].append(word)
    if adjust_shots:
        ids = [segment['id'] for segment in inputs['script']['segments']]
        retime_shots(storyboard, overlays, ids, words_by_segment)
    shots = {shot['id']: shot for shot in storyboard['shots']}
    fps = storyboard['fps']
    problems = []
    for cue in overlays['cues']:
        shot = shots[cue['shotId']]
        expected = find_phrase_words(words_by_segment[cue['segmentId']], cue['triggerPhrase'])
        if not expected:
            problems.append(f'{cue["id"]}: trigger phrase {cue["triggerPhrase"]!r} is missing')
            continue
        onset, phrase_end = expected[0]['startSec'], expected[-1]['endSec']
        hold = cue['endSec'] - cue['startSec']
        end = round(min(shot['endSec'], max(phrase_end, onset + hold)), 6)
        if (onset < shot['startSec'] - 1e-5 or phrase_end > shot['endSec'] + 1e-5
                or to_frame(end, fps) <= to_frame(onset, fps)):
            problems.append(f'{cue["id"]}: speech {onset:.3f}–{phrase_end:.3f}s does not fit '
                            f'shot {shot["id"]} ({shot["startSec"]:.3f}–{shot["endSec"]:.3f}s)')
            continue
        cue.update(startSec=onset, endSec=end)
    if problems:
        raise ValueError('\n'.join(problems) + '\nAdjust the edits or record with pauses at the shot boundaries.')
    result = {'timing': timing, 'overlays': overlays}
    if adjust_shots:
        result['storyboard'] = storyboard
    return result


def encode_json(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + '\n').encode()


def replace_files(files):
    """Stage every file first and roll back replaced files after a write error."""
    staged = {}
    originals = {}
    replaced = []
    try:
        for path, data in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            originals[path] = path.read_bytes() if path.exists() else None
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
                scratch = Path(temp.name)
                staged[path] = scratch
                temp.write(data)
            os.chmod(scratch, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        for path, scratch in staged.items():
            os.replace(scratch, path)
            replaced.append(path)
    except OSError:
        for path in reversed(replaced):
            if originals[path] is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(originals[path])
        raise
    finally:
        for scratch in staged.values():
            scratch.unlink(missing_ok=True)


def load_inputs(root):
    data = root / 'data/demo'
    return {name: read(data / f'{name}.json') for name in ('script', 'storyboard', 'timing', 'overlays')}


def prepare(root, path, inputs, overrides, adjust_shots):
    if inputs['script']['language'] != 'en':
        raise ValueError('This aligner supports English scripts')
    duration = inspect_wav(path, root / 'public')
    if duration > inputs['storyboard']['durationSec'] + 1e-5:
        raise ValueError(f'Recording is {duration:.3f}s. Fit the edit to {inputs["storyboard"]["durationSec"]:g}s and retry.')
    audio_hash = file_digest(path)
    words = align_words(path, inputs['script'], overrides)
    changes = retime_project(inputs, words, adjust_shots=adjust_shots)
    proof = verification_for(path, inputs['script'], changes['timing'])
    if audio_hash != proof['audioSha256']:
        raise ValueError('The WAV changed during alignment. Retry with a stable recording.')
    errors, warnings = validate_project(root, overrides=changes, narration_verification=proof)
    if errors:
        raise ValueError('\n'.join(errors))
    return words, changes, proof, warnings


def run(args):
    root = args.root.resolve()
    path = root / 'public' / NARRATION_PATH
    if not path.is_file():
        raise ValueError(f'Recording missing: {path}. Save a real English narration PCM WAV there.')
    inputs = load_inputs(root)
    inputs_digest = data_digest(inputs)
    report_path = root / REPORT

    if args.command == 'propose':
        overrides = read(args.spoken_overrides) if args.spoken_overrides else {}
        adjust_shots = args.retime_shots
    else:
        if not report_path.is_file():
            raise ValueError('Run propose and listen to the generated alignment before applying it')
        report = read(report_path)
        if report['inputsSha256'] != inputs_digest or report['audioSha256'] != file_digest(path):
            raise ValueError('Project data or WAV changed after the proposal. Generate and review a new proposal.')
        overrides = report['spokenOverrides']
        adjust_shots = report['retimeShots']
    if not isinstance(overrides, dict):
        raise ValueError('Spoken overrides must be a JSON object keyed by script token')

    words, changes, proof, warnings = prepare(root, path, inputs, overrides, adjust_shots)
    proposal = {
        'inputsSha256': inputs_digest, 'audioSha256': proof['audioSha256'],
        'spokenOverrides': overrides, 'retimeShots': adjust_shots, 'words': words,
        'cues': [{key: cue[key] for key in ('id', 'shotId', 'triggerPhrase', 'startSec', 'endSec')}
                 for cue in changes['overlays']['cues']],
        'shots': [{key: shot[key] for key in ('id', 'startSec', 'endSec')}
                  for shot in changes.get('storyboard', inputs['storyboard'])['shots']],
    }
    if data_digest(load_inputs(root)) != inputs_digest or file_digest(path) != proof['audioSha256']:
        raise ValueError('Project data or WAV changed during alignment. Retry with stable inputs.')
    if args.command == 'propose':
        labels = ''.join(f'{w["startSec"]:.3f}\t{w["endSec"]:.3f}\t{w["token"]}\n' for w in words)
        replace_files({report_path: encode_json(proposal), root / LABELS: labels.encode()})
        print(f'Aligner proposed {len(words)} words. Listen against {root / LABELS} and review {report_path}.')
        print('After checking the words and cue onsets against the WAV, run apply --verified.')
    else:
        if proposal != report:
            raise ValueError('The proposal differs from the current aligner output. Generate and review a new proposal.')
        files = {root / 'data/demo' / f'{name}.json': encode_json(data) for name, data in changes.items()}
        files[root / VERIFICATION_PATH] = encode_json(proof)
        replace_files(files)
        print(f'Applied reviewed alignment of {len(words)} words and {len(proposal["cues"])} cues.')
    for warning in warnings:
        print(f'WARNING: {warning}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    subparsers = parser.add_subparsers(dest='command', required=True)
    propose = subparsers.add_parser('propose', help='Align locally and write review files without editing the timeline')
    propose.add_argument('--spoken-overrides', type=Path, help='JSON object mapping script tokens to spoken English')
    propose.add_argument('--retime-shots', action='store_true', help='Fit eligible shot boundaries to script segment gaps')
    apply = subparsers.add_parser('apply', help='Recheck the aligner output and activate the reviewed times')
    apply.add_argument('--verified', action='store_true', required=True,
                       help='Confirm you listened to the recording and verified transcript and cue onsets')
    try:
        run(parser.parse_args())
    except (KeyError, OSError, TypeError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f'Alignment blocked: {exc}\n')


if __name__ == '__main__':
    main()
