"""Regression coverage for the local narration alignment workflow."""
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from align_narration import REPORT, LABELS, retime_project, spoken_tokens
from testing_fixtures import ROOT, DEMO, copy_demo_project
from narration import NARRATION_PATH, VERIFICATION_PATH, inspect_wav
from validate import find_phrase_words, read, validate_project


class NarrationTimingTests(unittest.TestCase):
    def setUp(self):
        self.inputs = {name: read(DEMO / f'{name}.json') for name in ('script', 'timing', 'storyboard', 'overlays')}

    def test_spoken_expansions_preserve_script_tokens(self):
        spoken = spoken_tokens(self.inputs['script'], {'2008': 'twenty oh eight'})
        self.assertEqual(spoken[1], ['twenty', 'oh', 'eight'])
        self.assertIn(['space', 'x'], spoken)
        self.assertIn(['one', 'point', 'six'], spoken)
        self.assertIn(['eighty', 'six'], spoken)

    def test_retiming_preserves_hold_and_spoken_phrase(self):
        words = self.inputs['timing']['words']
        result = retime_project(self.inputs, words)
        cues = {cue['id']: cue for cue in result['overlays']['cues']}
        self.assertEqual(cues['cue-elon']['startSec'], 1.013)
        span = find_phrase_words(words, "Elon Musk's")
        self.assertGreaterEqual(cues['cue-elon']['endSec'], span[-1]['endSec'])
        self.assertEqual(result['timing']['audioFile'], NARRATION_PATH)
        self.assertIsNone(self.inputs['timing']['audioFile'])

    def test_rejects_real_trigger_outside_assigned_shot(self):
        words = self.inputs['timing']['words']
        words[2].update(startSec=5.5, endSec=5.6)
        with self.assertRaisesRegex(ValueError, 'cue-elon.+does not fit shot'):
            retime_project(self.inputs, words)

    def test_forced_alignment_requires_local_recording(self):
        timing = self.inputs['timing']
        timing['alignmentStatus'] = 'forced-aligned'
        errors, _ = validate_project(ROOT, overrides=self.inputs)
        self.assertTrue(any('requires an actual narration' in error for error in errors), errors)


@unittest.skipUnless(shutil.which('ffmpeg') and importlib.util.find_spec('pocketsphinx'),
                     'The optional FFmpeg and PocketSphinx tools are required')
class LocalDecoderTests(unittest.TestCase):
    def test_proposal_apply_and_stale_recording_with_speech_fixture(self):
        filters = subprocess.check_output(['ffmpeg', '-hide_banner', '-filters'], text=True)
        if 'flite' not in filters:
            self.skipTest('FFmpeg lacks the local test speech filter')
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp)
            copy_demo_project(project)
            script = read(project / 'data/demo/script.json')
            phrases = []
            for segment in script['segments']:
                phrases.append(' '.join(word for group in spoken_tokens({'segments': [segment]}, {}) for word in group))
            text = project / 'speech-fixture.txt'
            text.write_text('. '.join(phrases) + '.', encoding='utf-8')
            audio = project / 'public' / NARRATION_PATH
            audio.parent.mkdir(exist_ok=True)
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'flite=textfile={text}:voice=slt',
                            '-af', 'apad=pad_dur=0.25', '-c:a', 'pcm_s16le', str(audio)], check=True)
            command = [sys.executable, str(ROOT / 'tools/align_narration.py'), '--root', str(project)]
            timing_path = project / 'data/demo/timing.json'
            original = timing_path.read_bytes()

            proposal = subprocess.run([*command, 'propose', '--retime-shots'], capture_output=True, text=True)
            self.assertEqual(proposal.returncode, 0, proposal.stderr)
            self.assertEqual(timing_path.read_bytes(), original)
            self.assertTrue((project / LABELS).is_file())
            created = read(project / REPORT)
            self.assertFalse((project / VERIFICATION_PATH).exists())
            self.assertEqual(len(created['words']), len(script['narrationText'].split()))
            self.assertEqual(len(created['cues']), 10)

            missing_confirmation = subprocess.run([*command, 'apply'], capture_output=True, text=True)
            self.assertNotEqual(missing_confirmation.returncode, 0)
            self.assertEqual(timing_path.read_bytes(), original)
            applied = subprocess.run([*command, 'apply', '--verified'], capture_output=True, text=True)
            self.assertEqual(applied.returncode, 0, applied.stderr)
            timing = read(timing_path)
            self.assertEqual(timing['audioFile'], NARRATION_PATH)
            self.assertEqual(timing['alignmentStatus'], 'forced-aligned')
            self.assertLessEqual(timing['words'][-1]['endSec'], inspect_wav(audio, project / 'public'))
            errors, _ = validate_project(project)
            self.assertFalse(errors, errors)

            with audio.open('ab') as file:
                file.write(b'changed')
            errors, _ = validate_project(project)
            self.assertTrue(any('changed since verification' in error for error in errors), errors)


if __name__ == '__main__':
    unittest.main()
