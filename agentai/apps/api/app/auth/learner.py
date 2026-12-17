from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
from app.auth.access import Database, Identity
from app.auth.router import private
from app.db.models.student import StudentProfile

router = APIRouter(prefix="/learner", tags=["Własne konto ucznia"])


class LearnerHome(BaseModel):
    pseudonym: str
    exam_year: int
    target_percent: int
    tutor_status: str = "LEARNING_AVAILABLE"


@router.get("/home", response_model=LearnerHome)
def home(account: Identity, session: Database, response: Response) -> LearnerHome:
    if account.role != "STUDENT" or account.student_id is None or account.must_change_password:
        raise HTTPException(403, "Wymagane aktywne konto ucznia.")
    profile = session.get(StudentProfile, account.student_id)
    if profile is None or profile.owner_id != account.owner_id:
        raise HTTPException(404, "Profil niedostępny.")
    private(response)
    return LearnerHome(pseudonym=profile.pseudonym, exam_year=profile.exam_year, target_percent=profile.target_percent)
