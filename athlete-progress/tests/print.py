"""One physical A4 sheet per athlete. Runs against npm run build on loopback.
Requires Python 3.10+, Playwright (Chromium/WebKit), Poppler pdfinfo and pdftotext.
Use --output <private directory> to retain the synthetic PDFs for visual inspection.
"""
from argparse import ArgumentParser
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def local_server():
    root = Path(__file__).resolve().parents[1]
    handler = partial(QuietHandler, directory=root)
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


# Anonymous values for rendering tests only. Never imported into IndexedDB.
OPEN_REPORT = """({kind, selected}) => {
  const d = makeEmpty('demo');
  d.athletes = Array.from({length:7},(_,i)=>({
    id:'a'+i, name:'Zawodnik testowy 0'+(i+1), group:'Klasa 5'
  }));
  d.athletes[6].name += ' ' + 'ŁąĆŹęŻÓŃWie'.repeat(8);
  const ownTimes = ['5,63','5,51','5,47','5,50','5,33','5,21'];
  d.sessions = ownTimes.map((time,j)=>{
    const session = {
      id:'s'+j, date:'2026-0'+(j+2)+'-13', group:'Klasa 5', testIds:[...TEMPLATES[0].ids],
      testConfig:{situpsTimed:{durationSec:j===4?30:60}}, results:{},
      participants:d.athletes.map(a=>a.id)
    };
    for(const [i,a] of d.athletes.entries()){
      const values = i
        ? [(5.20+0.12*i-0.032*j).toFixed(2),1650+i*30-j*11,20+i+j,14+i+j,10+i+j,142+5*i+2*j,29+i+j]
        : [time,1880-j*9,19+2*j,18+j,12+j,151+j*7,[27,30,31,34,37,35][j]];
      session.results[a.id] = Object.fromEntries(session.testIds.map((tid,k)=>[
        tid, {status:'ok',trials:[String(values[k])]}
      ]));
    }
    return session;
  });
  const session = d.sessions[5];
  if (kind==='sparse') {
    session.results.a0 = {
      s30: {status:'absent',trials:['4.44']},
      run5000: {status:'dnf',trials:['22:20.55']},
      jump: {status:'ok',trials:['164']}
    };
    session.participants = session.participants.slice(0,4);
    d.sessions = [session];
  }
  if(kind==='private'){
    d.sessions.forEach(s=>s.participants=s.participants.slice(0,4));
  }
  if(kind==='empty'){
    session.results = {};
    d.sessions = [session];
  }
  if(kind==='edge'){
    d.athletes[0].name += ' ' + 'ŁąĆŹęŻÓŃWie'.repeat(8);
    for (const [j,s] of d.sessions.entries()){
      s.group = 'Klasa 5 <img src=x> ' + 'ÓŹŁŚŃ'.repeat(8);
      s.testIds.push('run600','push');
      s.testConfig.situpsTimed.durationSec=3600;
      s.results.a0.run5000.trials=['1:12:0'+j+'.55'];
      for (const a of d.athletes) s.results[a.id].benchEmpty30.trials=['0'];
    }
  }
  const ids = (kind==='group' ? d.athletes : d.athletes.slice(0,1)).map(a=>[a.id,session.id]);
  showReport(reportDocument(d, ids, selected));
}"""


# Check geometry separately from page count. Overflow clipping can hide content on a one-page PDF.
CHECK_LAYOUT = """() => [...document.querySelectorAll('.report-page')].flatMap((page,i)=>{
  const box=page.getBoundingClientRect();
  const content=[...page.children];
  const errors=[];
  for(const [j,node] of content.entries()){
    const b=node.getBoundingClientRect();
    if(b.bottom>box.bottom-25 || b.right>box.right-30 || b.left<box.left+30)
      errors.push([i,node.className,'page margin',b.bottom-box.bottom]);
    if(j && content[j-1].getBoundingClientRect().bottom>b.top+1)
      errors.push([i,node.className,'overlap']);
  }
  for(const node of page.querySelectorAll('.test-row > div,.ap-columns > span,.ap-heading,.ap-summary,.ap-trend,.ap-identity,.ap-insights,.training-cols')){
    if(node.scrollWidth>node.clientWidth+1 || node.scrollHeight>node.clientHeight+1)
      errors.push([i,node.className,'overflow',node.textContent.slice(0,30)]);
  }
  return errors;
})"""


