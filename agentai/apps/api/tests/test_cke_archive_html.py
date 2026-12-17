"""Synthetic, offline tests of the portable archive page and its browser logic."""

import copy
from html.parser import HTMLParser
import json
import shutil
import subprocess
import unittest

from tools.cke_archive_html import OFFICIAL_HOSTS, TOPICS, render_archive


class PageParser(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.scripts = []
        self.tags = []
        self.current_script = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))
        if tag == "script":
            self.current_script = ""

    def handle_data(self, data):
        if self.current_script is not None:
            self.current_script += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.scripts.append(self.current_script)
            self.current_script = None


def manifest(count=1):
    document = {
        "id": "exam",
        "title": "Arkusz matematyki — maj",
        "year": 2024,
        "session": "maj",
        "formula": "2023",
        "level": "BASIC",
        "kind": "ARKUSZ",
        "sha256": "a" * 64,
        "size_bytes": 2048,
        "source_url": "https://cke.gov.pl/images/arkusz.pdf",
        "landing_url": "https://egzaminy.gov.pl/cke/archiwum",
        "relative_path": "pdf/" + "a" * 64 + ".pdf",
        "pair_id": "session-2024",
        "metadata_status": "CONFIRMED",
        "source_agency": "CKE",
    }
    rules = {
        **document,
        "id": "rules",
        "title": "Zasady oceniania",
        "kind": "ZASADY",
        "sha256": "b" * 64,
        "relative_path": "pdf/" + "b" * 64 + ".pdf",
    }
    tasks = [
        {
            "id": f"exam-{i}",
            "document_id": "exam",
            "number": str(i + 1),
            "page_start": i + 2,
            "page_end": i + 3,
            "points": 2,
            "topics": ["Rachunek prawdopodobieństwa i statystyka"],
            "classification_status": "SUGGESTED",
            "text_excerpt": f"Żółte kule. Oblicz prawdopodobieństwo {i}.",
        }
        for i in range(count)
    ]
    return {"schema_version": "cke-archive-v1", "documents": [document, rules], "tasks": tasks}


