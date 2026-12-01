import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
import shutil
import subprocess
import sys

from validate import validate_project
from person_shot_review import person_shots
from testing_fixtures import copy_demo_project, DEMO

MODULE_PATH=Path(__file__).with_name('validate_people_clips.py')
spec=importlib.util.spec_from_file_location('validate_people_clips',MODULE_PATH)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
BASE=Path(__file__).resolve().parents[1]

class PeopleClipTests(unittest.TestCase):
    def test_caption_comparison_preserves_decimal_points_and_internal_punctuation(self):
        self.assertNotEqual(module.speech_words('1.6 million'), module.speech_words('16 million'))
        self.assertNotEqual(module.speech_words('re-sign'), module.speech_words('resign'))
        self.assertEqual(module.speech_words('“It’s true.”'), module.speech_words("it's true"))

    def test_example_valid_with_expected_warnings(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            copy_demo_project(root)
            errors,warnings=module.validate(root)
        self.assertFalse(errors,errors)
        self.assertGreaterEqual(len(warnings),2)

    def test_unknown_speaker_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for name in ('schemas/people.schema.json','schemas/clips.schema.json','data/demo/people.json','data/demo/clips.json'):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                (root/name).write_bytes((DEMO / Path(name).name if name.startswith('data/demo') else BASE / name).read_bytes())
            path=root/'data/demo/clips.json'
            data=json.loads(path.read_text())
            data['clips'][0]['personId']='person-not-listed'
            path.write_text(json.dumps(data))
            errors,_=module.validate(root)
            self.assertTrue(any('missing personId' in x for x in errors),errors)

    def test_unapproved_clip_must_not_enter_storyboard(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for name in ('schemas/people.schema.json','schemas/clips.schema.json','data/demo/people.json','data/demo/clips.json'):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                (root/name).write_bytes((DEMO / Path(name).name if name.startswith('data/demo') else BASE / name).read_bytes())
            path=root/'data/demo/storyboard.json'
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps({'projectId':'elon-2008-annotated-hook','shots':[{'id':'shot-example','clipId':'clip-elon-interview-candidate','assetKind':'video','assetPath':'clips/missing.mp4','assetLicense':{'permission':'needs-review'},'visibleObjects':[{'id':'elon-face','personId':'person-elon-musk'}]}]}))
            errors,_=module.validate(root)
            self.assertTrue(any('cannot render unapproved' in x for x in errors),errors)

    def test_quoted_clip_requires_verified_quote(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for name in ('schemas/people.schema.json','schemas/clips.schema.json','data/demo/people.json','data/demo/clips.json'):
                (root/name).parent.mkdir(parents=True,exist_ok=True)
                (root/name).write_bytes((DEMO / Path(name).name if name.startswith('data/demo') else BASE / name).read_bytes())
            path=root/'data/demo/clips.json'
            data=json.loads(path.read_text())
            data['clips'][0].update({'clipMode':'quoted','audioUsage':'original-quote','sourceInSec':1.0,'sourceOutSec':2.0,'quote':{'text':'Example only','transcriptVerified':False,'contextVerified':False}})
            path.write_text(json.dumps(data))
            errors,_=module.validate(root)
            self.assertTrue(any('verified transcript' in x for x in errors),errors)

def write(path, data):
    path.write_text(json.dumps(data), encoding='utf-8')


def make_clip(path, *, with_audio=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    audio = ['-f', 'lavfi', '-i', 'sine=frequency=880:sample_rate=48000', '-c:a', 'aac'] if with_audio else []
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                    'testsrc2=size=320x240:rate=30', *audio, '-t', '9', '-c:v',
                    'libx264', '-threads', '1', '-pix_fmt', 'yuv420p', str(path)], check=True)


def install_fixture(root, *, make_media=True):
    """Exercise code with test patterns and tones, with no real person or licensing claim."""
    data = root / 'data/demo'
    person = module.load(data / 'people.json')
    person['people'] = [{
        'id': 'person-fixture', 'name': 'Test Subject', 'preferredLabel': 'TEST SUBJECT',
        'roles': [{'title': 'Timing Fixture', 'organization': 'Local Tests', 'dateRangeNote': 'Fixture only'}],
        'tags': [], 'verificationStatus': 'verified', 'researchNotes': 'Synthetic test record only.',
    }]
    write(data / 'people.json', person)

    catalog = module.load(data / 'clips.json')
    quote = catalog['clips'][0]
    quote.update(id='clip-fixture-quote', personId='person-fixture', mediaPath='clips/test-pattern.mp4',
                 sourceUrl='https://example.invalid/test-fixture', sourceTitle='Synthetic test pattern',
                 recordedAt='2026-01-01', datePrecision='exact', sourceInSec=1, sourceOutSec=3.8,
                 clipMode='quoted', audioUsage='original-quote',
                 quote={'text': 'Test subtitle. Second subtitle.', 'transcriptVerified': True,
                        'contextVerified': True, 'subtitles': [
                            {'startSec': 1.1, 'endSec': 2, 'text': 'Test subtitle.'},
                            {'startSec': 2.1, 'endSec': 3.8, 'text': 'Second subtitle.'},
                        ]},
                 approvalStatus='approved', identityStatus='verified', contextStatus='verified',
                 context='Local fixture without any actual interview or speaker.', relevanceNotes='Validation fixture',
                 rights={'status': 'approved', 'licenseName': 'Synthetic fixture only',
                         'evidenceUrl': 'https://example.invalid/test-fixture', 'attribution': 'FFmpeg test pattern'})
    write(data / 'clips.json', catalog)
    if make_media:
        make_clip(root / 'public' / quote['mediaPath'])

    board = module.load(data / 'storyboard.json')
    shot = board['shots'][-1]
    shot.update(clipId=quote['id'], assetKind='video', assetPath=quote['mediaPath'],
                assetLicense={'type': 'licensed', 'permission': 'approved-for-commercial-use',
                              'description': 'Integration fixture only.'},
                visibleObjects=[{'id': 'fixture-face', 'name': 'Test pattern target', 'personId': 'person-fixture',
                                 'bbox': {'x': 0.4, 'y': 0.3, 'w': 0.3, 'h': 0.3}}],
                personPresentation={'objectId': 'fixture-face', 'followFace': True,
                                    'lowerThird': {'startSec': 22.2, 'endSec': 24, 'roleIndex': 0, 'event': 'Fixture'}})
    write(data / 'storyboard.json', board)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg fixture tools required')
class ActivePeopleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.shared.cleanup)
        cls.fixture = Path(cls.shared.name)
        copy_demo_project(cls.fixture)
        install_fixture(cls.fixture)

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / 'project'
        shutil.copytree(self.fixture, self.root)

    def edit(self, name, callback):
        path = self.root / 'data/demo' / f'{name}.json'
        data = module.load(path)
        callback(data)
        write(path, data)

    def test_approved_quote_and_visual_only_share_the_existing_validator(self):
        metadata = {}
        errors, _ = validate_project(self.root, media_metadata=metadata)
        self.assertFalse(errors, errors)
        self.assertEqual(metadata['clips/test-pattern.mp4']['width'], 320)
        rows = list(person_shots(self.root / 'data/demo/storyboard.json'))
        self.assertIn('subtitleAccuracy', rows[0][-1])
        self.edit('clips', lambda d: d['clips'][0].update(clipMode='visual-only', audioUsage='muted', quote=None))
        errors, _ = validate_project(self.root)
        self.assertFalse(errors, errors)
        rows = list(person_shots(self.root / 'data/demo/storyboard.json'))
        self.assertNotIn('subtitleAccuracy', rows[0][-1])
        self.assertIn('audioSynchronization', rows[0][-1])

    def test_caption_must_match_quote_and_fit_in_source_excerpt(self):
        def misquote(data):
            data['clips'][0]['quote']['subtitles'][1].update(text='Wrong words', startSec=1.8)
        self.edit('clips', misquote)
        errors, _ = validate_project(self.root)
        self.assertTrue(any('reproduce the verified quote' in e for e in errors), errors)
        self.assertTrue(any('non-overlapping' in e for e in errors), errors)

    def test_unannotated_speaker_and_missing_record_are_rejected(self):
        self.edit('storyboard', lambda d: d['shots'][-1]['visibleObjects'][0].update(personId='person-wrong'))
        errors, _ = validate_project(self.root)
        self.assertTrue(any('unknown person' in e for e in errors), errors)
        self.assertTrue(any('annotate the visible speaker' in e for e in errors), errors)

    def test_quote_requires_original_audio(self):
        make_clip(self.root / 'public/clips/test-pattern.mp4', with_audio=False)
        errors, _ = validate_project(self.root)
        self.assertTrue(any('no original audio stream' in e for e in errors), errors)

    def test_quote_must_fit_the_media_in_and_out(self):
        self.edit('clips', lambda d: d['clips'][0].update(sourceInSec=8, sourceOutSec=10.8))
        errors, _ = validate_project(self.root)
        self.assertTrue(any('exceeds the source video stream' in e for e in errors), errors)

    def test_quote_does_not_mute_aligned_words(self):
        (self.root / 'public/narration.wav').touch()
        self.edit('timing', lambda d: d.update(audioFile='narration.wav', alignmentStatus='manually-aligned'))
        errors, _ = validate_project(self.root)
        self.assertTrue(any('reserve a narration gap' in e for e in errors), errors)

    def test_media_cannot_escape_clips_through_a_symlink(self):
        media = self.root / 'public/clips/test-pattern.mp4'
        outside = self.root / 'outside.mp4'
        media.rename(outside)
        media.symlink_to(outside)
        errors, _ = validate_project(self.root)
        self.assertTrue(any('media not found inside public/clips/' in e for e in errors), errors)

    def test_person_photo_requires_clearance_and_loads_source_dimensions(self):
        photo = self.root / 'public/test-photo.png'
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(self.root / 'public/clips/test-pattern.mp4'),
                        '-frames:v', '1', '-threads', '1', str(photo)], check=True)
        def swap(board):
            shot = board['shots'][-1]
            shot.pop('clipId')
            shot.update(assetKind='image', assetPath=photo.name)
        self.edit('storyboard', swap)
        errors, _ = validate_project(self.root)
        self.assertTrue(any('person photo requires provenance' in e for e in errors), errors)
        self.edit('storyboard', lambda b: b['shots'][-1]['personPresentation'].update(photoSource={
            'sourceUrl': 'https://example.invalid/test-fixture', 'rightsEvidenceUrl': 'https://example.invalid/test-fixture',
            'credit': 'FFmpeg test pattern', 'context': 'Synthetic frame used only for validation.',
        }))
        metadata = {}
        errors, _ = validate_project(self.root, media_metadata=metadata)
        self.assertFalse(errors, errors)
        self.assertEqual(metadata[photo.name]['height'], 240)

    def test_malformed_people_schema_data_returns_an_error(self):
        self.edit('people', lambda d: d.pop('people'))
        errors, _ = validate_project(self.root)
        self.assertTrue(any("'people' is a required property" in e for e in errors), errors)

    def test_selector_saves_approved_clip_and_does_not_overwrite_existing_annotations(self):
        board = self.root / 'data/demo/storyboard.json'
        shutil.copyfile(DEMO / 'storyboard.json', board)
        args = [sys.executable, str(BASE / 'tools/people_clips.py'), '--root', str(self.root),
                'select-clip', 'shot-question', 'clip-fixture-quote',
                '--object-id', 'fixture-face', '--bbox', '0.2', '0.2', '0.4', '0.4']
        result = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        shot = module.load(board)['shots'][-1]
        self.assertEqual(shot['clipId'], 'clip-fixture-quote')
        self.assertEqual(shot['visibleObjects'][0]['personId'], 'person-fixture')
        saved = board.read_bytes()
        rejected = subprocess.run(args, capture_output=True, text=True)
        self.assertIn('existing annotations', rejected.stderr)
        self.assertEqual(board.read_bytes(), saved)

    def test_person_review_extracts_clip_caption_and_frame_evidence(self):
        board_path = self.root / 'data/demo/storyboard.json'
        board = module.load(board_path)
        shot = board['shots'][-1]
        shot.update(startSec=0, endSec=2.8)
        shot['personPresentation']['lowerThird'].update(startSec=0, endSec=1.8)
        board['shots'] = [shot]
        write(board_path, board)
        evidence = self.root / 'qa-evidence'
        completed = subprocess.run(
            [sys.executable, str(BASE / 'tools/video_review_prepare.py'),
             str(self.root / 'public/clips/test-pattern.mp4'),
             '--storyboard', str(board_path), '--out', str(evidence)],
            capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        person = module.load(evidence / 'person_shots.json')['shots']['shot-question']
        self.assertEqual(person['endSec'], 2.8)
        self.assertIn('subtitleAccuracy', person['requiredChecks'])
        by_frame = {sample['frame']: Path(sample['path']) for sample in person['sampleFrames']}
        for caption_boundary in (2, 3, 29, 30):
            self.assertTrue(by_frame[caption_boundary].is_file())


if __name__ == '__main__':
    unittest.main()
