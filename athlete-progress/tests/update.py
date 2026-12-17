"""Verify the real bundled PWA on one loopback origin with isolated browser data.

Run after npm run build with Python 3.10+ and Playwright's Chromium and WebKit.
The HTTP server exposes only the allowlisted shell in memory, never the project.
"""
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
CACHE = "athlete-progress-static-"

# Exact network-first worker of the supplied 1.0.6 archive. Only the test server
# serves it, with an inert page and stub assets. No dependency on an older ZIP.
LEGACY_SW = r"""const CACHE='athlete-progress-static-v8';
const ASSETS=['./','./index.html','./dist/app.js?v=1.0.6','./dist/style.css?v=1.0.6','./assets/react.min.js','./assets/react-dom.min.js','./assets/icon-192.png','./assets/icon-512.png','./assets/icon.svg','./manifest.webmanifest'];
self.addEventListener('install', event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(ASSETS)).then(()=>self.skipWaiting())));
self.addEventListener('activate', event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('athlete-progress-static-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch', event=>{
 const req=event.request;
 if(req.method!=='GET'||new URL(req.url).origin!==self.location.origin)return;
 event.respondWith(fetch(req).then(res=>{
   if(res.ok){const clone=res.clone();event.waitUntil(caches.open(CACHE).then(cache=>cache.put(req,clone)));}
   return res;
 }).catch(async()=>{
   return (await caches.match(req))||(req.mode==='navigate' ? await caches.match('./index.html') : Response.error());
 }));
});
"""
LEGACY_INDEX = b"""<!doctype html><meta charset="utf-8"><p>Fixture 1.0.6</p>
<script>navigator.serviceWorker.register('./sw.js');</script>"""

# Native v4 JSON in the original database. No names or production measurements.
OLD = {
    "version": 4, "mode": "real", "updatedAt": "2026-03-01T10:00:00Z",
    "athletes": [{"id": "p1", "name": "Profil 01", "group": "Lista listopad 2026"}],
    "tests": [{"id": "s30", "name": "Sprint 30 m", "cat": "speed", "unit": "s",
               "lower": True, "trials": 2, "custom": False}],
    "sessions": [{
        "id": "s1", "name": "Sesja 01", "date": "2026-03-01",
        "participants": ["p1"], "testIds": ["s30"], "group": "Lista listopad 2026",
        "results": {"p1": {"s30": {"status": "ok", "trials": ["5,42"], "note": "Test"}}}
    }],
    "templates": [], "norms": [], "chartComments": {"p1": {"s30": "Test"}},
}
SEED = """data => new Promise((ok,fail)=>{
    const req=indexedDB.open('athlete-progress-v2',1);
    req.onupgradeneeded=()=>req.result.createObjectStore('kv');
    req.onerror=()=>fail(req.error);
    req.onsuccess=()=>{
        const db=req.result, tx=db.transaction('kv','readwrite');
        tx.objectStore('kv').put(data,'data');
        tx.objectStore('kv').put('unchanged','older-backup');
        tx.oncomplete=()=>{db.close();ok()};
        tx.onabort=()=>fail(tx.error);
    }
})"""
READ = """key => new Promise((ok,fail)=>{
    const req=indexedDB.open('athlete-progress-v2',1);
    req.onerror=()=>fail(req.error);
    req.onsuccess=()=>{
        const db=req.result, tx=db.transaction('kv','readonly');
        const read=tx.objectStore('kv').get(key);
        tx.oncomplete=()=>{db.close();ok(read.result)};
        tx.onabort=()=>fail(tx.error);
    }
})"""

