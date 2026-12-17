"""Real HTTP/database probe using only this run's synthetic records; never calls AI."""
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4
from sqlalchemy.orm import Session
from app.db.engine import get_engine
from app.db.models import StudyPlan
from app.local_access import local_owner_id
from tools.progress_probe_data import ProbeData
from tools.student_http import call, check

def main() -> None:
    probe = ProbeData()
    plans: list[UUID] = []
    try:
        student, other = (probe.student(), probe.student())
        material = probe.material('P1', 5)
        assessment = probe.save(student, material, True)
        ident = uuid4()
        plans.append(ident)
        data = dict(request_id=str(ident), student_id=student, start_date='2026-10-24', weeks=2, minutes_per_week=61, confirmed=True)
        path = '/api/study-plans'
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: call(path, data), range(2)))
        check(sorted((code for code, _ in results)) == [200, 201], 'Concurrent plan write failed')
        saved = results[0][1]
        check(saved == results[1][1], 'Concurrent retry changed proposal')
        check(saved['content']['basis']['assessment_ids'] == [assessment['id']], 'Wrong evidence')
        sessions = saved['content']['sessions']
        check(len(sessions) == 6 and sessions[0]['activity'] == 'PRACTICE', 'Schedule differs')
        check([s['minutes'] for s in sessions] == [21, 20, 20, 21, 20, 20], 'Budget allocation differs')
        check(saved['content']['end_date'] == '2026-11-06', 'Calendar dates differ')
        code, page = call(f'{path}?student_id={student}')
        check(code == 200 and page['total'] == 1 and (page['items'] == [saved]), 'Persistent read failed')
        check(call(f'{path}?student_id={other}')[1]['items'] == [], 'Cross-student data')
        probe.save(student, material)
        check(call(path, data) == (200, saved), 'Retry changed evidence after a new assessment')
        check(call(path, {**data, 'weeks': 3})[0] == 409, 'Changed request accepted under same ID')
        check(call(path, {**data, 'confirmed': False})[0] == 422, 'Missing consent accepted')
        check(call(path, data, headers={'Origin': 'https://foreign.example'})[0] == 403, 'Foreign origin accepted')
        check(call(f"/api/materials/{material['id']}") == (200, material), 'Plan changed original material')
        print('PLAN HTTP/PG OK: zapis, dwa rownoczesne zadania, daty i minuty; historia i niezmienny ponowny odczyt.')
        print('PLAN GRANICE OK: 409/422/403; nowe oceny nie zmieniaja zapisu; bez wywolania modelu.')
    finally:
        with Session(get_engine()) as session:
            for ident in plans:
                row = session.get(StudyPlan, ident)
                if row is not None:
                    check(row.owner_id == local_owner_id() and row.student_id in probe.students, 'Refusing foreign plan cleanup')
                    session.delete(row)
            session.commit()
        probe.clean()
        print('SPRZATANIE 14A: usunieto tylko plany i dane syntetyczne tego testu.')
if __name__ == '__main__':
    main()
