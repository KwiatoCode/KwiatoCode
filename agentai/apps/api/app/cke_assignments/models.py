"""Teacher-reviewed assignments, separate from mathematical VERIFIED status."""
from datetime import date, datetime
from fractions import Fraction
import re
from typing import Annotated, Literal, Self
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, AfterValidator, model_validator, field_validator
from app.cke_bank.models import Digest, Snapshot

SCHEMA: Literal["cke-assignment-v1"] = "cke-assignment-v1"

def text(value: str) -> str:
    if any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise ValueError("Control characters")
    return value.strip()

Text = Annotated[str, AfterValidator(text)]

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


def normalized(mode: str, value: str) -> str:
    value = value.strip().upper().replace(" ", "")
    if mode == "CHOICE" and re.fullmatch("[ABCD]", value):
        return value
    if mode == "TRUE_FALSE" and re.fullmatch("[PF]{2,4}", value):
        return value
    if mode == "NUMBER" and re.fullmatch(r"[+-]?[0-9]{1,12}(?:[.,][0-9]{1,12}|/[+-]?[0-9]{1,12})?", value):
        try:
            return str(Fraction(*map(int, value.split("/")))) if "/" in value else str(Fraction(value.replace(",", ".")))
        except (ValueError, ZeroDivisionError):
            pass
    raise ValueError("Unrecognized exact answer")

class Rule(Strict):
    task_id: Digest
    max_points: int = Field(ge=1, le=20)
    mode: Literal["MANUAL", "CHOICE", "NUMBER", "TRUE_FALSE"] = "MANUAL"
    expected: Text = Field(default="", max_length=120)
    key_reviewed: bool = False
    statement: Text = Field(default="", max_length=4000)
    hints: list[Annotated[Text, Field(min_length=1, max_length=1000)]] = Field(default_factory=list, max_length=3)
    solution: Text = Field(default="", max_length=4000)
    topics: list[Annotated[Text, Field(min_length=1, max_length=100)]] = Field(default_factory=list, max_length=13)

    @model_validator(mode="after")
    def key(self) -> Self:
        if len(set(self.hints)) != len(self.hints) or len(set(self.topics)) != len(self.topics):
            raise ValueError("Duplicate labels")
        if self.mode == "MANUAL":
            if self.expected or self.key_reviewed:
                raise ValueError("Manual tasks have no machine key")
        elif not self.key_reviewed:
            raise ValueError("Review the key")
        else:
            normalized(self.mode, self.expected)
        return self

class Reviewed(Strict):
    confirm_review: bool

    @field_validator("confirm_review")
    @classmethod
    def confirmed(cls, value: bool) -> bool:
        if value is not True:
            raise ValueError("Review required")
        return value

class Assign(Reviewed):
    request_id: UUID = Field(strict=False)
    set_id: UUID = Field(strict=False)
    student_id: UUID = Field(strict=False)
    expected_hash: Digest
    instructions: Text = Field(default="", max_length=1500)
    due_date: date | None = Field(default=None, strict=False)
    rules: list[Rule] = Field(min_length=1, max_length=50)
    ai_enabled: bool = False

class Action(Strict):
    request_id: UUID = Field(strict=False)
    version: int = Field(ge=1)
    action: Literal["answer", "hint", "check", "submit", "ai_hint"]
    task_id: Digest | None = None
    answer: Text = Field(default="", max_length=3000)
    confirm_paid: bool = False

class Mark(Strict):
    task_id: Digest
    points: int = Field(ge=0, le=20)
    feedback: Text = Field(default="", max_length=2000)

class Grade(Reviewed):
    request_id: UUID = Field(strict=False)
    version: int = Field(ge=1)
    marks: list[Mark] = Field(min_length=1, max_length=50)
    feedback: Text = Field(default="", max_length=3000)

class ResponseState(Strict):
    answer: str = Field(default="", max_length=3000)
    saved_at: datetime | None = None
    hints: list[int] = Field(default_factory=list, max_length=3)
    checks: int = Field(default=0, ge=0, le=3)
    check_result: Literal["NOT_CHECKED", "MATCH", "NO_MATCH", "UNRECOGNIZED"] = "NOT_CHECKED"

class Stored(Strict):
    schema_version: Literal["cke-assignment-v1"] = SCHEMA
    version: int = Field(ge=1)
    state: Literal["ASSIGNED", "IN_PROGRESS", "SUBMITTED", "GRADED"]
    set_id: UUID
    source_hash: Digest
    assign_hash: Digest
    snapshot: Snapshot
    instructions: str = Field(max_length=1500)
    due_date: date | None
    rules: list[Rule] = Field(min_length=1, max_length=50)
    ai_enabled: bool
    responses: dict[str, ResponseState]
    operations: dict[str, str] = Field(default_factory=dict, max_length=1000)
    submitted_at: datetime | None = None
    graded_at: datetime | None = None
    marks: list[Mark] = Field(default_factory=list, max_length=50)
    feedback: str = Field(default="", max_length=3000)
    ai_pending: str | None = None
    ai_status: Literal["NONE", "PENDING", "COMPLETE", "FAILED", "UNKNOWN", "OVERRUN"] = "NONE"

    @model_validator(mode="after")
    def coherent(self) -> Self:
        ids = [t.id for t in self.snapshot.tasks]
        if len(set(ids)) != len(ids) or [r.task_id for r in self.rules] != ids or set(self.responses) != set(ids):
            raise ValueError("Assignment references")
        docs = {d.id: d for d in self.snapshot.documents}
        for task, rule in zip(self.snapshot.tasks, self.rules):
            doc = docs.get(task.document_id)
            if doc is None or doc.kind != "ARKUSZ" or not task.page_start <= task.page_end <= len(doc.pages):
                raise ValueError("Source pages")
            hints = self.responses[task.id].hints
            if len(set(hints)) != len(hints) or any(i < 0 or i >= len(rule.hints) for i in hints):
                raise ValueError("Released hints")
        if self.state in {"SUBMITTED", "GRADED"} and self.submitted_at is None:
            raise ValueError("Missing submission")
        if self.state == "GRADED":
            if self.graded_at is None or [m.task_id for m in self.marks] != ids:
                raise ValueError("Missing grades")
            if any(m.points > r.max_points for m, r in zip(self.marks, self.rules)):
                raise ValueError("Invalid score")
        elif self.marks or self.graded_at or self.feedback:
            raise ValueError("Unpublished grades")
        return self
