from typing import Annotated, Literal, Self
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Digest = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Status = Literal["VERIFIED", "REQUIRES_REVIEW", "REJECTED"]
CheckCode = Literal["STATEMENT", "DOMAIN", "ANSWER", "SUBSTITUTION", "STEPS", "RUBRIC"]
CheckStatus = Literal["PASSED", "FAILED", "UNSUPPORTED"]
CHECK_CODES: tuple[CheckCode, ...] = ("STATEMENT", "DOMAIN", "ANSWER", "SUBSTITUTION", "STEPS", "RUBRIC")


def aggregate(statuses: list[Status]) -> Status:
    if "REJECTED" in statuses:
        return "REJECTED"
    return "VERIFIED" if statuses and all(s == "VERIFIED" for s in statuses) else "REQUIRES_REVIEW"


class MathCheck(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    code: CheckCode
    status: CheckStatus
    detail: str = Field(min_length=1, max_length=250)


class QuestionResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    question_id: str = Field(pattern=r"^[0-9a-f-]{36}$")
    number: int = Field(ge=1, le=30)
    content_hash: Digest
    status: Status
    computed_answer: str = Field(min_length=1, max_length=300)
    checks: list[MathCheck] = Field(min_length=6, max_length=6)

    @model_validator(mode="after")
    def consistent_status(self) -> Self:
        if tuple(c.code for c in self.checks) != CHECK_CODES:
            raise ValueError("Missing, duplicate or reordered checks")
        mapping: dict[CheckStatus, Status] = {"PASSED": "VERIFIED", "FAILED": "REJECTED", "UNSUPPORTED": "REQUIRES_REVIEW"}
        if self.status != aggregate([mapping[c.status] for c in self.checks]):
            raise ValueError("Checks do not support the declared status")
        return self
