"""Actual local HTTP -> PostgreSQL -> approval -> PDF; only synthetic zero-cost records."""
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from sqlalchemy.orm import Session
from app.db.engine import get_engine
from app.db.models import AICall
from app.local_access import local_owner_id
from app.materials.schemas import MaterialRead
from tools.ai_import_fixture import add_source, cleanup, snapshot
from tools.approval_probe import confirm
from tools.pdf_http import pdf_call
from tools.student_http import call, check

def main() -> None:
    engine, owner = (get_engine(), local_owner_id())
    good, bad = (uuid4(), uuid4())
    created = []
    try:
        with Session(engine) as session:
            before = add_source(session, owner, good, True)
            created.append(good)
            add_source(session, owner, bad, False)
            created.append(bad)
        path = f'/api/ai/live/trials/{good}/material'
        check(call(path, {'confirmed': False})[0] == 422, 'Missing explicit save confirmation')
        check(call(path, {'confirmed': True}, {'Origin': 'https://untrusted.example'})[0] == 403, 'Foreign import accepted')
        check(call(f'/api/ai/live/trials/{bad}/material', {'confirmed': True})[0] == 409, 'Rejected trial imported')
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(lambda _: call(path, {'confirmed': True}), range(2)))
        check(sorted((code for code, _ in replies)) == [200, 201], 'Concurrent imports did not yield one creation')
        check(replies[0][1] == replies[1][1], 'Concurrent imports differ')
        material = MaterialRead.model_validate(replies[0][1])
        check(material.status == 'DRAFT' and material.validation_status == 'VERIFIED', 'Import not an independently verified draft')
        check(material.content.worksheet.provider == 'ai-import', 'AI origin lost')
        check(material.content.worksheet.questions[0].answer == 'x = 1/2', 'Fraction changed')
        mid = material.id
        check(pdf_call(f'/materialy/{mid}/uczen/pdf')[0] == 409, 'Draft PDF leaked')
        code, ready = call(f'/api/materials/{mid}/approve', confirm(replies[0][1]))
        check(code == 200, 'Approval failed')
        check(call(path, {'confirmed': True}) == (200, ready), 'Reimport lost approval or duplicated record')
        for audience in ('uczen', 'nauczyciel'):
            status, _, data = pdf_call(f'/materialy/{mid}/{audience}/pdf?download=1')
            check(status == 200 and data.startswith(b'%PDF-') and (b'%%EOF' in data[-100:]), 'Imported PDF incomplete')
        check(call(f'/api/materials/{mid}') == (200, ready), 'Export changed material')
        with Session(engine) as session:
            row = session.get(AICall, good)
            check(row is not None and snapshot(row) == before, 'Import changed trial or costs')
        print('AI IMPORT HTTP OK: jedno rownanie, ulamek, DRAFT -> osobna decyzja -> dwa PDF.')
        print('AI IMPORT BAZA OK: rownoczesny import i ponowienie -> ten sam material; rejestr i koszt bez zmian.')
        print('AI IMPORT GRANICE OK: brak zgody 422, obca strona 403, REJECTED 409. Bez zapytania do modelu.')
    finally:
        with Session(engine) as session:
            for ident in created:
                cleanup(session, owner, ident)
        print('SPRZATANIE 12D: tylko wlasne syntetyczne proby i ich material. Pozostale dane nienaruszone.')
if __name__ == '__main__':
    main()