class ArchiveHtmlTests(unittest.TestCase):
    def test_embedded_data_roundtrip_and_local_page_link(self):
        value = manifest()
        parsed = PageParser(render_archive(value))
        self.assertEqual(len(parsed.scripts), 2)
        data = json.loads(parsed.scripts[0])
        self.assertEqual(data["tasks"], value["tasks"])
        self.assertEqual(data["topics"], list(TOPICS))
        links = [attrs for tag, attrs in parsed.tags if tag == "a"]
        self.assertTrue(any(row.get("href") == "pdf/" + "a" * 64 + ".pdf#page=2" for row in links))
        self.assertTrue(any(row.get("rel") == "noopener noreferrer" for row in links))

    def test_source_text_cannot_break_script_or_create_active_markup(self):
        attack = '</script><script>alert("x")</script><img src=x onerror=alert(1)>&\u2028\u2029'
        value = manifest()
        value["documents"][0]["title"] = attack
        value["documents"][0]["metadata_warnings"] = [attack]
        value["tasks"][0]["text_excerpt"] = attack
        value["tasks"][0]["topics"] = [attack]
        page = render_archive(value)
        parsed = PageParser(page)
        self.assertEqual(len(parsed.scripts), 2)
        self.assertFalse(any(tag == "img" for tag, _ in parsed.tags))
        self.assertIn("&lt;/script&gt;", page)
        self.assertNotIn("</script>", parsed.scripts[0])
        self.assertNotIn("<", parsed.scripts[0])
        self.assertEqual(json.loads(parsed.scripts[0])["tasks"][0]["text_excerpt"], attack)
        self.assertNotIn("innerHTML", parsed.scripts[1])

    def test_all_confirmed_official_hosts_and_no_others(self):
        for host in OFFICIAL_HOSTS:
            with self.subTest(host=host):
                value = manifest()
                value["documents"][0]["source_url"] = f"https://{host}/file.pdf?x=1&y=2"
                render_archive(value)
        for url in [
            "javascript:alert(1)",
            "http://cke.gov.pl/file.pdf",
            "file:///C:/secret",
            "//cke.gov.pl/file.pdf",
            "https://cke.gov.pl.evil.test/file.pdf",
            "https://cke.gov.pl@evil.test/file.pdf",
            "https://user:pass@cke.gov.pl/file.pdf",
            "https://cke.gov.pl:443/file.pdf",
            "https://cke.gov.pl\\@evil.test/file.pdf",
            "https://cke.gov.pl\n.evil.test/file.pdf",
            "https://127.0.0.1/file.pdf",
        ]:
            with self.subTest(url=url):
                value = manifest()
                value["documents"][0]["source_url"] = url
                with self.assertRaises(ValueError):
                    render_archive(value)

    def test_local_paths_cannot_leave_hash_named_pdf_folder(self):
        for path in [
            "../secret.pdf",
            "pdf/../secret.pdf",
            "pdf/" + "b" * 64 + ".pdf",
            "pdf/" + "a" * 64 + ".pdf#page=99",
            "C:\\Users\\secret.pdf",
            "https://cke.gov.pl/file.pdf",
            "pdf/%2e%2e/file.pdf",
            "pdf/" + "a" * 64 + ".pdf/other",
        ]:
            with self.subTest(path=path):
                value = manifest()
                value["documents"][0]["relative_path"] = path
                with self.assertRaises(ValueError):
                    render_archive(value)

    def test_unknown_fields_not_rendered_and_missing_optional_metadata_allowed(self):
        value = manifest()
        value["private"] = "NEVER-RENDER-ME"
        value["documents"][0]["unused"] = "NEVER-RENDER-ME"
        value["tasks"][0]["unused"] = "NEVER-RENDER-ME"
        del value["documents"][0]["source_agency"]
        value["documents"][0].update(
            year=None, session="", formula="", level="UNKNOWN", pair_id=None
        )
        value["tasks"][0].update(
            points=None, topics=[], text_excerpt="", classification_status="UNCLASSIFIED"
        )
        page = render_archive(value)
        self.assertNotIn("NEVER-RENDER-ME", page)
        self.assertNotIn("VERIFIED", page)
        self.assertEqual(
            json.loads(PageParser(page).scripts[0])["documents"][0]["source_agency"], "UNKNOWN"
        )

    def test_review_metadata_keeps_cover_observations_without_overwriting_source_year(self):
        value = manifest()
        value["documents"][0].update(
            source_agency="OKE",
            metadata_status="REQUIRES_REVIEW",
            metadata_warnings=["Rok z adresu różni się od okładki."],
            cover_observed_year=2003,
            cover_observed_level="EXTENDED",
            cover_observed_session="styczeń",
        )
        document = json.loads(PageParser(render_archive(value)).scripts[0])["documents"][0]
        self.assertEqual(document["year"], 2024)
        self.assertEqual(document["cover_observed_year"], 2003)
        self.assertEqual(document["metadata_status"], "REQUIRES_REVIEW")
        self.assertEqual(document["source_agency"], "OKE")

    def test_duplicates_bad_ranges_unknown_references_and_wrong_types_fail(self):
        changes = [
            lambda m: m["documents"].append(copy.deepcopy(m["documents"][0])),
            lambda m: m["tasks"].append(copy.deepcopy(m["tasks"][0])),
            lambda m: m["tasks"][0].update(document_id="missing"),
            lambda m: m["tasks"][0].update(page_start=0),
            lambda m: m["tasks"][0].update(page_end=1),
            lambda m: m["tasks"][0].update(page_start=True),
            lambda m: m["tasks"][0].update(points=-1),
            lambda m: m["tasks"][0].update(classification_status="VERIFIED"),
            lambda m: m["documents"][0].update(size_bytes=0),
            lambda m: m["documents"][0].update(metadata_status="VERIFIED"),
            lambda m: m["documents"][0].update(source_agency="UNOFFICIAL"),
            lambda m: m.update(schema_version="unexpected"),
        ]
        for change in changes:
            with self.subTest(change=change):
                value = manifest()
                change(value)
                with self.assertRaises(ValueError):
                    render_archive(value)

    def test_large_archive_renders_first_fifty_cards_but_embeds_all_records(self):
        value = manifest(5000)
        page = render_archive(value)
        parsed = PageParser(page)
        self.assertEqual(sum(tag == "article" for tag, _ in parsed.tags), 50)
        self.assertEqual(len(json.loads(parsed.scripts[0])["tasks"]), 5000)
        self.assertLess(len(page), 3_000_000)
        self.assertFalse(
            any(tag in {"iframe", "object", "embed", "img", "link"} for tag, _ in parsed.tags)
        )
        self.assertFalse(any(tag == "script" and "src" in attrs for tag, attrs in parsed.tags))
        self.assertIn("connect-src 'none'", page)
        self.assertIn("Zbiór jest niekompletny", page)
        self.assertIn('href="CZYTAJ.md"', page)
        self.assertIn("Fragmenty tekstu odczytano automatycznie", page)
        self.assertNotIn("fetch(", parsed.scripts[1])

    def test_empty_catalogue_and_documents_without_task_index_are_renderable(self):
        page = render_archive({"schema_version": "cke-archive-v1", "documents": [], "tasks": []})
        self.assertIn("Brak dokumentów i zadań", page)
        value = manifest(0)
        self.assertEqual(
            sum(tag == "article" for tag, _ in PageParser(render_archive(value)).tags), 2
        )

    @unittest.skipUnless(shutil.which("node"), "Node is required only for embedded UI logic checks")
    def test_embedded_script_filters_paginates_and_links_rules_without_network(self):
        value = manifest(65)
        other = {
            **value["documents"][0],
            "id": "other",
            "title": "Próbny arkusz OKE",
            "year": 2004,
            "level": "EXTENDED",
            "session": "czerwiec",
            "pair_id": None,
            "source_agency": "OKE",
            "metadata_status": "REQUIRES_REVIEW",
            "cover_observed_year": 2003,
            "metadata_warnings": ["Rozbieżny rok na okładce."],
        }
        value["documents"].append(other)
        value["tasks"][-1].update(
            document_id="other", topics=[], classification_status="UNCLASSIFIED"
        )
        value["tasks"][0]["classification_status"] = "REVIEWED"
        parts = PageParser(render_archive(value)).scripts
        harness = r"""
const assert=require("node:assert/strict");
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.events={};this.value="";this.disabled=false;this._text="";}
 set textContent(value){this._text=String(value);this.children=[];}
 get textContent(){return this._text+this.children.map(child=>child.textContent).join("");}
 append(...children){for(const child of children){if(child.tag==="fragment")this.children.push(...child.children);else this.children.push(child);}}
 replaceChildren(...children){this.children=[];this._text="";this.append(...children);}
 addEventListener(name,handler){this.events[name]=handler;}
}
const nodes=new Map();
const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element("div"));return nodes.get(id);},createElement:tag=>new Element(tag),createDocumentFragment:()=>new Element("fragment")};
const get=id=>document.getElementById(id);
get("view").value="tasks";
const setTimeout=handler=>{handler();return 1;},clearTimeout=()=>{};
globalThis.fetch=()=>{throw Error("Unexpected network request");};
"""
        harness += 'get("archive-data").textContent=' + json.dumps(parts[0]) + ";\n" + parts[1]
        harness += r"""
const set=(id,value)=>{get(id).value=value;get(id).events[id==="query"?"input":"change"]();};
const click=id=>get(id).events.click();
const links=node=>[...(node.tag==="a"?[node]:[]),...node.children.flatMap(links)];
assert.equal(get("results").children.length,50);assert.match(get("result-count").textContent,/65/);
assert.equal(get("previous").disabled,true);assert.equal(get("next").disabled,false);
const firstLinks=links(get("results").children[0]);
assert(firstLinks.some(a=>a.href==="pdf/"+"a".repeat(64)+".pdf#page=2"));
assert(firstLinks.some(a=>a.href==="pdf/"+"b".repeat(64)+".pdf"&&a.textContent.startsWith("Zasady oceniania")));
assert(firstLinks.filter(a=>a.href.startsWith("https:")).every(a=>a.target==="_blank"&&a.rel==="noopener noreferrer"));
click("next");assert.equal(get("results").children.length,15);assert.equal(get("next").disabled,true);
click("previous");assert.equal(get("results").children.length,50);
set("query","zolte prawdopodobienstwo");assert.match(get("result-count").textContent,/65/);
set("year","2004");assert.equal(get("results").children.length,1);assert.match(get("results").textContent,/Próbny arkusz OKE/);
assert.match(get("results").textContent,/Metadane do przeglądu/);assert.match(get("results").textContent,/Odczyt z okładki: rok 2003/);
click("reset");set("level","EXTENDED");assert.match(get("result-count").textContent,/Znaleziono: 1 /);
click("reset");set("session","czerwiec");assert.match(get("result-count").textContent,/Znaleziono: 1 /);
click("reset");set("topic","__unclassified__");assert.match(get("result-count").textContent,/Znaleziono: 1 /);
click("reset");set("topic","Funkcje");assert.match(get("result-count").textContent,/Znaleziono: 0 /);assert.equal(get("next").disabled,true);
click("reset");set("classification","REVIEWED");assert.match(get("result-count").textContent,/Znaleziono: 1 /);
click("reset");set("metadata","REQUIRES_REVIEW");assert.match(get("result-count").textContent,/Znaleziono: 1 /);
click("reset");set("view","documents");assert.equal(get("results").children.length,3);assert.equal(get("classification").disabled,true);
set("kind","ZASADY");assert.equal(get("results").children.length,1);assert.match(get("results").textContent,/Zasady oceniania/);
console.log("OFFLINE UI PASS");
"""
        result = subprocess.run(
            [shutil.which("node"), "-"],
            input=harness,
            capture_output=True,
            encoding="utf-8",
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("OFFLINE UI PASS", result.stdout)

    @unittest.skipUnless(shutil.which("node"), "Node is required only for embedded UI logic checks")
    def test_rules_follow_identical_pdf_mirrors_without_cross_pairing_or_duplicate_links(self):
        for direct_id in (False, True):
            with self.subTest(direct_id=direct_id):
                value = manifest()
                paper, rules = value["documents"]
                paper.update(
                    pair_id="warsaw-without-rules",
                    metadata_status="REQUIRES_REVIEW",
                    metadata_warnings=["Pierwsza uwaga.", "Druga uwaga."],
                )
                mirror = {
                    **paper,
                    "id": "poznan-mirror",
                    "pair_id": "rules" if direct_id else "poznan-pair",
                    "source_url": "https://oke.poznan.pl/mirror.pdf",
                }
                rules.update(pair_id=None if direct_id else "poznan-pair")
                duplicate_rules = {
                    **rules,
                    "id": "scoring-mirror",
                    "source_url": "https://oke.wroc.pl/rules.pdf",
                }
                other = {
                    **paper,
                    "id": "different-paper",
                    "sha256": "c" * 64,
                    "relative_path": "pdf/" + "c" * 64 + ".pdf",
                    "pair_id": "unrelated-pair",
                }
                unrelated = {
                    **rules,
                    "id": "unrelated-scoring",
                    "sha256": "d" * 64,
                    "relative_path": "pdf/" + "d" * 64 + ".pdf",
                    "pair_id": "unrelated-pair",
                }
                value["documents"].extend([mirror, duplicate_rules, other, unrelated])
                parts = PageParser(render_archive(value)).scripts
                program = r"""
const assert=require("node:assert/strict");
class Element {
 constructor(tag){this.tag=tag;this.children=[];this.events={};this.value="";this._text="";}
 set textContent(value){this._text=String(value);this.children=[];}
 get textContent(){return this._text+this.children.map(child=>child.textContent).join("");}
 append(...children){for(const child of children)this.children.push(...(child.tag==="fragment"?child.children:[child]));}
 replaceChildren(...children){this.children=[];this._text="";this.append(...children);}
 addEventListener(name,handler){this.events[name]=handler;}
}
const nodes=new Map();
const document={getElementById(id){if(!nodes.has(id))nodes.set(id,new Element("div"));return nodes.get(id);},createElement:tag=>new Element(tag),createDocumentFragment:()=>new Element("fragment")};
const get=id=>document.getElementById(id);get("view").value="tasks";
const setTimeout=handler=>{handler();return 1;},clearTimeout=()=>{};
globalThis.fetch=()=>{throw Error("Unexpected network request");};
"""
                program += (
                    'get("archive-data").textContent=' + json.dumps(parts[0]) + ";\n" + parts[1]
                )
                program += r"""
const card=get("results").children[0];
const flatten=node=>[node,...node.children.flatMap(flatten)];
const links=flatten(card).filter(node=>node.tag==="a"&&node.textContent.startsWith("Zasady oceniania"));
assert.equal(links.length,1);assert.equal(links[0].href,"pdf/"+"b".repeat(64)+".pdf");
assert(!flatten(card).some(node=>node.tag==="a"&&node.href==="pdf/"+"d".repeat(64)+".pdf"));
assert(card.children.some(node=>node.className==="badge review"&&node.textContent==="Metadane do przeglądu"));
assert(!card.children.some(node=>node.className==="warning"));
const warnings=card.children.find(node=>node.tag==="details"&&node.textContent.includes("Pierwsza uwaga."));
assert(warnings);assert.equal(warnings.children.filter(node=>node.className==="warning").length,2);
assert.match(warnings.children[0].textContent,/Uwagi do metadanych dokumentu \(2\)/);
console.log("MIRROR RULES PASS");
"""
                result = subprocess.run(
                    [shutil.which("node"), "-"],
                    input=program,
                    capture_output=True,
                    encoding="utf-8",
                    timeout=30,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("MIRROR RULES PASS", result.stdout)


if __name__ == "__main__":
    unittest.main()
