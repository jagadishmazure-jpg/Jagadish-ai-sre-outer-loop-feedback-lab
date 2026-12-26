import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from ai_sre_outer_loop_feedback.core import (
    ChangeRequest, demo_profiles, postmortem_actions, score_change,
    update_fragility)

p = demo_profiles()
checks = []
blocked = score_change(p["checkout-api"], ChangeRequest(
    "checkout-api", "risky", files_changed=12,
    patterns=["retry_without_backoff", "hot_path_change"], test_coverage=0.4))
checks.append(("fragile risky change blocks", blocked.decision == "block"))
allowed = score_change(p["catalogue-api"], ChangeRequest(
    "catalogue-api", "safe", files_changed=2, test_coverage=0.9,
    canary_plan=True, rollback_plan=True))
checks.append(("sturdy safe change allows", allowed.decision == "allow"))
checks.append(("reasons explain the score", len(blocked.reasons) >= 4))
checks.append(("incidents raise fragility",
               update_fragility(p["catalogue-api"], 2).fragility
               > p["catalogue-api"].fragility))
checks.append(("postmortem produces actions",
               len(postmortem_actions({"service": "s", "change_related": True})) == 1))
for name, ok in checks:
    print(f"{'PASS' if ok else 'FAIL'}: {name}")
print("PASS" if all(ok for _, ok in checks) else "FAIL")
sys.exit(0 if all(ok for _, ok in checks) else 1)