# The worker script is fetched by the browser itself. Interception through a
# page route would give false positives on service worker and cache behavior.
CHECK_FOR_UPDATE = """async () => {
    const reg=await navigator.serviceWorker.getRegistration();
    return new Promise((ok,fail)=>{
        const timeout=setTimeout(()=>fail(Error('No install event')),10000);
        reg.addEventListener('updatefound',()=>{
            const worker=reg.installing;
            const onChange=()=>{
                if(['redundant','installed'].includes(worker.state)){
                    clearTimeout(timeout);
                    ok(worker.state);
                }
            };
            worker.addEventListener('statechange',onChange);
            onChange();
        },{once:true});
        reg.update().catch(fail);
    });
}"""


def release():
    worker = (ROOT / "sw.js").read_text(encoding="utf-8")
    version = json.loads(re.search(r"const RELEASE=(.*?);", worker).group(1))
    digests = json.loads(re.search(r"const FILES=(\{.*?\});", worker, re.S).group(1))
    files = {urlsplit(path).path[1:]: (ROOT / urlsplit(path).path).read_bytes() for path in digests}
    for path, digest in digests.items():
        assert sha256(files[urlsplit(path).path[1:]]).hexdigest() == digest, "Run npm run build"
    files["/sw.js"] = worker.encode()
    return version, files


def followup(version, files):
    """Simulate a subsequent build by changing only the shell HTML and its hash."""
    updated = files.copy()
    html = files["/index.html"]
    updated["/index.html"] = html.replace(b"<head>", b'<head><meta name="test-release" content="2">')
    new_id = version.rsplit("-", 1)[0] + "-b2b2b2b2b2b2"
    worker = files["/sw.js"].decode().replace(version, new_id)
    worker = worker.replace(sha256(html).hexdigest(), sha256(updated["/index.html"]).hexdigest())
    updated["/sw.js"] = worker.encode()
    return new_id, updated


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            path = "/index.html"
        files = self.server.files
        if path not in files:
            self.send_error(404)
            return
        body = files[path]
        mime = {".js": "application/javascript", ".css": "text/css", ".png": "image/png",
                ".html": "text/html", ".svg": "image/svg+xml",
                ".webmanifest": "application/manifest+json"}[Path(path).suffix]
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


def assert_shell(page, version, files):
    page.wait_for_function(
        """async name=>{
            const reg=await navigator.serviceWorker.getRegistration();
            const keys=(await caches.keys()).filter(k=>k.startsWith('athlete-progress-static-'));
            return reg?.active?.state==='activated' && !reg.waiting && keys.length===1 && keys[0]===name;
        }""", arg=CACHE + version)
    hashes = page.evaluate("""async name=>{
        const cache=await caches.open(name);
        const pairs=await Promise.all((await cache.keys()).map(async req=>{
            const body=await (await cache.match(req)).arrayBuffer();
            const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',body));
            const hex=Array.from(digest,b=>b.toString(16).padStart(2,'0')).join('');
            return [new URL(req.url).pathname,hex];
        }));
        return Object.fromEntries(pairs);
    }""", CACHE + version)
    assert hashes == {path: sha256(data).hexdigest() for path,data in files.items() if path != "/sw.js"}
    assert page.evaluate(READ, "migration") == OLD
    assert page.evaluate(READ, "older-backup") == "unchanged"


def activate(page):
    update = page.get_by_role("button", name="Aktualizuj aplikację", exact=True).first
    expect(update).to_be_visible(timeout=10000)
    page.once("dialog", lambda dialog: dialog.accept())
    with page.expect_navigation(wait_until="domcontentloaded"):
        update.click()
    expect(page.locator(".app-layout")).to_be_visible()
    expect(page.locator("#startup-error")).to_be_hidden()


