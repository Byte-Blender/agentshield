"""Subscription plans.

Informational only: no limits are enforced. The tiers describe product
features for future billing; assessments and agents are uncapped.
Card payments (e.g. Stripe) need merchant credentials and are an external
integration step.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Plan:
    key: str
    name: str
    price_inr: str
    includes: list[str]


PLANS: dict[str, Plan] = {
    "free": Plan(
        key="free",
        name="Free",
        price_inr="₹0",
        includes=["Full attack library", "Markdown and PDF reports", "Unlimited agents and assessments"],
    ),
    "developer": Plan(
        key="developer",
        name="Developer",
        price_inr="₹999–₹1,999 / month",
        includes=["GitHub integration", "History and regression checks"],
    ),
    "team": Plan(
        key="team",
        name="Team",
        price_inr="₹4,999–₹9,999 / month",
        includes=["Collaboration", "Custom attack cases", "Scheduled assessments", "Advanced analytics"],
    ),
    "enterprise": Plan(
        key="enterprise",
        name="Enterprise",
        price_inr="Custom",
        includes=["Self-hosting", "Private attack libraries", "RBAC", "Audit logs", "Support"],
    ),
}

DEFAULT_PLAN = "free"


def get_plan(key: str) -> Plan:
    return PLANS.get(key, PLANS[DEFAULT_PLAN])
