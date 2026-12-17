"""Real approved record -> separate HTML -> re-read -> scoped cleanup."""
from html import escape
from uuid import uuid4
from app.local_access import internal_token, local_owner_id
from tools.approval_probe import confirm
from tools.edition_http import header, html_call
from tools.material_probe import cleanup
from tools.student_http import call, check


def main() -> None:
    ident, owner = uuid4(), local_owner_id()
    title = f"TEST-E10-Łą-{ident}"
    parameters = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
                  "count": 5, "duration_minutes": 15, "seed": 2027}
    try:
        code, worksheet = call("/api/generation/preview", parameters)
        check(code == 200 and isinstance(worksheet, dict), "Preview unavailable")
        code, saved = call("/api/materials", {"request_id": str(ident), "title": title, "worksheet": worksheet})
        check(code == 201, "Test material not saved")
        paths = [f"/materialy/{ident}/uczen", f"/materialy/{ident}/nauczyciel"]
        for path in paths:
            check(html_call(path)[0] == 409, "Unapproved document issued")
        code, ready = call(f"/api/materials/{ident}/approve", confirm(saved))
        check(code == 200, "Test material not approved")
        for path, audience in zip(paths, ("student", "teacher"), strict=True):
            code, headers, html = html_call(path)
            check(code == 200 and header(headers, "Cache-Control") == "no-store", "HTML response invalid")
            check("text/html" in header(headers, "Content-Type") and "<script" not in html.lower(), "Unsafe document")
            check('class="task"' in html and 'lang="pl"' in html, "Missing content")
            downloaded = html_call(path + "?download=1")
            check(downloaded[0] == 200 and downloaded[2] == html, "Downloaded content differs")
            check("attachment" in header(downloaded[1], "Content-Disposition"), "Not a download")
            check(html_call(path + "?audience=teacher")[0] == 400, "Audience override allowed")
            check(html_call(path, {"Sec-Fetch-Site": "cross-site"})[0] == 403, "Foreign request accepted")
            api = f"/materials/{ident}/editions/{audience}"
            code, data = call(api, base="http://127.0.0.1:8000", headers={"X-AgentAI-Internal": internal_token()})
            check(code == 200 and isinstance(data, dict), "Edition API failed")
            if audience == "student":
                check(title not in html and "x = 10" not in html, "Teacher content in student HTML")
                check(all(set(q) == {"number", "statement", "points"} for q in data["questions"]), "Student metadata leak")
                check(not any(word in str(data) for word in ("seed", "answer", "solution_steps", "content_hash")), "Student leak")
            else:
                check(escape(title) in html and "x = 10" in html, "Teacher solutions missing")
            check(call(api, base="http://127.0.0.1:8000")[0] == 403, "API without internal token exposed")
        check(call(f"/api/materials/{ident}") == (200, ready), "Edition read changed approved record")
        print("WERSJE HTTP OK: osobne HTML ucznia i nauczyciela; zgodne zadania; bez odpowiedzi w wersji ucznia.")
        print("WERSJE GRANICE OK: DRAFT -> 409; bez tokenu -> 403; brak zapisu przy odczycie; osobne pliki HTML.")
    finally:
        cleanup(ident, owner, title)


if __name__ == "__main__":
    main()
