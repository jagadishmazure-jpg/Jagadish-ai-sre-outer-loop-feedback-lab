"""Production knowledge flowing back into pull-request / change decisions.

Fictional, offline, standard library only. A service profile carries what
production has taught us: fragility, past incidents, blast radius, and SLO
burn. A proposed change is scored against that knowledge and the gate
returns allow, warn, or block with plain-English reasons, so prevention
happens before ship instead of response after failure.
"""
from dataclasses import dataclass, field

RISKY_PATTERNS = {
    "schema_migration": 14,
    "retry_without_backoff": 12,
    "unbounded_query": 12,
    "config_change": 8,
    "dependency_upgrade": 8,
    "hot_path_change": 10,
    "feature_flag_flip": 6,
}


@dataclass
class ServiceProfile:
    name: str
    fragility: float          # 0.0 sturdy .. 1.0 fragile under load
    past_incidents: int       # incidents in the recent window
    blast_radius: int         # downstream services affected if this fails
    slo_burn: float = 0.0     # fraction of error budget burned, 0..1+

    def __post_init__(self):
        if not 0.0 <= self.fragility <= 1.0:
            raise ValueError("fragility must be between 0 and 1")
        if self.past_incidents < 0 or self.blast_radius < 0:
            raise ValueError("counts cannot be negative")


@dataclass
class ChangeRequest:
    service: str
    title: str
    files_changed: int = 1
    patterns: list = field(default_factory=list)
    test_coverage: float = 0.8     # 0..1 for the touched code
    canary_plan: bool = False
    rollback_plan: bool = False


@dataclass
class GateDecision:
    decision: str             # allow | warn | block
    score: int                # 0..100 change risk
    reasons: list


def score_change(profile: ServiceProfile, change: ChangeRequest) -> GateDecision:
    """Score a change against production knowledge; explain every point."""
    if change.service != profile.name:
        raise ValueError("change service does not match profile")
    score = 0
    reasons = []

    fragility_points = round(profile.fragility * 30)
    if fragility_points:
        score += fragility_points
        reasons.append(f"service fragility {profile.fragility:.2f} adds {fragility_points}")

    incident_points = min(profile.past_incidents * 4, 20)
    if incident_points:
        score += incident_points
        reasons.append(f"{profile.past_incidents} past incidents add {incident_points}")

    blast_points = min(profile.blast_radius * 2, 16)
    if blast_points:
        score += blast_points
        reasons.append(f"blast radius {profile.blast_radius} services adds {blast_points}")

    if profile.slo_burn >= 0.8:
        score += 10
        reasons.append("error budget nearly exhausted adds 10")
    elif profile.slo_burn >= 0.5:
        score += 5
        reasons.append("error budget half burned adds 5")

    for pattern in change.patterns:
        points = RISKY_PATTERNS.get(pattern, 5)
        score += points
        reasons.append(f"risky pattern {pattern} adds {points}")

    if change.files_changed > 20:
        score += 8
        reasons.append("large change over 20 files adds 8")
    elif change.files_changed > 8:
        score += 4
        reasons.append("change over 8 files adds 4")

    if change.test_coverage < 0.5:
        score += 10
        reasons.append("test coverage below 50 percent adds 10")
    elif change.test_coverage < 0.75:
        score += 5
        reasons.append("test coverage below 75 percent adds 5")

    if change.canary_plan:
        score -= 8
        reasons.append("canary plan subtracts 8")
    if change.rollback_plan:
        score -= 6
        reasons.append("rollback plan subtracts 6")

    score = max(0, min(100, score))
    if score >= 65:
        decision = "block"
    elif score >= 35:
        decision = "warn"
    else:
        decision = "allow"
    return GateDecision(decision=decision, score=score, reasons=reasons)


def update_fragility(profile: ServiceProfile, new_incidents: int,
                     quiet_days: int = 0) -> ServiceProfile:
    """Feedback signal: incidents raise fragility, quiet time decays it."""
    fragility = profile.fragility + 0.08 * new_incidents - 0.01 * quiet_days
    fragility = max(0.0, min(1.0, round(fragility, 3)))
    return ServiceProfile(
        name=profile.name,
        fragility=fragility,
        past_incidents=profile.past_incidents + new_incidents,
        blast_radius=profile.blast_radius,
        slo_burn=profile.slo_burn,
    )


def postmortem_actions(incident: dict) -> list:
    """Turn a postmortem into tracked outer-loop actions."""
    actions = []
    service = incident.get("service", "unknown-service")
    if incident.get("change_related"):
        actions.append(f"add risky-pattern rule for {service} change gate")
    if incident.get("missing_test"):
        actions.append(f"add regression test covering {incident['missing_test']}")
    if incident.get("slow_detection"):
        actions.append(f"add early-warning alert for {service}")
    if incident.get("blast_radius_surprise"):
        actions.append(f"update blast-radius map for {service}")
    if not actions:
        actions.append(f"record lessons for {service} in production knowledge store")
    return actions


def demo_profiles():
    return {
        "checkout-api": ServiceProfile("checkout-api", 0.85, 6, 9, slo_burn=0.9),
        "catalogue-api": ServiceProfile("catalogue-api", 0.25, 1, 3, slo_burn=0.2),
        "report-worker": ServiceProfile("report-worker", 0.55, 3, 2, slo_burn=0.6),
    }
