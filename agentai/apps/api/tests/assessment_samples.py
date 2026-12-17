from fractions import Fraction
from uuid import uuid4
from approval_samples import confirmation
from material_samples import material_payload

def setup_assessment(client):
    student = client.post('/students', json=dict(request_id=str(uuid4()), pseudonym='TEST-E13A Żółw', exam_year=2027, target_percent=60, lessons_per_week=1, study_minutes_per_week=120)).json()
    draft = client.post('/materials', json=material_payload()).json()
    response = client.post(f"/materials/{draft['id']}/approve", json=confirmation(draft))
    assert response.status_code == 200, response.text
    material = response.json()
    return (student, material, payload(student, material))

def payload(student, material):
    answers = []
    for question in material['content']['worksheet']['questions']:
        spec = question['verification_spec']
        answers.append(dict(question_id=question['id'], answer=str(Fraction(spec['c'] - spec['b'], spec['a'])), assistance='UNKNOWN', seconds=None, error_kind='UNKNOWN'))
    return dict(request_id=str(uuid4()), student_id=student['id'], material_id=material['id'], expected_hash=confirmation(material)['expected_hash'], confirmed=True, answers=answers)
