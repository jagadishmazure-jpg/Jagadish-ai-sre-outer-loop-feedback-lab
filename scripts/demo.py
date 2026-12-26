import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from ai_sre_outer_loop_feedback.core import (
    ChangeRequest, demo_profiles, postmortem_actions, score_change)

profiles = demo_profiles()
changes = [
    ChangeRequest("checkout-api", "add retries to payment call",
                  files_changed=12,
                  patterns=["retry_without_backoff", "hot_path_change"],
                  test_coverage=0.4),
    ChangeRequest("report-worker", "tune batch config", files_changed=3,
                  patterns=["config_change"], test_coverage=0.8),
    ChangeRequest("catalogue-api", "fix product copy", files_changed=2,
                  test_coverage=0.9, canary_plan=True, rollback_plan=True),
]
for change in changes:
    d = score_change(profiles[change.service], change)
    print(f"{change.service}: {change.title}")
    print(f"  decision={d.decision} score={d.score}/100")
    for reason in d.reasons:
        print(f"  - {reason}")
print("Postmortem to code:")
for action in postmortem_actions({"service": "checkout-api",
                                  "change_related": True,
                                  "missing_test": "retry storm under load",
                                  "slow_detection": True}):
    print(f"  * {action}")
