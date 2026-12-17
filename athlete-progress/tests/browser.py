"""Live React/IndexedDB smoke and recovery tests on isolated loopback origins."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from xml.etree import ElementTree
from playwright.sync_api import sync_playwright, expect
from print import local_server

READ = """async key=>await readRecovery(key)"""


def file(name, data, mime="application/json"):
    return {"name": name, "mimeType": mime,
            "buffer": data.encode() if isinstance(data, str) else data}


def verify_app(engine, url, root):
    browser = engine.launch()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True,
                              has_touch=True, accept_downloads=True, locale="pl-PL")
    p = ctx.new_page()
    p.set_default_timeout(6500)
    errors, dialogs, cancel_next = [], [], []
    p.on("pageerror", lambda exc: errors.append(str(exc)))

    def respond(d):
        dialogs.append(d.message)
        if cancel_next:
            cancel_next.pop()
            d.dismiss()
        else:
            d.accept()

    p.on("dialog", respond)
    p.goto(url)
    expect(p.locator(".home")).to_be_visible()

    def saved():
        expect(p.locator(".save-label")).to_have_text("Zapisano")
        assert not errors, errors

    def layout():
        assert p.evaluate("document.body.scrollWidth <= window.innerWidth+1"), p.url

    def nav(text):
        p.locator(".phone-nav").get_by_text(text, exact=True).click()
        layout()

    def settings():
        p.locator(".topbar .plain-btn").click()
        expect(p.get_by_role("heading", name="Kopie zapasowe")).to_be_visible()

    def download(label, dest):
        with p.expect_download() as job:
            p.get_by_role("button", name=label, exact=True).first.click()
        job.value.save_as(root / dest)
        return (root / dest).read_bytes()

    def data():
        saved()
        return p.evaluate(READ, "data")

    # An empty installation must never get artificial children or points.
    assert data()["athletes"] == []
    p.locator(".hero .btn").click()
    p.locator("input[name=name]").fill("Test 01")
    p.locator("button[type=submit]").click()
    p.locator(".modal-card .close-button").click()
    assert data()["athletes"][0]["group"] == "Klasa 5"
    nav("Zawodnicy")
    roster = "Zawodnik;Grupa\n" + "".join(f"Test 0{i};Klasa 5\n" for i in range(1, 7))
    p.locator('input[type=file]').first.set_input_files(file("grupa.csv", roster, "text/csv"))
    expect(p.locator(".roster-link")).to_have_count(6)
    assert len(data()["athletes"]) == 6
    p.locator('input[type=file]').first.set_input_files(file("grupa.csv", roster, "text/csv"))
    expect(p.locator(".toast")).to_contain_text("już")
    assert len(data()["athletes"]) == 6
    nav("Pulpit")
    p.locator(".hero .btn").click()
    expect(p.locator(".check-row input:checked")).to_have_count(7)
    p.get_by_text("Utwórz sesję →").click()
    expect(p.locator(".toast")).to_contain_text("brzuszków")
    p.locator('input[placeholder="np. 30 lub 60"]').fill("45")
    p.get_by_text("Utwórz sesję →").click()
    expect(p.locator(".entry")).to_have_count(6)
    layout()
    for i, val in enumerate(["5,4", "5.4", "5.2", "5.3", "5.7", "4.9"]):
        p.get_by_label(f"Test 0{i+1} próba 1", exact=True).fill(val)
        if i == 0:
            p.locator(".next-person").first.click()
            expect(p.get_by_label("Test 02 próba 1", exact=True)).to_be_focused()
    p.locator(".entry-head select").last.select_option("dnf")
    trial = p.get_by_label("Test 01 próba 1", exact=True)
    trial.fill("5,20")
    trial.blur()
    p.locator(".entry details summary").first.click()
    p.get_by_label("Uwagi Test 01", exact=True).fill("Pomiar techniczny")
    p.get_by_label("Test 01 próba 2", exact=True).fill("5.3")
    snapshot = data()
    s = snapshot["sessions"][0]
    aid = s["participants"][0]
    assert s["testConfig"]["situpsTimed"]["durationSec"] == 45
    assert s["results"][aid]["s30"]["changes"][-1]["from"] == "5,4"
    assert s["results"][aid]["s30"]["note"] == "Pomiar techniczny"
    p.get_by_label("Aktualny test").select_option("run5000")
    trial.fill("25")
    p.locator(".colon").first.click()
    expect(trial).to_have_value("25:")
    trial.fill("25:60")
    expect(trial).to_have_attribute("aria-invalid", "true")
    trial.fill("25:13,41")
    p.get_by_label("Aktualny test").select_option("situpsTimed")
    trial.fill("9.5")
    expect(trial).to_have_attribute("aria-invalid", "true")
    trial.fill("0")
    p.get_by_label("Aktualny test").select_option("jump")
    p.get_by_label("Test 01 próba 3", exact=True).fill("185")
    assert data()["sessions"][0]["results"][aid]["jump"]["trials"] == [None, None, "185"]
    p.reload()
    p.locator(".home-session").first.click()
    expect(trial).to_have_value("5,20")
    nav("Analiza")
    expect(p.locator(".rank-row")).to_have_count(5)
    assert p.locator(".rank-num").all_text_contents() == ["1","1","3","4","5"]
    p.locator(".compare-row").first.click()
    p.locator(".compare-row").nth(1).click()
    expect(p.locator(".compare-selector + .table-scroll tbody tr")).to_have_count(1)
    p.locator(".rank-row").first.click()
    expect(p.locator(".group-test-rank")).to_have_count(1)
    expect(p.locator(".group-test-rank")).to_contain_text("remis")
    p.locator(".chart-comment textarea").fill("Test komentarza")
    saved()
    nav("Raporty")
    p.get_by_text("Generuj raport PDF").first.click()
    expect(p.locator(".report-page")).to_have_count(1)
    expect(p.locator(".report-page")).not_to_contain_text("Test 02")
    expect(p.locator("[data-action=print]")).to_be_enabled()
    p.locator("[data-action=back]").click()
    p.get_by_text("Generuj raport zbiorczy").click()
    expect(p.locator(".report-page")).to_have_count(6)
    p.locator("[data-action=back]").click()
    csv = download("↓ CSV", "test.csv").decode("utf-8-sig")
    assert "Pomiar techniczny" in csv
    download("↓ Excel (XLSX)", "test.xlsx")
    with ZipFile(root / "test.xlsx") as xlsx:
        assert xlsx.testzip() is None
        assert len(ElementTree.fromstring(xlsx.read("xl/worksheets/sheet1.xml")).findall(".//{*}row")) == 43
    raw = download("↓ Kopia JSON", "test.json")
    original = json.loads(raw)
    assert original == data()

    # Real file round trip including cancellation, duplicate IDs and restore snapshot.
    settings()
    backup = p.locator("input[accept='.json,application/json']")
    backup.set_input_files(file("wrong.json", "{"))
    expect(p.locator(".toast")).to_contain_text("format JSON")
    bad = json.loads(raw)
    bad["athletes"].append(bad["athletes"][0])
    backup.set_input_files(file("duplicate.json", json.dumps(bad)))
    expect(p.locator(".toast")).to_contain_text("powtórzony")
    assert data() == original
    p.get_by_text("Otwórz demo").click()
    expect(p.locator(".demo-strip")).to_be_visible()
    expect(p.locator(".change-row")).to_have_count(7)
    p.locator(".home-session").first.click()
    p.locator(".attempts input").first.fill("4.1")
    p.get_by_text("Wróć do mojej bazy").click()
    assert data() == original
    settings()
    p.get_by_text("Utwórz pustą bazę").click()
    expect(p.locator(".setup")).to_be_visible()
    assert p.evaluate(READ, "restore") == original
    assert data()["athletes"] == []
    settings()
    cancel_next.append(True)
    backup.set_input_files(file("cancel.json", raw))
    p.wait_for_function("document.querySelector('.page-actions h2')?.textContent==='Ustawienia'")
    expect(p.get_by_role("heading", name="Kopie zapasowe")).to_be_visible()
    assert data()["athletes"] == []
    assert p.evaluate(READ,"restore") == original
    backup.set_input_files(file("copy.json", raw))
    expect(p.locator(".home-session")).to_have_count(1)
    assert data() == original
    assert p.evaluate(READ, "restore")["athletes"] == []
    p.reload()
    expect(p.locator(".home-session")).to_have_count(1)
    assert data() == original
    for width in [320,375,430]:
        p.set_viewport_size({"width":width,"height":812})
        for tab in ["Zawodnicy","Testy","Analiza","Raporty","Pulpit"]:
            nav(tab)
        p.locator(".home-session").first.click()
        layout()
        settings()
        layout()

    # Other-tab changes must stop the writer, keep both copies and give recovery controls.
    second = ctx.new_page()
    second.goto(url)
    second.locator(".home-session").first.click()
    nav("Pulpit")
    p.locator(".home-session").first.click()
    trial.fill("5,19")
    saved()
    second.locator(".attempts input").first.fill("4,10")
    expect(second.locator(".save-error")).to_contain_text("innej karcie")
    assert data()["sessions"][0]["results"][aid]["s30"]["trials"][0] == "5,19"
    second.close()
    # Corrupted state: display recovery, never create a new empty database.
    p.evaluate("""async()=>{const db=await dbAccess();return new Promise(resolve=>{
     const tx=db.transaction("kv","readwrite");tx.objectStore("kv").put({version:4,invalid:true},"data");tx.oncomplete=()=>resolve(true)
    })}""")
    p.reload()
    expect(p.locator(".recovery")).to_be_visible()
    assert p.evaluate(READ,"data") == {"version":4,"invalid":True}
    p.locator(".recovery input").set_input_files(file("backup.json", raw))
    expect(p.locator(".home")).to_be_visible()
    assert data() == original
    assert p.evaluate(READ,"restore") == {"version":4,"invalid":True}
    assert not errors, errors
    # Loss of React during an initial visit must leave a usable recovery panel.
    scratch=browser.new_context(service_workers="block")
    blank=scratch.new_page()
    blank.route("**/react.min.js*", lambda route: route.abort())
    blank.goto(url)
    expect(blank.locator("#startup-error")).to_be_visible()
    scratch.close()
    ctx.close()
    print(engine.name, browser.version,"PASS mobile input, analyses, reports, JSON/CSV/XLSX, recovery, conflicts")
    browser.close()


if __name__=="__main__":
    with sync_playwright() as pw, local_server() as base, TemporaryDirectory() as work:
        for engine in (pw.chromium, pw.webkit):
            verify_app(engine, base, Path(work))

