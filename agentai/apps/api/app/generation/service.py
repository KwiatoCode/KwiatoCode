"""Same validated inputs and template version produce exactly the same JSON."""
from hashlib import sha256
from typing import Final

from app.generation.linear import make_question
from app.generation.schemas import GenerationRequest, MockWorksheet

TEMPLATE_VERSION: Final = "linear-v1"


def generate_preview(data: GenerationRequest) -> MockWorksheet:
    prefix = f"{TEMPLATE_VERSION}|{data.difficulty}|{data.seed}"
    # Sort a fixed, small domain instead of relying on interpreter PRNG details.
    values = sorted(range(-10, 11), key=lambda x: sha256(f"{prefix}|{x}".encode()).digest())
    questions = []
    for number, x in enumerate(values[:data.count], start=1):
        raw = sha256(f"{prefix}|params|{x}".encode()).digest()
        a = 1 if data.difficulty == "P0" else (2 + raw[0] % 8) * (1 if raw[1] % 2 else -1)
        b = (1 + raw[2] % 9) * (1 if raw[3] % 2 else -1)
        questions.append(make_question(number, a, b, x))
    return MockWorksheet(
        schema_version="worksheet-v1", template_version=TEMPLATE_VERSION,
        provider="mock", status="REQUIRES_REVIEW",
        title="Równania liniowe — karta pracy (szkic)", parameters=data,
        total_points=sum(q.points for q in questions),
        estimated_minutes=sum(q.estimated_minutes for q in questions), questions=questions,
    )
