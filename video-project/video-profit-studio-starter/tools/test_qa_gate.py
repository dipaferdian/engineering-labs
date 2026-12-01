import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("qa_gate", Path(__file__).with_name("qa_gate.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
POLICY = json.loads((ROOT / "qa-policy.json").read_text(encoding="utf-8"))
TEMPLATE = json.loads((ROOT / "reports/review-template.json").read_text(encoding="utf-8"))


def valid():
    r = json.loads(json.dumps(TEMPLATE))
    r.update(actualMp4Reviewed=True, visualEvidenceInspected=True, narrationRecorded=True,
             wordTimingVerified=True, noOffTargetPointers=True, factualClaimsVerified=True,
             mediaRightsReviewed=True, noBlockingAudioOrVisualDefects=True, unverified=[], issues=[])
    r["scores"] = dict.fromkeys(POLICY["weights"], 90)
    return r


class TestQA(unittest.TestCase):
    def test_blank_is_blocked(self):
        self.assertEqual(m.decision(TEMPLATE, POLICY)["status"], "BLOCKED")

    def test_good_video_requires_human_approval(self):
        self.assertEqual(m.decision(valid(), POLICY)["status"], "READY_FOR_HUMAN_REVIEW")

    def test_real_human_approval_passes(self):
        r = valid(); r["humanApproval"] = True
        self.assertEqual(m.decision(r, POLICY)["status"], "PASS")

    def test_fixable_quality_issue_can_improve(self):
        r = valid(); r["scores"]["pacing_and_editing"] = 30
        r["scores"]["storytelling"] = 50
        self.assertEqual(m.decision(r, POLICY)["status"], "IMPROVE")

    def test_missing_audio_blocks(self):
        r = valid(); r["narrationRecorded"] = False
        self.assertEqual(m.decision(r, POLICY)["status"], "BLOCKED")

    def test_regression_blocks(self):
        r = valid(); r["previousOverallScore"] = 94
        self.assertEqual(m.decision(r, POLICY)["status"], "BLOCKED")

    def test_person_shot_requires_real_review_evidence_before_approval(self):
        report = valid()
        checks = {'shot-person': ['identity', 'usageRights', 'subtitleAccuracy']}
        self.assertEqual(m.decision(report, POLICY, checks)['status'], 'BLOCKED')
        report['personShotReviews'] = {'shot-person': {
            'identity': True, 'usageRights': True, 'subtitleAccuracy': True,
            'evidence': 'Synthetic citation for the report-structure test.',
        }}
        self.assertEqual(m.decision(report, POLICY, checks)['status'], 'READY_FOR_HUMAN_REVIEW')
        del report['personShotReviews']['shot-person']['evidence']
        self.assertEqual(m.decision(report, POLICY, checks)['status'], 'BLOCKED')

    def test_revision_limit_blocks(self):
        r = valid(); r["revision"] = 3; r["scores"] = dict.fromkeys(POLICY["weights"], 70)
        self.assertEqual(m.decision(r, POLICY)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
