"""Real approved database record -> binary PDF -> unchanged record -> scoped cleanup."""
from uuid import uuid4
from app.local_access import local_owner_id
from tools.approval_probe import confirm
from tools.edition_http import header
from tools.material_probe import cleanup
from tools.pdf_http import pdf_call
from tools.student_http import call, check


def main() -> None:
    ident, owner = uuid4(), local_owner_id()
    title = f"TEST-E11-Łą-{ident}"
    parameters = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
                  "count": 5, "duration_minutes": 15, "seed": 2027}
    try:
        code, worksheet = call("/api/generation/preview", parameters)
        check(code == 200 and isinstance(worksheet, dict), "Preview unavailable")
        code, saved = call("/api/materials", {"request_id": str(ident), "title": title, "worksheet": worksheet})
        check(code == 201, "Test material not saved")
        paths = [f"/materialy/{ident}/{kind}/pdf" for kind in ("uczen", "nauczyciel")]
        for path in paths:
            check(pdf_call(path)[0] == 409, "PDF of unapproved draft was issued")
        code, ready = call(f"/api/materials/{ident}/approve", confirm(saved))
        check(code == 200, "Test material not approved")
        for path in paths:
            for suffix, disposition in (("", "inline"), ("?download=1", "attachment")):
                status, headers, data = pdf_call(path + suffix)
                check(status == 200, "PDF endpoint failed")
                check(header(headers, "Content-Type") == "application/pdf", "Not a PDF response")
                check(header(headers, "Cache-Control") == "no-store", "Missing no-store")
                check(header(headers, "Content-Disposition").startswith(disposition), "Wrong disposition")
                check(1000 < len(data) <= 6_000_000 and data.startswith(b"%PDF-"), "Invalid PDF bytes")
                check(b"%%EOF" in data[-100:], "Incomplete PDF")
            check(pdf_call(path + "?audience=teacher")[0] == 400, "Audience override allowed")
            check(pdf_call(path, {"Sec-Fetch-Site": "cross-site"})[0] == 403, "Foreign request accepted")
        check(pdf_call(f"/materialy/{uuid4()}/uczen/pdf")[0] == 404, "Missing PDF is not 404")
        check(call(f"/api/materials/{ident}") == (200, ready), "PDF export changed approved record")
        print("PDF HTTP OK: oddzielne binarne pliki, inline i attachment, brak cache.")
        print("PDF GRANICE OK: DRAFT -> 409, obca strona -> 403, brak -> 404, zapis niezmieniony.")
    finally:
        cleanup(ident, owner, title)


if __name__ == "__main__":
    main()
