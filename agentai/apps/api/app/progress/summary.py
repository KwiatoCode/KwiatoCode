from app.assessments.models import AssessmentRead
from app.progress.models import ProgressSkill, SkillId

SKILLS: tuple[SkillId, ...] = ('linear-equations.one-step', 'linear-equations.two-step')

def summarize(records: list[AssessmentRead]) -> list[ProgressSkill]:
    """Describe recorded attempts, never infer mastery or a future exam result."""
    output: list[ProgressSkill] = []
    observed = sorted({item.skill_id for row in records for item in row.report.items if item.skill_id.startswith(("catalog.", "exam."))})
    for skill in [*SKILLS, *observed]:
        items = [item for row in records for item in row.report.items if item.skill_id == skill]
        times = [item.seconds for item in items if item.seconds is not None]
        output.append(ProgressSkill(
            skill_id=skill, total=len(items),
            correct=sum(item.grade == 'CORRECT' for item in items),
            incorrect=sum(item.grade == 'INCORRECT' for item in items),
            unanswered=sum(item.grade == 'UNANSWERED' for item in items),
            unrecognized=sum(item.grade == 'UNRECOGNIZED' for item in items),
            independent_correct=sum(item.grade == 'CORRECT' and item.assistance == 'INDEPENDENT' for item in items),
            independent=sum(item.assistance == 'INDEPENDENT' for item in items),
            hinted=sum(item.assistance == 'HINT' for item in items),
            guided=sum(item.assistance == 'GUIDED' for item in items),
            assistance_unknown=sum(item.assistance == 'UNKNOWN' for item in items),
            timed=len(times), seconds_total=sum(times) if times else None,
        ))
    return output
