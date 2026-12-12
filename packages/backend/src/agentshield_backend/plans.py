"""Subscription plans and usage limits.

This is the billing scaffold: plans and quotas are enforced so the product can
meter usage, but no payment provider is wired up. Card payments (e.g. Stripe)
need merchant credentials and are an external integration step.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    key: str
    name: str
    price_inr: str
    max_agents: int | None
    max_assessments_per_month: int | None
    includes: list[str]


PLANS: dict[str, Plan] = {
    "free": Plan(
        key="free",
        name="Free",
        price_inr="₹0",
        max_agents=1,
        max_assessments_per_month=10,
        includes=["One agent", "Limited monthly assessments", "Basic attack library"],
    ),
    "developer": Plan(
        key="developer",
        name="Developer",
        price_inr="₹999–₹1,999 / month",
        max_agents=5,
        max_assessments_per_month=200,
        includes=["Multiple agents", "Expanded library", "History", "GitHub integration"],
    ),
    "team": Plan(
        key="team",
        name="Team",
        price_inr="₹4,999–₹9,999 / month",
        max_agents=20,
        max_assessments_per_month=1000,
        includes=["Collaboration", "Custom attack cases", "Scheduled assessments", "Advanced analytics"],
    ),
    "enterprise": Plan(
        key="enterprise",
        name="Enterprise",
        price_inr="Custom",
        max_agents=None,
        max_assessments_per_month=None,
        includes=["Self-hosting", "Private attack libraries", "RBAC", "Audit logs", "Support"],
    ),
}

DEFAULT_PLAN = "free"


def get_plan(key: str) -> Plan:
    return PLANS.get(key, PLANS[DEFAULT_PLAN])
