from datetime import date

from app.config import settings
from app.schemas import PolicyInput


def get_policy_warnings(policy: PolicyInput) -> list[str]:
    """Return non-blocking warnings for an already-validated policy."""
    warnings: list[str] = []
    days_remaining = (policy.end_date - date.today()).days
    warning_days = settings.expiry_warning_days

    if days_remaining < 0:
        warnings.append("Policy has already expired.")
    elif days_remaining <= warning_days:
        warnings.append(
            f"Policy expires in {days_remaining} days (within {warning_days} days)."
        )

    return warnings
