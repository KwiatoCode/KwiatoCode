from uuid import uuid4
from app.generation.schemas import GenerationRequest
from app.generation.service import generate_preview


def material_payload(**changes):
    worksheet = generate_preview(GenerationRequest(topic="LINEAR_EQUATIONS", kind="WORKSHEET",
        difficulty="P1", count=5, duration_minutes=15, seed=2027))
    return {"request_id": str(uuid4()), "title": "Zażółć — szkic TEST", "worksheet": worksheet.model_dump(mode="json"), **changes}
