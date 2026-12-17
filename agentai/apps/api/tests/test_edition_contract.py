import json
from pathlib import Path
import pytest
from pydantic import ValidationError
from app.editions.models import StudentEdition
from app.editions.service import student_edition
from app.materials.schemas import MaterialRead
from tools.edition_contract import render_schema, render_types


def test_schema_and_types_are_reproducible():
    schema = json.loads(render_schema())
    assert len(schema["oneOf"]) == 2
    assert schema["oneOf"][0]["additionalProperties"] is False
    assert "export type StudentEdition" in render_types()
    assert "answer" not in render_types().split("export type StudentQuestion = {")[1].split("};")[0]


@pytest.mark.parametrize("field,value", [("seed", 2027), ("answer", "secret"), ("status", "READY"),
    ("title", "The answer is ten"), ("audience", "TEACHER"), ("total_points", 999)])
def test_student_contract_refuses_extra_metadata(field, value):
    fixture = Path(__file__).parents[2] / "web/tests/fixtures/approved-material.json"
    if not fixture.exists():
        # API image has no web sources; build the equivalent validated fixture.
        from datetime import datetime, timezone
        from uuid import uuid4
        from material_samples import material_payload
        from app.materials.schemas import MaterialContent
        from app.generation.schemas import MockWorksheet
        from app.validation.service import validate_worksheet
        worksheet = MockWorksheet.model_validate(material_payload()["worksheet"])
        material = MaterialRead(id=uuid4(), title="Test", status="DRAFT", created_at=datetime.now(timezone.utc),
            validation_status="VERIFIED", question_count=5,
            content=MaterialContent(schema_version="material-v1", worksheet=worksheet, report=validate_worksheet(worksheet)))
    else:
        material = MaterialRead.model_validate_json(fixture.read_text())
    data = student_edition(material).model_dump(mode="json")
    data[field] = value
    with pytest.raises(ValidationError):
        StudentEdition.model_validate(data)
