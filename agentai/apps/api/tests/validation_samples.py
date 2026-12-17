from app.generation.schemas import GenerationRequest
from app.generation.service import generate_preview


def sample(**changes):
    return generate_preview(GenerationRequest(**{
        "topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
        "count": 5, "duration_minutes": 15, "seed": 2027, **changes,
    }))
