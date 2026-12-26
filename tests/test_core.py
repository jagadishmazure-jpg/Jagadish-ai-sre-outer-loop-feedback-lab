import pytest
from ai_sre_outer_loop_feedback.core import (
    ChangeRequest, ServiceProfile, demo_profiles, postmortem_actions,
    score_change, update_fragility,
)

P = demo_profiles()

def test_fragile_risky_change_blocks():
    d = score_change(P["checkout-api"], ChangeRequest(
        "checkout-api", "retry change", files_changed=12,
        patterns=["retry_without_backoff", "hot_path_change"],
        test_coverage=0.4))
    assert d.decision == "block" and d.score >= 65

def test_sturdy_small_change_allows():
    d = score_change(P["catalogue-api"], ChangeRequest(
        "catalogue-api", "copy fix", files_changed=2, test_coverage=0.9,
        canary_plan=True, rollback_plan=True))
    assert d.decision == "allow"

def test_medium_change_warns():
    d = score_change(P["report-worker"], ChangeRequest(
        "report-worker", "config tweak", files_changed=3,
        patterns=["config_change"], test_coverage=0.8))
    assert d.decision == "warn"

def test_reasons_explain_score():
    d = score_change(P["checkout-api"], ChangeRequest(
        "checkout-api", "x", patterns=["schema_migration"]))
    assert any("fragility" in r for r in d.reasons)
    assert any("schema_migration" in r for r in d.reasons)

def test_canary_and_rollback_reduce_score():
    base = ChangeRequest("report-worker", "x", patterns=["config_change"])
    safer = ChangeRequest("report-worker", "x", patterns=["config_change"],
                          canary_plan=True, rollback_plan=True)
    assert score_change(P["report-worker"], safer).score < \
        score_change(P["report-worker"], base).score

def test_unknown_pattern_still_scores():
    d = score_change(P["catalogue-api"], ChangeRequest(
        "catalogue-api", "x", patterns=["brand_new_pattern"]))
    assert any("brand_new_pattern" in r for r in d.reasons)

def test_service_mismatch_rejected():
    with pytest.raises(ValueError):
        score_change(P["catalogue-api"], ChangeRequest("checkout-api", "x"))

def test_invalid_fragility_rejected():
    with pytest.raises(ValueError):
        ServiceProfile("s", 1.5, 0, 0)

def test_negative_counts_rejected():
    with pytest.raises(ValueError):
        ServiceProfile("s", 0.5, -1, 0)

def test_score_clamped_to_100():
    d = score_change(P["checkout-api"], ChangeRequest(
        "checkout-api", "huge", files_changed=99,
        patterns=list(["schema_migration", "retry_without_backoff",
                       "unbounded_query", "hot_path_change"]),
        test_coverage=0.0))
    assert d.score == 100

def test_score_never_negative():
    sturdy = ServiceProfile("s", 0.0, 0, 0)
    d = score_change(sturdy, ChangeRequest(
        "s", "tiny", test_coverage=1.0, canary_plan=True, rollback_plan=True))
    assert d.score == 0 and d.decision == "allow"

def test_slo_burn_raises_score():
    calm = ServiceProfile("s", 0.3, 1, 2, slo_burn=0.1)
    burning = ServiceProfile("s", 0.3, 1, 2, slo_burn=0.95)
    c = ChangeRequest("s", "x")
    assert score_change(burning, c).score > score_change(calm, c).score

def test_large_change_scores_more_than_small():
    small = ChangeRequest("catalogue-api", "x", files_changed=2)
    large = ChangeRequest("catalogue-api", "x", files_changed=30)
    assert score_change(P["catalogue-api"], large).score > \
        score_change(P["catalogue-api"], small).score

def test_low_coverage_scores_more():
    low = ChangeRequest("catalogue-api", "x", test_coverage=0.3)
    high = ChangeRequest("catalogue-api", "x", test_coverage=0.95)
    assert score_change(P["catalogue-api"], low).score > \
        score_change(P["catalogue-api"], high).score

def test_incidents_raise_fragility():
    updated = update_fragility(P["catalogue-api"], new_incidents=2)
    assert updated.fragility > P["catalogue-api"].fragility
    assert updated.past_incidents == P["catalogue-api"].past_incidents + 2

def test_quiet_days_decay_fragility():
    updated = update_fragility(P["checkout-api"], new_incidents=0, quiet_days=10)
    assert updated.fragility < P["checkout-api"].fragility

def test_fragility_clamped():
    updated = update_fragility(P["checkout-api"], new_incidents=50)
    assert updated.fragility == 1.0

def test_postmortem_change_related_action():
    actions = postmortem_actions({"service": "checkout-api", "change_related": True})
    assert any("change gate" in a for a in actions)

def test_postmortem_missing_test_action():
    actions = postmortem_actions({"service": "s", "missing_test": "retry storm"})
    assert any("retry storm" in a for a in actions)

def test_postmortem_default_action():
    actions = postmortem_actions({"service": "s"})
    assert len(actions) == 1 and "knowledge store" in actions[0]

def test_postmortem_multiple_actions():
    actions = postmortem_actions({"service": "s", "change_related": True,
                                  "slow_detection": True,
                                  "blast_radius_surprise": True})
    assert len(actions) == 3

def test_demo_profiles_present():
    assert set(P) == {"checkout-api", "catalogue-api", "report-worker"}
