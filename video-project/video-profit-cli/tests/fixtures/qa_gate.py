#!/usr/bin/env python3
"""Deterministic local review gate for an independently authored video QA report.

This is a DECISION CHECKER, not an AI video reviewer. It does not see pixels
or hear audio. It refuses to approve incomplete evidence.
"""
import argparse
import json
from pathlib import Path

FIELDS = {
    "actual_mp4_reviewed": "actualMp4Reviewed",
    "visual_evidence_inspected": "visualEvidenceInspected",
    "narration_recorded_if_script_uses_voice": "narrationRecorded",
    "word_timing_verified_if_synchronized_callouts": "wordTimingVerified",
    "no_off_target_pointers": "noOffTargetPointers",
    "factual_claims_verified": "factualClaimsVerified",
    "media_rights_reviewed": "mediaRightsReviewed",
    "no_blocking_audio_or_visual_defects": "noBlockingAudioOrVisualDefects",
    "human_approval": "humanApproval",
}


def decision(review, policy):
    """Return PASS, READY_FOR_HUMAN_REVIEW, IMPROVE or BLOCKED.

    Editorial evidence is asserted by an independent reviewer, not inferred here.
    """
    scores = review.get("scores", {})
    weights = policy["weights"]
    missing = [key for key in weights if not isinstance(scores.get(key), (int, float)) or isinstance(scores.get(key), bool) or not 0 <= scores[key] <= 100]
    score = None if missing else round(sum(scores[k] * w for k, w in weights.items()), 2)
    issues = review.get("issues", [])
    critical = [i for i in issues if i.get("severity", "").upper() in {"BLOCKER", "P0", "CRITICAL"}]
    unverified = review.get("unverified", [])
    revision = review.get("revision", 0)
    blockers = []
    if missing:
        blockers.append("scores missing or invalid: " + ", ".join(missing))
    for gate in policy["hardGates"]:
        if gate == "human_approval":
            continue  # Requested separately after objective review passes.
        k = FIELDS[gate]
        if review.get(k) is not True:
            blockers.append("hard gate not verified: " + gate)
    if unverified:
        blockers.append("unverified evidence: " + "; ".join(str(i) for i in unverified))
    if len(critical) > policy["maxCriticalFindings"]:
        blockers.append(f"critical issues: {len(critical)}")
    prev = review.get("previousOverallScore")
    if score is not None and isinstance(prev, (int, float)) and score < prev and not policy["allowScoreRegression"]:
        return {"status": "BLOCKED", "reason": "Quality regressed; revert or escalate", "overallScore": score, "blockers": blockers}

    # Never mark the technical video acceptable without evidence, and never
    # treat an AI agent's claim of human approval as genuine authorization.
    if score is not None and score >= policy["minimumOverallScore"] and not blockers:
        if review.get("humanApproval") is True:
            return {"status": "PASS", "overallScore": score, "blockers": []}
        return {"status": "READY_FOR_HUMAN_REVIEW", "overallScore": score, "blockers": ["human_approval pending"]}

    # Missing true inputs cannot be cured by a code-only 'fixer'.
    nonrepairable = {"narration_recorded_if_script_uses_voice", "word_timing_verified_if_synchronized_callouts", "factual_claims_verified", "media_rights_reviewed"}
    if any(not review.get(FIELDS[k], False) for k in nonrepairable) or unverified or missing:
        return {"status": "BLOCKED", "overallScore": score, "blockers": blockers, "reason": "Requires verified inputs or editorial review"}
    if revision >= policy["maxRevisions"]:
        return {"status": "BLOCKED", "overallScore": score, "blockers": blockers, "reason": "Maximum revisions reached"}
    if score is not None and isinstance(prev, (int, float)) and score - prev < policy["minimumScoreImprovementForAnotherIteration"]:
        return {"status": "BLOCKED", "overallScore": score, "blockers": blockers, "reason": "Insufficient quality improvement"}
    return {"status": "IMPROVE", "overallScore": score, "blockers": blockers, "reason": "One focused repair iteration permitted"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--review", required=True)
    parser.add_argument("--policy", default="qa-policy.json")
    args = parser.parse_args()
    with open(args.review, encoding="utf-8") as fp:
        review = json.load(fp)
    with open(args.policy, encoding="utf-8") as fp:
        policy = json.load(fp)
    result = decision(review, policy)
    print(json.dumps(result, indent=2))
    # Fail closed on any non-passing decision; parent decides next step.
    return 0 if result["status"] in {"PASS", "READY_FOR_HUMAN_REVIEW"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
