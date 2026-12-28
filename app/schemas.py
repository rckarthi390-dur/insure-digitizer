from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class PolicyType(str, Enum):
    """Supported insurance policy categories."""

    HEALTH = "HEALTH"
    MOTOR = "MOTOR"
    TERM_LIFE = "TERM_LIFE"
    PROPERTY = "PROPERTY"


class Nominee(BaseModel):
    """Policy nominee details."""

    name: str = Field(min_length=1)
    relationship: str = Field(min_length=1)
    share_percent: Decimal = Field(gt=Decimal("0"), le=Decimal("100"), allow_inf_nan=False)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, v: object) -> object:
        if isinstance(v, str):
            return " ".join(v.split())
        return v

    @field_validator("relationship", mode="before")
    @classmethod
    def normalize_relationship(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip().upper()
        return v


class PolicyInput(BaseModel):
    """Incoming policy payload for validation and normalization."""

    model_config = ConfigDict(extra="forbid")

    policy_number: str = Field(pattern=r"^POL-\d{4}-\d{4}$")
    insurer_name: str = Field(min_length=1)
    holder_name: str = Field(min_length=1)
    policy_type: PolicyType
    start_date: date
    end_date: date
    sum_insured: Decimal = Field(gt=Decimal("0"), allow_inf_nan=False)
    premium_amount: Decimal = Field(gt=Decimal("0"), allow_inf_nan=False)
    currency: str = Field(default="INR", pattern=r"^[A-Z]{3}$")
    nominees: list[Nominee] = Field(min_length=1)

    @field_validator("policy_number", mode="before")
    @classmethod
    def normalize_policy_number(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip().upper()
        return v

    @field_validator("insurer_name", mode="before")
    @classmethod
    def trim_insurer_name(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("holder_name", mode="before")
    @classmethod
    def normalize_holder_name(cls, v: object) -> object:
        if isinstance(v, str):
            return " ".join(v.split())
        return v

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip().upper()
        return v

    @model_validator(mode="after")
    def validate_cross_field_rules(self) -> Self:
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be strictly after start_date")

        if self.premium_amount >= self.sum_insured:
            raise ValueError("premium_amount must be strictly less than sum_insured")

        total_share = sum(
            (nominee.share_percent for nominee in self.nominees),
            Decimal("0"),
        )
        if total_share != Decimal("100"):
            raise ValueError(
                f"Sum of nominees' share_percent must equal exactly 100 (got {total_share})"
            )

        return self


class ValidationResponse(BaseModel):
    """API response returned after validating a policy payload."""

    valid: bool
    normalized_policy: PolicyInput
    warnings: list[str] = Field(default_factory=list)
