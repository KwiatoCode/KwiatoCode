"""Real panel -> API -> PostgreSQL probe; never calls the model."""
from uuid import uuid4
from tools.progress_probe_data import ProbeData
from tools.student_http import call, check

def main() -> None:
    probe = ProbeData()
    try:
        sid, other = (probe.student(), probe.student())
        path = f'/api/students/{sid}/progress'
        code, empty = call(path)
        check(code == 200 and empty['assessments'] == [], 'Empty progress differs')
        check(all((s['seconds_total'] is None for s in empty['skills'])), 'Unrecorded time is not null')
        p1, p0 = (probe.material('P1', 5), probe.material('P0', 1))
        first = probe.save(sid, p1, True)
        second = probe.save(sid, p0)
        probe.save(other, p1)
        code, result = call(path)
        check(code == 200 and result['schema_version'] == 'student-progress-v1', 'Progress contract failed')
        check(result['student']['id'] == sid and len(result['assessments']) == 2, 'Cross-student result')
        check({a['id'] for a in result['assessments']} == {first['id'], second['id']}, 'Wrong assessments')
        check(result['has_older_records'] is False and result['window_limit'] == 50, 'Scope differs')
        s0, s1 = result['skills']
        check(s0['total'] == s0['correct'] == 1 and s0['seconds_total'] is None, 'P0 counters differ')
        check((s1['total'], s1['correct'], s1['incorrect'], s1['unanswered'], s1['unrecognized']) == (5, 2, 1, 1, 1), 'P1 grade counters differ')
        check(s1['independent_correct'] == 1 and s1['seconds_total'] == 90 and (s1['timed'] == 2), 'Observations differ')
        again = call(path)[1]
        check(again['assessments'] == result['assessments'] and again['skills'] == result['skills'], 'Repeated read differs')
        check(call(f"/api/materials/{p1['id']}") == (200, p1), 'Progress changed material')
        check(call(path + '?owner=other')[0] == 400, 'Unknown query accepted')
        check(call(path, headers={'Origin': 'https://foreign.example'})[0] == 403, 'Foreign origin accepted')
        check(call(f'/api/students/{uuid4()}/progress')[0] == 404, 'Fabricated student')
        print('POSTEPY HTTP OK: dwa materialy, wlasciwy uczen, P0/P1, brak czasu odrozniony od 0.')
        print('POSTEPY ODCZYT OK: niezmienione oceny i material; 400/403/404, bez AI.')
    finally:
        probe.clean()
if __name__ == '__main__':
    main()
