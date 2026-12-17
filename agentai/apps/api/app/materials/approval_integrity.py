from uuid import UUID
from pydantic import BaseModel
from app.generation.schemas import Worksheet
from app.materials.schemas import MaterialContent, MaterialRead
from app.validation.report import MathReport
from app.validation.service import fingerprint


class ReviewSnapshot(BaseModel):
    id: UUID
    title: str
    worksheet: Worksheet
    report: MathReport


def snapshot_hash(ident: UUID, title: str, content: MaterialContent) -> str:
    # Bind the decision to this record, title, answers, steps and full report.
    return fingerprint(ReviewSnapshot(id=ident, title=title,
        worksheet=content.worksheet, report=content.report))


def review_hash(material: MaterialRead) -> str:
    return snapshot_hash(material.id, material.title, material.content)


def assert_approval(ident: UUID, title: str, status: str, content: MaterialContent) -> None:
    approval = content.approval
    if status == "DRAFT" and approval is None:
        return
    if status != "READY" or approval is None or content.report.status != "VERIFIED":
        raise ValueError("Missing or inconsistent approval")
    if approval.content_hash != snapshot_hash(ident, title, content):
        raise ValueError("Approval belongs to another snapshot")
