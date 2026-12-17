"""Synthetic isolated DOCX acceptance; never run on the application database."""
from io import BytesIO
import os
from pathlib import Path
from uuid import uuid4
from xml.etree import ElementTree
from zipfile import ZipFile

from app.local_access import local_owner_id
from tools.approval_probe import confirm
from tools.edition_http import header
from tools.material_probe import cleanup
from tools.pdf_http import pdf_call
from tools.student_http import call, check


def main() -> None:
    if os.environ.get("AGENTAI_ACCEPTANCE") != "1":
        raise RuntimeError("Isolated acceptance only")
    ident, owner = uuid4(), local_owner_id()
    title = f"TEST-E17-Łą-{ident}"
    parameters = {"topic": "LINEAR_EQUATIONS", "kind": "WORKSHEET", "difficulty": "P1",
                  "count": 5, "duration_minutes": 15, "seed": 2027}
    try:
        code, worksheet = call("/api/generation/preview", parameters)
        check(code == 200 and isinstance(worksheet, dict), "Preview unavailable")
        code, saved = call("/api/materials", {"request_id": str(ident), "title": title, "worksheet": worksheet})
        check(code == 201, "Synthetic material not saved")
        for kind in ("uczen", "nauczyciel"):
            check(pdf_call(f"/materialy/{ident}/{kind}/docx")[0] == 409, "Draft DOCX leaked")
        code, ready = call(f"/api/materials/{ident}/approve", confirm(saved))
        check(code == 200, "Synthetic material not approved")
        for kind in ("uczen", "nauczyciel"):
            path = f"/materialy/{ident}/{kind}/docx"
            code, headers, data = pdf_call(path)
            check(code == 200 and 1000 < len(data) < 1_000_000, "DOCX export failed")
            check(header(headers, "Content-Type") == "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "Wrong MIME")
            check(header(headers, "Cache-Control") == "no-store", "DOCX cached")
            check(header(headers, "Content-Disposition").startswith("attachment;"), "Missing download header")
            with ZipFile(BytesIO(data)) as package:
                check(package.testzip() is None, "ZIP checksum differs")
                check(len(package.namelist()) == 6, "Unexpected hidden parts")
                for part in package.namelist():
                    ElementTree.fromstring(package.read(part))
                tree = ElementTree.fromstring(package.read("word/document.xml"))
                text = " ".join(tree.itertext())
                if kind == "uczen":
                    check(title not in text, "Teacher title leaked")
                    check("Propozycja punktacji" not in text and "Podziel obie" not in text, "Solution leaked")
                else:
                    check(title in text and "Propozycja punktacji" in text, "Teacher content missing")
            Path(f"/tmp/stage17-{kind}.docx").write_bytes(data)
            check(pdf_call(path + "?audience=teacher")[0] == 400, "Audience override accepted")
            check(pdf_call(path, {"Sec-Fetch-Site": "cross-site"})[0] == 403, "Foreign request accepted")
        check(call(f"/api/materials/{ident}") == (200, ready), "DOCX changed approved record")
        print("DOCX HTTP OK: approved projections, CRC/XML, draft and origin boundaries, unchanged material.")
    finally:
        cleanup(ident, owner, title)


if __name__ == "__main__":
    main()
