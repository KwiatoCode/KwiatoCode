"""Frozen synthetic output contract for persisted curriculum-v1 material."""

from hashlib import sha256
import json

from app.generation.catalogue import SKILLS
from app.generation.full import generate_curriculum
from app.generation.schemas import CurriculumGenerationRequest
from app.validation.service import validate_worksheet


def curriculum_v1_fingerprint():
    snapshots = []
    for skill in sorted(SKILLS):
        for difficulty in ("P0", "P1"):
            parameters = CurriculumGenerationRequest.model_validate(
                {
                    "topic": "BASIC_MATHEMATICS",
                    "kind": "WORKSHEET",
                    "difficulty": difficulty,
                    "count": 1,
                    "duration_minutes": 180,
                    "seed": 17,
                    "skill_ids": [skill],
                }
            )
            worksheet = generate_curriculum(parameters)
            report = validate_worksheet(worksheet)
            assert report.status == "VERIFIED"
            snapshots.append(
                {
                    "worksheet": worksheet.model_dump(mode="json"),
                    "report": report.model_dump(mode="json"),
                }
            )
    raw = json.dumps(snapshots, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(raw.encode("utf-8")).hexdigest()


def test_curriculum_v1_saved_content_contract_is_frozen():
    # This fingerprint covers 114 families, both difficulties, seed 17, material
    # IDs, parameters, wording, answer, worked solution and verification report.
    # An intentional change needs a NEW VERSION and a reader for existing v1
    # records. Never simply update this hash to make an incompatible edit pass.
    assert len(SKILLS) == 114
    assert (
        curriculum_v1_fingerprint()
        == "595aea82d2cf816f3fa02735407d5ff2403ecccd96e6bd95b6526a40105ef53b"
    )
