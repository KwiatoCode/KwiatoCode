from typing import Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, field_validator
from app.validation.models import Digest


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    confirmed: Literal[True]
    expected_hash: Digest

    @field_validator("confirmed", mode="before")
    @classmethod
    def explicit_confirmation(cls, value: object) -> bool:
        if value is not True:
            raise ValueError("Explicit confirmation required")
        return True


class ApprovalRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["approval-v1"]
    status: Literal["APPROVED"]
    reviewer: Literal["LOCAL_TUTOR"]
    approved_at: AwareDatetime
    content_hash: Digest
