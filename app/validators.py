from datetime import date

from app.schemas import PolicyInput


def get_policy_warnings(policy: PolicyInput) -> list[str]:
    """Return non-blocking warnings for an already-validated policy."""
    warnings: list[str] = []
    days_remaining = (policy.end_date - date.today()).days

    if days_remaining < 0:
        warnings.append("Policy has already expired.")
    elif days_remaining <= 30:
        warnings.append(f"Policy expires in {days_remaining} days (within 30 days).")

    return warnings
