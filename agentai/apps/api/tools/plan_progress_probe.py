"""Exercise actual panel -> API -> database using only owned synthetic records."""
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.engine import get_engine
from app.db.models import PlanSessionEvent, StudyPlan
from app.local_access import local_owner_id
from tools.progress_probe_data import ProbeData
from tools.student_http import call, check

def main() -> None:
    probe = ProbeData()
    plan_id = uuid4()
    try:
        student = probe.student()
        request = dict(request_id=str(plan_id), student_id=student, start_date='2026-10-01', weeks=2, minutes_per_week=60, confirmed=True)
        code, plan = call('/api/study-plans', request)
        check(code == 201, 'Synthetic plan creation failed')
        path = f'/api/study-plans/{plan_id}/progress'
        code, initial = call(path)
        check(code == 200 and initial['revision'] == 0 and len(initial['sessions']) == 6, 'Initial state failed')
        check(all(s['status'] == 'PLANNED' and s['marked_at'] is None for s in initial['sessions']), 'Invented observation')
        change = dict(request_id=str(uuid4()), session_number=1, expected_revision=0, status='DONE', confirmed=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: call(path, change), range(2)))
        check(sorted(code for code, _ in results) == [200, 201], 'Concurrent duplicate failed')
        first = results[0][1]
        check(first == results[1][1] and first['progress']['sessions'][0]['status'] == 'DONE', 'Receipt changed')
        competing = [{**change, 'request_id':str(uuid4()), 'expected_revision':1, 'status':s} for s in ('PLANNED', 'SKIPPED')]
        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = list(pool.map(lambda d: call(path, d), competing))
        check(sorted(code for code, _ in attempts) == [201, 409], 'Stale write was not rejected')
        latest = next(data for code, data in attempts if code == 201)
        code, repeated = call(path, change)
        check(code == 200 and repeated['recorded_at'] == first['recorded_at'], 'Retry altered decision time')
        check(repeated['progress'] == latest['progress'], 'Old retry undid a newer observation')
        check(call(path) == (200, latest['progress']), 'Persistent state differs')
        check(call(path, {**change, 'status':'SKIPPED'})[0] == 409, 'Changed body accepted with same ID')
        check(call(path, {**change, 'confirmed':False})[0] == 422, 'Missing confirmation accepted')
        check(call(path, change, headers={'Origin':'https://foreign.example'})[0] == 403, 'Foreign origin accepted')
        check(call(f'/api/study-plans/{uuid4()}/progress')[0] == 404, 'Missing plan fabricated')
        check(call(f'/api/study-plans?student_id={student}')[1]['items'] == [plan], 'Observation changed proposal')
        print('REALIZACJA HTTP/PG OK: statusy, ponowny odczyt, rownoczesne zapisy i niezmienny plan.')
        print('REALIZACJA GRANICE OK: 409/422/403/404; stare ID nie cofa pozniejszej decyzji. Bez AI.')
    finally:
        with Session(get_engine()) as session:
            row = session.get(StudyPlan, plan_id)
            if row is not None:
                check(row.owner_id == local_owner_id() and row.student_id in probe.students, 'Refusing foreign cleanup')
                for event in session.scalars(select(PlanSessionEvent).where(PlanSessionEvent.plan_id == plan_id)):
                    session.delete(event)
                session.flush()
                session.delete(row)
                session.commit()
        probe.clean()
        print('SPRZATANIE 14B: tylko wlasny syntetyczny plan, oznaczenia i profil.')

if __name__ == '__main__':
    main()
