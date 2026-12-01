"""Common checks for the project's local English narration WAV and alignment record."""
import hashlib
import json
import wave
from pathlib import Path

NARRATION_PATH = 'narration/hook.wav'
VERIFICATION_PATH = 'reports/narration-verification.json'


def file_digest(path):
    digest = hashlib.sha256()
    with path.open('rb') as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def data_digest(data):
    content = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


def inspect_wav(path, public):
    if not path.is_file():
        raise ValueError(f'Recording missing: {path}')
    if not path.resolve().is_relative_to(public.resolve()):
        raise ValueError('Narration WAV must be within public/')
    try:
        with wave.open(str(path), 'rb') as audio:
            frame_count = audio.getnframes()
            frame_size = audio.getsampwidth() * audio.getnchannels()
            if frame_count == 0:
                raise ValueError('PCM WAV contains no audio samples')
            audio.setpos(frame_count - 1)
            if len(audio.readframes(1)) != frame_size:
                raise ValueError('PCM WAV has no audio samples or is truncated')
            return frame_count / audio.getframerate()
    except (OSError, EOFError, wave.Error) as exc:
        raise ValueError(f'Cannot read narration as PCM WAV: {exc}') from exc


def verification_for(path, script, timing):
    transcript = {
        'projectId': script['projectId'],
        'language': script['language'],
        'segments': [(segment['id'], segment['text']) for segment in script['segments']],
    }
    return {
        'method': 'pocketsphinx',
        'audioSha256': file_digest(path),
        'scriptSha256': data_digest(transcript),
        'timingSha256': data_digest(timing),
    }


def validate_recording(root, relative_path, script, timing, verification=None):
    public = root / 'public'
    path = public / relative_path
    duration = inspect_wav(path, public)
    if duration > timing['durationSec'] + 1e-5:
        raise ValueError(f'Narration WAV is {duration:.3f}s, longer than the {timing["durationSec"]:g}s project')
    if any(word['endSec'] > duration + 1e-5 for word in timing['words']):
        raise ValueError(f'At least one word ends after the {duration:.3f}s narration WAV')
    if relative_path == Path(NARRATION_PATH) and timing['alignmentStatus'] == 'forced-aligned':
        if verification is None:
            try:
                verification = json.loads((root / VERIFICATION_PATH).read_text(encoding='utf-8'))
            except (OSError, ValueError) as exc:
                raise ValueError('Run the local alignment and verify the recording before marking it forced-aligned') from exc
        if verification != verification_for(path, script, timing):
            raise ValueError('Narration, script or timestamps changed since verification. Repeat local alignment and verification.')
