#!/usr/bin/env python3
"""Minimal regression tests for validation contracts."""
import tempfile
import unittest
from pathlib import Path
import json
from validate import validate_project
from testing_fixtures import copy_demo_project


class TestContracts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / 'project'
        copy_demo_project(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def edit(self, basename, fn):
        path = self.root / 'data' / 'demo' / (basename + '.json')
        data = json.loads(path.read_text(encoding='utf-8'))
        fn(data)
        path.write_text(json.dumps(data), encoding='utf-8')

    def test_valid_demo(self):
        errors, warnings = validate_project(self.root)
        self.assertEqual(errors, [])
        self.assertTrue(any('illustrative' in w for w in warnings))

    def test_rejects_missing_target(self):
        self.edit('overlays', lambda o: o['cues'][0].update(targetObjectId='does-not-exist'))
        errors, _ = validate_project(self.root)
        self.assertTrue(any('not visible' in e for e in errors))

    def test_rejects_off_timing(self):
        self.edit('overlays', lambda o: o['cues'][0].update(startSec=o['cues'][0]['startSec'] + 0.2))
        errors, _ = validate_project(self.root)
        self.assertTrue(any('not word start' in e for e in errors))

    def test_rejects_missing_asset(self):
        self.edit('storyboard', lambda o: o['shots'][0].update(assetPath='placeholders/missing.svg'))
        errors, _ = validate_project(self.root)
        self.assertTrue(any('missing asset' in e for e in errors))

    def test_rejects_schema_violation(self):
        self.edit('overlays', lambda o: o['cues'][0].update(type='not-real'))
        errors, _ = validate_project(self.root)
        self.assertTrue(any('not-real' in e for e in errors))

    def test_rejects_missing_required_field_without_crashing(self):
        self.edit('timing', lambda data: data.pop('fps'))
        errors, _ = validate_project(self.root)
        self.assertTrue(any("'fps' is a required property" in error for error in errors))

    def test_rejects_malformed_json(self):
        (self.root / 'data/demo/storyboard.json').write_text('{', encoding='utf-8')
        errors, _ = validate_project(self.root)
        self.assertTrue(any('storyboard: cannot load/validate' in error for error in errors))


if __name__ == '__main__':
    unittest.main()
