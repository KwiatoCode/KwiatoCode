"""Synthetic records for the read-only progress integration probe."""
from fractions import Fraction
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from app.db.engine import get_engine
from app.db.models import Assessment, GeneratedArtifact, StudentProfile
from app.local_access import local_owner_id
from tools.approval_probe import confirm
from tools.student_http import call, check

class ProbeData:

    def __init__(self) -> None:
        self.students: list[UUID] = []
        self.materials: list[UUID] = []
        self.assessments: list[UUID] = []

    def student(self) -> str:
        ident = uuid4()
        self.students.append(ident)
        code, _ = call('/api/students', dict(request_id=str(ident), pseudonym='TEST-E13B Żółw', exam_year=2027, target_percent=60, lessons_per_week=1, study_minutes_per_week=120))
        check(code == 201, 'Synthetic profile failed')
        return str(ident)

    def material(self, level: str, count: int) -> dict:
        ident = uuid4()
        self.materials.append(ident)
        code, worksheet = call('/api/generation/preview', dict(topic='LINEAR_EQUATIONS', kind='WORKSHEET', difficulty=level, count=count, duration_minutes=15, seed=2027))
        check(code == 200, 'Synthetic preview failed')
        code, draft = call('/api/materials', dict(request_id=str(ident), title='TEST-E13B Historia', worksheet=worksheet))
        check(code == 201, 'Synthetic material failed')
        code, ready = call(f'/api/materials/{ident}/approve', confirm(draft))
        check(code == 200, 'Synthetic approval failed')
        return ready

    def save(self, student: str, material: dict, mixed: bool=False) -> dict:
        ident = uuid4()
        self.assessments.append(ident)
        answers = []
        for q in material['content']['worksheet']['questions']:
            s = q['verification_spec']
            answers.append(dict(question_id=q['id'], answer=str(Fraction(s['c'] - s['b'], s['a'])), assistance='UNKNOWN', seconds=None, error_kind='UNKNOWN'))
        if mixed:
            answers[0].update(assistance='INDEPENDENT', seconds=0)
            answers[1].update(answer='999', assistance='HINT', seconds=90)
            answers[2]['answer'] = ''
            answers[3]['answer'] = 'sqrt(2)'
        data = dict(request_id=str(ident), student_id=student, material_id=material['id'], confirmed=True, expected_hash=confirm(material)['expected_hash'], answers=answers)
        code, result = call('/api/assessments', data)
        check(code == 201, 'Synthetic assessment failed')
        return result

    def clean(self) -> None:
        with Session(get_engine()) as session:
            for model, ids in ((Assessment, self.assessments), (GeneratedArtifact, self.materials), (StudentProfile, self.students)):
                for ident in ids:
                    row = session.get(model, ident)
                    if row is None:
                        continue
                    check(row.owner_id == local_owner_id(), 'Refusing foreign cleanup')
                    if isinstance(row, StudentProfile):
                        check(row.pseudonym == 'TEST-E13B Żółw', 'Unexpected profile')
                    if isinstance(row, GeneratedArtifact):
                        check(row.title == 'TEST-E13B Historia', 'Unexpected material')
                    if isinstance(row, Assessment):
                        check(row.student_id in self.students and row.material_id in self.materials, 'Unexpected assessment')
                    session.delete(row)
                session.flush()
            session.commit()
        print('SPRZATANIE 13B: tylko wlasne syntetyczne oceny, materialy i profile.')
