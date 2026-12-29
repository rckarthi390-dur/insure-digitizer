import logging

from fastapi import FastAPI

from app.config import settings
from app.errors import register_error_handlers
from app.middleware import register_request_logging
from app.schemas import PolicyInput, ValidationResponse
from app.validators import get_policy_warnings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)
register_error_handlers(app)
register_request_logging(app)


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return service health status and version."""
    return {"status": "ok", "version": settings.app_version}


@app.post("/api/v1/policies/validate", response_model=ValidationResponse)
def validate_policy(policy: PolicyInput) -> ValidationResponse:
    """Validate and normalize a policy JSON payload and return any warnings."""
    warnings = get_policy_warnings(policy)
    return ValidationResponse(
        valid=True,
        normalized_policy=policy,
        warnings=warnings,
    )
