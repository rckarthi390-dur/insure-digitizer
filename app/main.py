from fastapi import FastAPI

from app.schemas import PolicyInput, ValidationResponse
from app.validators import get_policy_warnings

APP_VERSION = "0.1.0"

app = FastAPI(
    title="Insure Digitizer - Policy JSON Validator API",
    version=APP_VERSION,
)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status and version."""
    return {"status": "ok", "version": APP_VERSION}


@app.post("/api/v1/policies/validate", response_model=ValidationResponse)
def validate_policy(policy: PolicyInput) -> ValidationResponse:
    """Validate and normalize a policy JSON payload and return any warnings."""
    warnings = get_policy_warnings(policy)
    return ValidationResponse(
        valid=True,
        normalized_policy=policy,
        warnings=warnings,
    )
