from typing import Literal, Self
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.generation.schemas import Worksheet
from app.validation.models import Digest, QuestionResult, Status, aggregate


class ValidationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    worksheet: Worksheet


class MathReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["math-report-v1"]
    validator_version: Literal["linear-check-v1", "curriculum-check-v1", "exam-check-v1"]
    worksheet_hash: Digest
    status: Status
    approval_status: Literal["UNAPPROVED"]
    results: list[QuestionResult] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def consistent_results(self) -> Self:
        if self.status != aggregate([q.status for q in self.results]):
            raise ValueError("Results do not support report status")
        if len({q.question_id for q in self.results}) != len(self.results):
            raise ValueError("Duplicate result identity")
        if any(q.number != i for i, q in enumerate(self.results, 1)):
            raise ValueError("Unexpected result order")
        return self