def verify_pdf(path, expected):
    info = subprocess.check_output(["pdfinfo", str(path)]).decode("utf-8", "replace")
    count = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    assert count == expected, (path, count)
    width, height = map(float, re.search(r"Page size:\s+([.\d]+) x ([.\d]+)", info).groups())
    assert abs(width-595.28)<1.5 and abs(height-841.89)<1.5, (width, height)
    text = subprocess.check_output(["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"]).decode()
    pages = [sheet for sheet in text.split("\f") if sheet.strip()]
    assert len(pages)==expected
    for i, sheet in enumerate(pages):
        cleaned = " ".join(sheet.split())
        assert f"Zawodnik testowy 0{i+1}" in cleaned, cleaned[:240]
        assert cleaned.count("Zawodnik testowy")==1
        for word in ("RAPORT SPRAWNOŚCI", "Dociąg", "Zwis na drążku",
                     "Kierunki dalszej pracy", "Podpis trenera", "norma populacyjna"):
            assert word in cleaned, (path, i, word)
        assert "Drukuj / Zapisz" not in cleaned
        if i==6:
            # The right-aligned date may be interleaved by text extraction.
            assert all(cleaned.count(char) >= 8 for char in "ŁąĆŹęŻÓŃ"), "Missing Polish characters"
    print(f"{path.name}: {expected} x A4, selectable Polish text, one athlete per page")


def run(browser, url, output, chromium):
    page = browser.new_page(viewport={"width":390, "height":844}, is_mobile=True, has_touch=True)
    page.goto(url)
    page.wait_for_selector(".app-layout")
    for kind in ("single", "group", "sparse", "private", "empty", "edge"):
        page.emulate_media(media="screen")
        selected = {"edge":"run5000", "sparse":"jump"}.get(kind, "s30")
        page.evaluate(OPEN_REPORT, {"kind":kind,"selected":selected})
        page.wait_for_selector('.ap-printbar button[data-action="print"]:enabled')
        assert page.locator(".report-page").count() == (7 if kind=="group" else 1)
        assert page.locator(".report-page").first.locator(".test-row").count()==7
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth+1")
        assert page.locator(".report-page").first.bounding_box()["width"] <= 390
        assert page.evaluate("""() => [...document.querySelectorAll('.report-page')].every(sheet=>{
            const footer=sheet.querySelector('.ap-foot').getBoundingClientRect();
            return footer.bottom < sheet.getBoundingClientRect().bottom;
        })"""), "Mobile preview should contain the entire footer"
        if kind=="single":
            assert "Bieg 30 m" in page.locator(".ap-trend h2").inner_text()
            page.locator('[data-action="zoom"]').click()
            assert page.locator(".report-page").bounding_box()["width"]>780
            page.locator('.ap-sheets').evaluate('(el)=>{el.scrollLeft=130}')
            page.locator('[data-action="zoom"]').click()
            assert page.locator(".report-page").first.bounding_box()["x"] >= 0
        if kind=="group":
            third = page.locator(".report-page").nth(2)
            third.evaluate('(node)=>window.scrollBy(0,node.getBoundingClientRect().top-105)')
            page.locator('[data-action="zoom"]').click()
            assert 70 <= third.bounding_box()["y"] <= 120
            page.locator('[data-action="zoom"]').click()
            assert 70 <= third.bounding_box()["y"] <= 120
        if kind=="sparse":
            assert "Skok w dal" in page.locator(".ap-trend h2").inner_text()
            assert "Nieobecność" in page.locator('.ap-results').inner_text()
            assert "Nieukończona" in page.locator('.ap-results').inner_text()
        if kind in {"sparse","private","empty"}:
            assert page.locator(".test-mini svg").count()==0
        if kind=="private":
            assert page.locator(".ap-trend svg").count()==1
        if kind=="empty":
            assert page.locator(".ap-trend svg").count()==0
        if kind=="edge":
            assert page.locator(".report-page img").count()==0
            assert "<img src=x>" in page.locator(".ap-identity").text_content()
            assert "7 z 9" in page.locator(".ap-summary").text_content()
            assert "1:12:05.55" in page.locator(".ap-results").text_content()
            assert "3600 s" in page.locator(".ap-results").text_content()
            assert "NaN" not in page.locator(".report-page").text_content()
        page.emulate_media(media="print")
        errors = page.evaluate(CHECK_LAYOUT)
        assert not errors, (kind, errors)
        if chromium:
            path = output / (kind+".pdf")
            page.pdf(path=str(path),format="A4",prefer_css_page_size=True,print_background=(kind!="private"))
            verify_pdf(path, 7 if kind=="group" else 1)
        page.emulate_media(media="screen")
        page.locator('[data-action="back"]').click()
        assert page.locator(".ap-report").count()==0
        assert page.locator(".app-layout").is_visible()
    page.close()


if __name__=="__main__":
    parser=ArgumentParser()
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as temp, local_server() as url, sync_playwright() as pw:
        directory=args.output or Path(temp)
        directory.mkdir(parents=True,exist_ok=True)
        for engine in (pw.chromium,pw.webkit):
            browser=engine.launch()
            try:
                run(browser,url,directory,engine.name=="chromium")
                print(f"{engine.name}: mobile preview, print CSS geometry, zoom and close OK")
            finally:
                browser.close()
