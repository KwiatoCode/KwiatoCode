from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Response
from app.generation.schemas import CurriculumGenerationRequest, GenerationParameters, Worksheet
from app.generation.catalogue import AREAS, FAMILY_LIMITS, SKILLS
from app.generation.full import generate_curriculum
from app.generation.exam_catalogue import EXAM_SKILLS, generate_exam_exercise
from app.generation.exam_schemas import ExamGenerationRequest
from app.generation.exam_full import generate_exam
from app.ai.providers import get_provider
from app.auth.access import require_tutor

router = APIRouter(prefix="/generation", tags=["Generator materiałów"])
Owner = Annotated[UUID, Depends(require_tutor)]


@router.get("/catalogue")
def catalogue(_owner: Owner, response: Response) -> dict[str, object]:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AgentAI-Service"] = "agentai-api"
    return {"version": "curriculum-v1", "scope": "BASIC_TOPICS",
        "areas": [{"id": key, "title": title} for key, title in AREAS.items()],
        "skills": [{"id": key, "area_id": value[0], "title": value[1], "max_count": FAMILY_LIMITS.get(key, 30)} for key, value in SKILLS.items()],
        "limitations": ["Katalog obejmuje działy podstawowe; warianty nie wyczerpują wszystkich możliwych zadań maturalnych.",
            "Pełne rozumowanie i dowody ucznia ocenia nauczyciel. Walidacja wzorca nie zastępuje zatwierdzenia materiału."]}


@router.get("/exam-catalogue")
def exam_catalogue(_owner: Owner, response: Response) -> dict[str, object]:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AgentAI-Service"] = "agentai-api"
    return {"version": "exam-v1", "scope": "EXAM_PRACTICE",
        "areas": [{"id": key, "title": title} for key, title in AREAS.items()],
        "skills": [{"id": key, "area_id": value[0], "title": value[1], "max_count": 30,
                    "format": generate_exam_exercise(key, 0, "P1").format} for key, value in EXAM_SKILLS.items()],
        "limitations": ["Zadania autorskie podobne formą do matury podstawowej; nie są oficjalnymi zadaniami ani arkuszem CKE.",
            "Wybór A–D, prawda/fałsz i zadania otwarte. Nie wszystkie formy i wymagania CKE są reprezentowane.",
            "W zadaniach otwartych automat sprawdza wynik. Tok rozumowania i punkty według kryteriów ocenia nauczyciel."]}


@router.post("/preview", response_model=Worksheet)
def preview(data: GenerationParameters, _owner: Owner, response: Response) -> Worksheet:
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-AgentAI-Service"] = "agentai-api"
    if isinstance(data, ExamGenerationRequest):
        try:
            return generate_exam(data)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
    if isinstance(data, CurriculumGenerationRequest):
        try:
            return generate_curriculum(data)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
    return get_provider("mock").generate(data)