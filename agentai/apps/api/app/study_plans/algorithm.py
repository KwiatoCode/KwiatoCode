from datetime import timedelta
from typing import cast
from app.progress.models import ProgressSkill, SkillId
from app.progress.summary import SKILLS
from app.study_plans.inputs import PlanParameters
from app.study_plans.models import Activity, PlanBasis, PlanContent, StudySession

def activity(skill: ProgressSkill) -> Activity:
    # These are transparent planning rules, NOT a diagnosis or mastery estimate.
    if skill.incorrect:
        return 'PRACTICE'
    if skill.correct == 0:
        return 'CHECK'
    if skill.independent_correct < skill.correct:
        return 'INDEPENDENCE'
    return 'REVIEW'

def check_basis(basis: PlanBasis) -> None:
    if tuple(s.skill_id for s in basis.skills) != SKILLS or len(set(basis.assessment_ids)) != len(basis.assessment_ids):
        raise ValueError('Wrong source identities')
    n = len(basis.assessment_ids)
    if basis.has_older_records and n != 50:
        raise ValueError('Invalid window')
    if (n == 0) != (basis.oldest_at is None and basis.newest_at is None):
        raise ValueError('Invalid source dates')
    if n and (basis.oldest_at is None or basis.newest_at is None or basis.oldest_at > basis.newest_at):
        raise ValueError('Invalid date range')
    if not n <= sum(s.total for s in basis.skills) <= n * 10:
        raise ValueError('Invalid answer count')
    for s in basis.skills:
        if s.correct+s.incorrect+s.unanswered+s.unrecognized != s.total or s.independent+s.hinted+s.guided+s.assistance_unknown != s.total:
            raise ValueError('Invalid counts')
        if s.independent_correct > min(s.correct, s.independent) or s.timed > s.total or (s.timed == 0) != (s.seconds_total is None):
            raise ValueError('Invalid observation counts')

def compose(parameters: PlanParameters, basis: PlanBasis, pseudonym: str) -> PlanContent:
    check_basis(basis)
    # Errors get priority; ties retain P0 before P1. Unknown != incorrect.
    priority = {'PRACTICE': 0, 'CHECK': 1, 'INDEPENDENCE': 2, 'REVIEW': 3}
    ordered = sorted(basis.skills, key=lambda s: priority[activity(s)])
    sessions: list[StudySession] = []
    minutes, remainder = divmod(parameters.minutes_per_week, 3)
    for week in range(parameters.weeks):
        for slot, day in enumerate((0, 2, 5)):
            skill = ordered[(week * 3 + slot) % 2]
            sessions.append(StudySession(number=len(sessions)+1, week=week+1,
                date=parameters.start_date+timedelta(days=week*7+day),
                minutes=minutes+int(slot < remainder), skill_id=cast(SkillId, skill.skill_id), activity=activity(skill)))
    return PlanContent(schema_version='study-plan-v1', algorithm_version='linear-review-v1',
        parameters=parameters, basis=basis, student_pseudonym=pseudonym,
        end_date=parameters.start_date+timedelta(days=parameters.weeks*7-1), sessions=sessions)
