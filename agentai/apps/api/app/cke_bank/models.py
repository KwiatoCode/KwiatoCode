"""Source references are not mathematical verification or teacher approval."""
from typing import Annotated, Literal, Self
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.cke.models import Plain, OfficialURL

Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]

class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class PageAsset(Strict):
    sha256: Digest
    size_bytes: int = Field(ge=100, le=4000000)

class Document(Strict):
    id: Digest
    title: Plain = Field(max_length=300)
    year: int = Field(ge=2002, le=2100)
    session: Plain = Field(max_length=100)
    formula: Literal["2002", "2015", "2023"]
    kind: Literal["ARKUSZ", "ZASADY"]
    source_url: OfficialURL
    landing_url: OfficialURL
    size_bytes: int = Field(ge=100, le=20000000)
    pages: list[PageAsset] = Field(min_length=1, max_length=150)
    warnings: list[str] = Field(max_length=30)

class Task(Strict):
    id: Digest
    document_id: Digest
    number: str = Field(pattern=r"^[0-9]{1,3}(?:\.[0-9]{1,3})?$")
    page_start: int = Field(ge=1, le=150)
    page_end: int = Field(ge=1, le=150)
    points: int | None = Field(ge=0, le=100)
    topics: list[str] = Field(max_length=13)
    text_excerpt: str = Field(max_length=1000)
    rules: list[Digest] = Field(max_length=10)
    classification_status: Literal["SUGGESTED", "UNCLASSIFIED"]

class Catalog(Strict):
    schema_version: Literal["cke-bank-v1"]
    documents: list[Document] = Field(min_length=1, max_length=2000)
    tasks: list[Task] = Field(min_length=1, max_length=50000)
    topics: list[str] = Field(min_length=1, max_length=13)

    @model_validator(mode="after")
    def references(self) -> Self:
        docs = {d.id: d for d in self.documents}
        if len(docs) != len(self.documents) or len({t.id for t in self.tasks}) != len(self.tasks):
            raise ValueError("Duplicate identities")
        for task in self.tasks:
            doc = docs.get(task.document_id)
            if doc is None or doc.kind != "ARKUSZ" or not task.page_start <= task.page_end <= len(doc.pages):
                raise ValueError("Invalid question pages")
            if any(r not in docs or docs[r].kind != "ZASADY" for r in task.rules):
                raise ValueError("Invalid rules")
            if len(set(task.rules)) != len(task.rules) or len(set(task.topics)) != len(task.topics):
                raise ValueError("Duplicate labels")
            if not set(task.topics) <= set(self.topics):
                raise ValueError("Unknown topic")
        return self

class CreateSet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    title: Plain = Field(max_length=150)
    catalog_hash: Digest
    task_ids: list[Digest] = Field(min_length=1, max_length=50)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len(set(self.task_ids)) != len(self.task_ids):
            raise ValueError("Duplicate tasks")
        return self

class Snapshot(Strict):
    catalog_hash: Digest
    tasks: list[Task] = Field(min_length=1, max_length=50)
    documents: list[Document] = Field(min_length=1, max_length=100)

class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content_hash: Digest
    approved_at: datetime

class Content(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["cke-bank-set-v1"] = "cke-bank-set-v1"
    snapshot: Snapshot
    approval: Decision | None = None

class SetRead(BaseModel):
    id: UUID
    title: str
    status: Literal["DRAFT", "READY"]
    created_at: datetime
    review_hash: Digest
    math_status: Literal["NOT_EVALUATED"] = "NOT_EVALUATED"
    content: Content
