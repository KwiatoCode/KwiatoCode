from uuid import UUID
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.editions.models import StudentEdition, StudentQuestion, TeacherEdition, TeacherQuestion
from app.materials.reading import read_material
from app.materials.schemas import MaterialRead


def approved_material(session: Session, owner: UUID, ident: UUID) -> MaterialRead:
    # This read checks ownership, recalculates validation and binds the approval.
    material = read_material(session, owner, ident)
    if material.status != "READY" or material.content.approval is None:
        raise HTTPException(409, "Najpierw zatwierdź zapisany materiał.")
    return material


def student_edition(material: MaterialRead) -> StudentEdition:
    worksheet = material.content.worksheet
    # Construct only permitted fields. Never copy/pop a full teacher payload.
    # The tutor's free-text title may contain answers, so do not send it either.
    return StudentEdition(schema_version="edition-v1", id=material.id, audience="STUDENT",
        title="Równania liniowe — karta pracy" if worksheet.schema_version == "worksheet-v1" else "Matematyka — zadania maturalne" if worksheet.schema_version == "worksheet-v3" else "Matematyka — karta pracy",
        instructions="Rozwiąż równania w zbiorze liczb rzeczywistych. Zapisz obliczenia." if worksheet.schema_version == "worksheet-v1" else "Rozwiąż zadania. W zadaniach otwartych zapisz obliczenia i uzasadnienia." if worksheet.schema_version == "worksheet-v3" else "Rozwiąż zadania. Zapisz obliczenia i uzasadnienia.",
        duration_minutes=worksheet.parameters.duration_minutes,
        estimated_minutes=worksheet.estimated_minutes, total_points=worksheet.total_points,
        questions=[StudentQuestion(number=q.number, statement=q.statement, points=q.points)
                   for q in worksheet.questions])


def teacher_edition(material: MaterialRead) -> TeacherEdition:
    worksheet = material.content.worksheet
    return TeacherEdition(schema_version="edition-v1", id=material.id, audience="TEACHER",
        title=material.title,
        instructions="Rozwiąż równania w zbiorze liczb rzeczywistych. Zapisz obliczenia." if worksheet.schema_version == "worksheet-v1" else "Rozwiąż zadania. W zadaniach otwartych zapisz obliczenia i uzasadnienia." if worksheet.schema_version == "worksheet-v3" else "Rozwiąż zadania. Zapisz obliczenia i uzasadnienia.",
        duration_minutes=worksheet.parameters.duration_minutes,
        estimated_minutes=worksheet.estimated_minutes, total_points=worksheet.total_points,
        questions=[TeacherQuestion(number=q.number, statement=q.statement, points=q.points,
            answer=q.answer, solution_steps=list(q.solution_steps), scoring_rubric=q.scoring_rubric)
            for q in worksheet.questions])
