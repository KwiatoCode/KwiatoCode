from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AIPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["ai-policy-v1"]
    planned_provider: Literal["openai"]
    planned_model: str | None = Field(max_length=100, pattern=r"^[a-z0-9][a-z0-9._:-]*$")
    allow_paid_calls: Literal[False]
    currency: Literal["PLN"]
    operation_limit_grosz: int = Field(ge=0, le=100000)
    day_limit_grosz: int = Field(ge=0, le=1000000)
    month_limit_grosz: int = Field(ge=0, le=10000000)
    max_output_tokens: int = Field(ge=256, le=8192)
    timeout_seconds: int = Field(ge=5, le=120)
    max_retries: Literal[0]

    @field_validator("allow_paid_calls", mode="before")
    @classmethod
    def paid_disabled(cls, value: object) -> bool:
        if value is not False:
            raise ValueError("Paid calls are not available")
        return False

    @field_validator("max_retries", mode="before")
    @classmethod
    def retries_disabled(cls, value: object) -> int:
        if type(value) is not int or value != 0:
            raise ValueError("Retries are not available")
        return 0

    @model_validator(mode="after")
    def safe_plan(self) -> Self:
        if self.planned_model and self.planned_model.startswith("sk-"):
            raise ValueError("Do not put credentials in a model name")
        if not self.operation_limit_grosz <= self.day_limit_grosz <= self.month_limit_grosz:
            raise ValueError("Limits must satisfy operation <= day <= month")
        return self


class AIStatus(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["ai-status-v1"]
    stage: Literal["12a"]
    active_provider: Literal["mock"]
    integration_status: Literal["CONFIG_ONLY"]
    remote_calls_enabled: Literal[False]
    settings: AIPolicy
