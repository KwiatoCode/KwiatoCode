"""Real local HTTP and database probe; only this probe's synthetic rows are removed."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from fractions import Fraction
from uuid import uuid4
from sqlalchemy.orm import Session
from app.db.engine import get_engine
from app.db.models import Assessment, GeneratedArtifact, StudentProfile
from app.local_access import local_owner_id
from tools.approval_probe import confirm
from tools.student_http import call, check

def main() -> None:
    owner = local_owner_id()
    sid, mid, aid = (uuid4(), uuid4(), uuid4())
    try:
        code, _ = call('/api/students', {'request_id': str(sid), 'pseudonym': 'TEST-E13A Żółw', 'exam_year': 2027, 'target_percent': 60, 'lessons_per_week': 1, 'study_minutes_per_week': 120})
        check(code == 201, 'Synthetic student creation failed')
        code, worksheet = call('/api/generation/preview', {'topic': 'LINEAR_EQUATIONS', 'kind': 'WORKSHEET', 'difficulty': 'P1', 'count': 5, 'duration_minutes': 15, 'seed': 2027})
        check(code == 200, 'Preview failed')
        code, draft = call('/api/materials', {'request_id': str(mid), 'title': 'TEST-E13A Odpowiedzi', 'worksheet': worksheet})
        check(code == 201, 'Synthetic material creation failed')
        answers = []
        for q in worksheet['questions']:
            s = q['verification_spec']
            answers.append({'question_id': q['id'], 'answer': str(Fraction(s['c'] - s['b'], s['a'])), 'assistance': 'UNKNOWN', 'seconds': None, 'error_kind': 'UNKNOWN'})
        answers[0].update(assistance='INDEPENDENT', seconds=90)
        answers[1].update(answer='999', error_kind='CALCULATION')
        answers[2]['answer'] = ''
        answers[3]['answer'] = 'sqrt(2)'
        data = {'request_id': str(aid), 'material_id': str(mid), 'student_id': str(sid), 'confirmed': True, 'expected_hash': confirm(draft)['expected_hash'], 'answers': answers}
        check(call('/api/assessments', data)[0] == 409, 'Draft assessment accepted')
        code, ready = call(f'/api/materials/{mid}/approve', confirm(draft))
        check(code == 200, 'Approval failed')
        check(call('/api/assessments', {**data, 'confirmed': False})[0] == 422, 'Missing confirmation accepted')
        check(call('/api/assessments', data, {'Origin': 'https://untrusted.example'})[0] == 403, 'Foreign write accepted')
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(lambda _: call('/api/assessments', data), range(2)))
        check(sorted((code for code, _ in replies)) == [200, 201], 'Concurrent creation or repeat failed')
        check(replies[0][1] == replies[1][1], 'Repeated assessments differ')
        result = replies[0][1]
        check([item['grade'] for item in result['report']['items']] == ['CORRECT', 'INCORRECT', 'UNANSWERED', 'UNRECOGNIZED', 'CORRECT'], 'Incorrect grading categories')
        code, history = call(f'/api/assessments?material_id={mid}')
        check(code == 200 and history['total'] == 1 and (history['items'] == [result]), 'History mismatch')
        changed = deepcopy(data)
        changed['answers'][0]['answer'] = '999'
        check(call('/api/assessments', changed)[0] == 409, 'Changed repeat accepted')
        check(call(f'/api/materials/{mid}') == (200, ready), 'Assessment changed approved material')
        print('ODPOWIEDZI HTTP OK: zapis, historia UTF-8, 4 kategorie wyniku i niezalezne obserwacje.')
        print('ODPOWIEDZI GRANICE OK: DRAFT 409, brak zgody 422, obca strona 403, ta sama proba bez duplikatu.')
    finally:
        with Session(get_engine()) as session:
            assessment = session.get(Assessment, aid)
            if assessment is not None:
                check(assessment.owner_id == owner and assessment.student_id == sid and (assessment.material_id == mid), 'Refusing unrelated assessment cleanup')
                session.delete(assessment)
                session.flush()
            material = session.get(GeneratedArtifact, mid)
            if material is not None:
                check(material.owner_id == owner and material.title == 'TEST-E13A Odpowiedzi', 'Refusing unrelated material cleanup')
                session.delete(material)
                session.flush()
            student = session.get(StudentProfile, sid)
            if student is not None:
                check(student.owner_id == owner and student.pseudonym == 'TEST-E13A Żółw', 'Refusing unrelated student cleanup')
                session.delete(student)
            session.commit()
        print('SPRZATANIE 13A: tylko wlasna ocena, material i profil syntetyczny. Bez wywolan AI.')
if __name__ == '__main__':
    main()