def run(engine, current, files):
    newer, next_files = followup(current, files)
    browser = engine.launch()
    context = browser.new_context(is_mobile=True, has_touch=True, viewport={"width": 390, "height": 844})
    context.set_default_timeout(12000)
    page = context.new_page()
    failures = []
    page.on("pageerror", lambda error: failures.append(str(error)))
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.files = {path: b"" for path in files}
        server.files.update({"/index.html": LEGACY_INDEX, "/sw.js": LEGACY_SW.encode()})
        origin = f"http://127.0.0.1:{server.server_port}/?v=106"
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            page.goto(origin)
            page.wait_for_function("navigator.serviceWorker.controller?.state==='activated'")
            assert CACHE + "v8" in page.evaluate("caches.keys()")
            page.evaluate(SEED, OLD)

            # A user reopens the existing icon. The network-first v8 worker
            # fetches the new shell. The new worker waits for explicit consent.
            server.files = files
            page.reload()
            expect(page.locator(".app-layout")).to_be_visible()
            activate(page)
            assert_shell(page, current, files)
            migrated = page.evaluate(READ, "data")
            assert migrated["version"] == 5
            assert migrated["athletes"][0]["group"] == "Klasa 5"
            assert migrated["sessions"][0]["results"] == OLD["sessions"][0]["results"]
            assert migrated["chartComments"] == OLD["chartComments"]

            # A partial roll-out returns HTTP 200 but the old HTML bytes. The
            # app must reject it and keep serving the complete current shell.
            server.files = {**next_files, "/index.html": files["/index.html"]}
            assert page.evaluate(CHECK_FOR_UPDATE) == "redundant"
            assert_shell(page, current, files)
            assert page.evaluate(READ, "data") == migrated
            assert not page.locator("meta[name=test-release]").count()

            # Retry with all new bytes. The waiting worker must not replace
            # the running app before the coach confirms the update.
            server.files = next_files
            assert page.evaluate(CHECK_FOR_UPDATE) == "installed"
            page.once("dialog", lambda dialog: dialog.dismiss())
            page.get_by_role("button", name="Aktualizuj aplikację", exact=True).first.click()
            assert page.evaluate("async()=>!!(await navigator.serviceWorker.getRegistration()).waiting")
            assert not page.locator("meta[name=test-release]").count()
            activate(page)
            assert_shell(page, newer, next_files)
            assert page.locator("meta[name=test-release]").get_attribute("content") == "2"
            assert page.evaluate(READ, "data") == migrated
            page.locator('.topbar button[aria-label="Ustawienia"]').click()
            expect(page.locator("main").get_by_text("Gotowa do pracy offline", exact=True).first).to_be_visible()
        finally:
            server.shutdown()
            thread.join()

    # Real connection refusal on both engines. In Playwright WebKit forcing
    # context.set_offline() can block the navigation before SW interception.
    offline = context.new_page()
    offline.on("pageerror", lambda error: failures.append(str(error)))
    page.close()
    if engine.name == "chromium":
        context.set_offline(True)
    offline.goto(origin)
    expect(offline.locator(".app-layout")).to_be_visible()
    assert offline.evaluate("async()=>{try{await fetch('/offline-probe');return false}catch{return true}}")
    assert offline.locator("meta[name=test-release]").get_attribute("content") == "2"
    offline.locator(".home-session").first.click()
    field = offline.locator('input[data-athlete=p1][data-trial="0"]')
    expect(field).to_have_value("5,42")
    field.fill("5,18")
    field.blur()
    expect(offline.locator(".save-label")).to_have_text("Zapisano")
    offline.reload()
    offline.locator(".home-session").first.click()
    expect(field).to_have_value("5,18")
    result = offline.evaluate(READ, "data")["sessions"][0]["results"]["p1"]["s30"]
    assert result["changes"][-1]["from"] == "5,42" and result["changes"][-1]["to"] == "5,18"
    assert_shell(offline, newer, next_files)
    assert not failures, failures
    print(engine.name, browser.version, "PASS v8 upgrade, rollback on hash mismatch, retry, offline restart, correction")
    browser.close()


if __name__ == "__main__":
    release_id, shell = release()
    with sync_playwright() as pw:
        for browser_type in (pw.chromium, pw.webkit):
            run(browser_type, release_id, shell)
