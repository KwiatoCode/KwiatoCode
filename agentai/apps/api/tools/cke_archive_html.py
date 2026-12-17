"""Portable public PDF archive HTML. Standard library only; no file or network I/O."""

import html
import json
import re
from urllib.parse import urlsplit

OFFICIAL_HOSTS = frozenset(
    {
        "cke.gov.pl",
        "www.cke.gov.pl",
        "bip.cke.gov.pl",
        "egzaminy.gov.pl",
        "cke.edu.pl",
        "www.cke.edu.pl",
        *{
            prefix + host
            for host in (
                "oke.wroc.pl",
                "oke.lomza.pl",
                "oke.waw.pl",
                "oke.krakow.pl",
                "oke.poznan.pl",
                "oke.gda.pl",
                "oke.jaworzno.pl",
            )
            for prefix in ("", "www.")
        },
    }
)
TOPICS = (
    "Liczby rzeczywiste",
    "Wyrażenia algebraiczne",
    "Równania i nierówności",
    "Układy równań",
    "Funkcje",
    "Ciągi",
    "Trygonometria",
    "Planimetria",
    "Geometria analityczna",
    "Stereometria",
    "Kombinatoryka",
    "Rachunek prawdopodobieństwa i statystyka",
    "Optymalizacja",
)
LEVELS = {"BASIC": "Podstawowy", "EXTENDED": "Rozszerzony", "UNKNOWN": "Nieustalony"}
KINDS = {"ARKUSZ": "Arkusz", "ZASADY": "Zasady oceniania", "OTHER": "Inny dokument"}
METADATA = {"CONFIRMED": "Metadane potwierdzone", "REQUIRES_REVIEW": "Metadane do przeglądu"}
CLASSIFICATIONS = {
    "SUGGESTED": "Temat sugerowany",
    "REVIEWED": "Klasyfikacja przejrzana",
    "UNCLASSIFIED": "Bez klasyfikacji",
}
AGENCIES = {"CKE": "CKE", "OKE": "OKE", "UNKNOWN": "Wydawca nieustalony"}
PAGE_SIZE = 50


def _text(value: object, field: str, maximum: int = 2000, *, empty: bool = False) -> str:
    if not isinstance(value, str) or len(value) > maximum or (not value.strip() and not empty):
        raise ValueError(f"Invalid {field}")
    if any(ord(char) < 32 and char not in "\n\r\t" for char in value):
        raise ValueError(f"Invalid {field}")
    return value


def _integer(
    value: object, field: str, minimum: int, maximum: int, *, nullable: bool = False
) -> int | None:
    if value is None and nullable:
        return None
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"Invalid {field}")
    return value


def _choice(value: object, allowed: dict[str, str], field: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"Invalid {field}")
    return value


def _url(value: object, field: str) -> str:
    result = _text(value, field, 3000)
    if any(char.isspace() or ord(char) < 32 for char in result) or "\\" in result:
        raise ValueError(f"Invalid {field}")
    try:
        parsed = urlsplit(result)
        if (
            parsed.scheme != "https"
            or parsed.hostname not in OFFICIAL_HOSTS
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port is not None
            or parsed.netloc != parsed.hostname
        ):
            raise ValueError(f"Invalid {field}")
    except ValueError:
        raise ValueError(f"Invalid {field}") from None
    return result


def _strings(value: object, field: str, maximum: int = 30) -> list[str]:
    if not isinstance(value, list) or len(value) > maximum:
        raise ValueError(f"Invalid {field}")
    return [_text(item, field, 2000) for item in value]


def _prepare(manifest: dict) -> dict:
    if not isinstance(manifest, dict) or manifest.get("schema_version") != "cke-archive-v1":
        raise ValueError("Invalid archive schema")
    raw_documents, raw_tasks = manifest.get("documents"), manifest.get("tasks")
    if not isinstance(raw_documents, list) or len(raw_documents) > 20000:
        raise ValueError("Invalid documents")
    if not isinstance(raw_tasks, list) or len(raw_tasks) > 200000:
        raise ValueError("Invalid tasks")
    documents, tasks = [], []
    document_ids: set[str] = set()
    for row in raw_documents:
        if not isinstance(row, dict):
            raise ValueError("Invalid document")
        identifier = _text(row.get("id"), "document id", 300)
        if identifier in document_ids:
            raise ValueError("Duplicate document id")
        document_ids.add(identifier)
        sha = row.get("sha256")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError("Invalid document hash")
        path = row.get("relative_path")
        if path != f"pdf/{sha}.pdf":
            raise ValueError("Invalid local PDF path")
        pair = row.get("pair_id")
        record = {
            "id": identifier,
            "title": _text(row.get("title"), "title"),
            "year": _integer(row.get("year"), "year", 1900, 2100, nullable=True),
            "session": _text(row.get("session"), "session", 200, empty=True),
            "formula": _text(row.get("formula"), "formula", 200, empty=True),
            "level": _choice(row.get("level"), LEVELS, "level"),
            "kind": _choice(row.get("kind"), KINDS, "kind"),
            "sha256": sha,
            "size_bytes": _integer(row.get("size_bytes"), "size_bytes", 1, 1_000_000_000),
            "source_url": _url(row.get("source_url"), "source URL"),
            "landing_url": _url(row.get("landing_url"), "landing URL"),
            "relative_path": path,
            "pair_id": None if pair is None else _text(pair, "pair id", 300),
            "metadata_status": _choice(row.get("metadata_status"), METADATA, "metadata status"),
            "source_agency": _choice(
                row.get("source_agency", "UNKNOWN"), AGENCIES, "source agency"
            ),
            "metadata_warnings": _strings(row.get("metadata_warnings", []), "metadata warning"),
        }
        for key in ("cover_observed_year", "cover_observed_level", "cover_observed_session"):
            if key in row and row[key] is not None:
                record[key] = (
                    _integer(row[key], key, 1900, 2100)
                    if key.endswith("year")
                    else _text(row[key], key, 200, empty=True)
                )
        documents.append(record)
    task_ids: set[str] = set()
    for row in raw_tasks:
        if not isinstance(row, dict):
            raise ValueError("Invalid task")
        identifier = _text(row.get("id"), "task id", 300)
        if identifier in task_ids:
            raise ValueError("Duplicate task id")
        task_ids.add(identifier)
        document_id = _text(row.get("document_id"), "task document id", 300)
        if document_id not in document_ids:
            raise ValueError("Unknown task document")
        start = _integer(row.get("page_start"), "page_start", 1, 10000)
        end = _integer(row.get("page_end"), "page_end", 1, 10000)
        if start is None or end is None or end < start:
            raise ValueError("Invalid page range")
        tasks.append(
            {
                "id": identifier,
                "document_id": document_id,
                "number": _text(row.get("number"), "task number", 80),
                "page_start": start,
                "page_end": end,
                "points": _integer(row.get("points"), "points", 0, 100, nullable=True),
                "topics": _strings(row.get("topics"), "topic"),
                "classification_status": _choice(
                    row.get("classification_status"), CLASSIFICATIONS, "classification status"
                ),
                "text_excerpt": _text(row.get("text_excerpt"), "excerpt", 30000, empty=True),
            }
        )
    return {
        "schema_version": "cke-archive-v1",
        "documents": documents,
        "tasks": tasks,
        "topics": list(TOPICS),
        "labels": {
            "levels": LEVELS,
            "kinds": KINDS,
            "metadata": METADATA,
            "classifications": CLASSIFICATIONS,
            "agencies": AGENCIES,
        },
    }


def _link(url: str, label: str, *, external: bool = False) -> str:
    extra = (
        ' target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer"'
        if external
        else ""
    )
    return f'<a href="{html.escape(url, quote=True)}"{extra}>{html.escape(label)}</a>'


def _fallback(data: dict) -> str:
    docs = {row["id"]: row for row in data["documents"]}
    values = data["tasks"] or data["documents"]
    cards = []
    for item in values[:PAGE_SIZE]:
        task = item if "document_id" in item else None
        doc = docs[task["document_id"]] if task else item
        heading = f"Zadanie {task['number']} — {doc['title']}" if task else doc["title"]
        fragment = f"#page={task['page_start']}" if task else ""
        status = f"{AGENCIES[doc['source_agency']]} · {METADATA[doc['metadata_status']]}"
        excerpt = html.escape(task["text_excerpt"][:1000]) if task else ""
        cards.append(
            '<article class="card"><h2>'
            + html.escape(heading)
            + "</h2><p>"
            + html.escape(status)
            + '</p><p class="excerpt">'
            + excerpt
            + '</p><p class="links">'
            + _link(doc["relative_path"] + fragment, "Otwórz lokalny PDF")
            + " "
            + _link(doc["source_url"], "Oficjalne źródło", external=True)
            + "</p></article>"
        )
    return "".join(cards) or '<p class="empty">Brak dokumentów i zadań w tym katalogu.</p>'


_STYLE = r"""
:root{color-scheme:light;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#172538;background:#f4f6fa}
*{box-sizing:border-box}body{margin:0}main{max-width:1240px;margin:0 auto;padding:32px 22px 60px}h1{font-size:clamp(28px,4vw,42px);margin:0 0 12px;letter-spacing:-.03em}h2{font-size:20px;margin:12px 0;overflow-wrap:anywhere}p{line-height:1.6}a{color:#174d9b;text-underline-offset:3px}:focus-visible{outline:3px solid #2769c5;outline-offset:3px}.eyebrow{font-size:12px;font-weight:700;letter-spacing:.12em;color:#496580}.intro{max-width:850px}.muted{color:#586a7d;font-size:14px}.stats{display:flex;gap:12px;flex-wrap:wrap;margin:24px 0}.stats span{padding:10px 14px;border:1px solid #d5dfeb;background:white;border-radius:10px}.filters{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;border:1px solid #d5dfeb;padding:20px;background:white;border-radius:14px}.filters label{min-width:0;display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:650}.search{grid-column:span 2}input,select,button{font:inherit;min-height:43px;border:1px solid #b8c6d5;border-radius:8px;padding:9px 11px;background:white;color:inherit;min-width:0}.filters input,.filters select{width:100%;max-width:100%}button{cursor:pointer;font-weight:600}button:disabled{opacity:.5;cursor:default}.reset{align-self:end}.list{display:grid;gap:14px}.card{padding:22px;background:white;border:1px solid #d5dfeb;border-radius:12px}.badges,.links{display:flex;flex-wrap:wrap;gap:10px}.badge{display:inline-block;padding:4px 9px;border-radius:6px;background:#eaf0f8;font-size:12px}.review{background:#fff1cf;color:#704b00}.excerpt{white-space:pre-line;font-size:14px;overflow-wrap:anywhere}.links a{display:inline-block;padding:5px 0;margin-right:12px}.warning{border-left:3px solid #be8b1c;padding:8px 12px;background:#fff8e7;font-size:14px}.pagination{display:flex;gap:18px;align-items:center;justify-content:center;margin:22px 0}.count{min-height:24px;margin:20px 0 12px}code{font-size:11px;overflow-wrap:anywhere}.empty{padding:24px;background:white;border-radius:12px}details{margin-top:15px}summary{cursor:pointer;font-size:13px}footer{margin-top:28px;border-top:1px solid #d5dfeb;padding-top:16px}noscript{display:block;padding:14px;background:#fff1cf}@media(max-width:760px){.filters{grid-template-columns:repeat(2,minmax(0,1fr))}main{padding:24px 14px}.card{padding:17px}}@media(max-width:420px){.filters{grid-template-columns:minmax(0,1fr)}.search{grid-column:auto}.pagination{gap:8px;font-size:13px}}
"""
_SCRIPT = r"""
"use strict";
(()=>{
 const data=JSON.parse(document.getElementById("archive-data").textContent);
 const labels=data.labels,docs=new Map(data.documents.map(d=>[d.id,d])),tasksByDoc=new Map(),rulesByPair=new Map(),documentsByHash=new Map();
 const norm=v=>String(v??"").toLocaleLowerCase("pl").replaceAll("ł","l").normalize("NFKD").replace(/[\u0300-\u036f]/g,"");
 for(const task of data.tasks){if(!tasksByDoc.has(task.document_id))tasksByDoc.set(task.document_id,[]);tasksByDoc.get(task.document_id).push(task);}
 for(const d of data.documents){if(!documentsByHash.has(d.sha256))documentsByHash.set(d.sha256,[]);documentsByHash.get(d.sha256).push(d);if(d.kind==="ZASADY"&&d.pair_id){if(!rulesByPair.has(d.pair_id))rulesByPair.set(d.pair_id,[]);rulesByPair.get(d.pair_id).push(d);}}
 const searchDoc=d=>[d.title,d.year,d.session,d.formula,labels.levels[d.level],labels.kinds[d.kind],labels.agencies[d.source_agency],...d.metadata_warnings].join(" ");
 const docSearch=new Map(data.documents.map(d=>[d.id,norm(searchDoc(d))]));
 const taskSearch=new Map(data.tasks.map(t=>[t.id,norm([docSearch.get(t.document_id),t.number,t.text_excerpt,...t.topics].join(" "))]));
 const fields=Object.fromEntries(["view","query","year","level","session","topic","metadata","classification","kind"].map(id=>[id,document.getElementById(id)]));
 const list=document.getElementById("results"),status=document.getElementById("result-count"),position=document.getElementById("page-position");
 const previous=document.getElementById("previous"),next=document.getElementById("next");let filtered=[],page=0,timer;
 function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n;}
 function option(select,value,label){const n=node("option",label);n.value=value;select.append(n);}
 for(const year of [...new Set(data.documents.map(d=>d.year))].sort((a,b)=>(b??0)-(a??0)))option(fields.year,year===null?"unknown":String(year),year===null?"Rok nieustalony":String(year));
 for(const [key,value] of Object.entries(labels.levels))option(fields.level,key,value);
 for(const session of [...new Set(data.documents.map(d=>d.session))].sort((a,b)=>a.localeCompare(b,"pl")))option(fields.session,session||"__empty__",session||"Sesja nieustalona");
 const topics=[...new Set([...data.topics,...data.tasks.flatMap(t=>t.topics)])];
 for(const topic of topics)option(fields.topic,topic,topic);
 option(fields.topic,"__unclassified__","Bez klasyfikacji");
 for(const [key,value] of Object.entries(labels.metadata))option(fields.metadata,key,value);
 for(const [key,value] of Object.entries(labels.classifications))option(fields.classification,key,value);
 for(const [key,value] of Object.entries(labels.kinds))option(fields.kind,key,value);
 if(!data.tasks.length)fields.view.value="documents";
 function link(href,title,external=false){const a=node("a",title);a.href=href;if(external){a.target="_blank";a.rel="noopener noreferrer";a.referrerPolicy="no-referrer";}return a;}
 function matchingRules(doc){const values=[];for(const copy of documentsByHash.get(doc.sha256)??[doc]){if(!copy.pair_id)continue;const direct=docs.get(copy.pair_id);if(direct?.kind==="ZASADY")values.push(direct);values.push(...(rulesByPair.get(copy.pair_id)??[]));}return [...new Map(values.filter(d=>d.sha256!==doc.sha256).map(d=>[d.sha256,d])).values()];}
 function card(item){const task=fields.view.value==="tasks"?item:null,doc=task?docs.get(task.document_id):item;
  const article=node("article",undefined,"card"),badges=node("div",undefined,"badges");
  for(const text of [labels.agencies[doc.source_agency],labels.kinds[doc.kind],doc.year??"Rok nieustalony",labels.levels[doc.level],doc.session||"Sesja nieustalona"]){badges.append(node("span",String(text),"badge"));}
  article.append(badges,node("h2",task?`Zadanie ${task.number} — ${doc.title}`:doc.title));
  article.append(node("p",labels.metadata[doc.metadata_status],doc.metadata_status==="REQUIRES_REVIEW"?"badge review":"badge"));
  if(task){article.append(node("p",`${labels.classifications[task.classification_status]} · ${task.topics.length?task.topics.join(" · "):"Temat nieprzypisany"}`,"muted"));
   article.append(node("p",`Strony ${task.page_start}${task.page_end!==task.page_start?"–"+task.page_end:""} · ${task.points===null?"Punktacja nieustalona":task.points+" pkt"}`,"muted"));
   const excerpt=task.text_excerpt.trim();article.append(node("p",excerpt?excerpt.slice(0,1000)+(excerpt.length>1000?"…":""):"Brak odczytanego fragmentu. Otwórz stronę oryginalnego PDF.","excerpt"));
  }else article.append(node("p",`Formuła: ${doc.formula||"nieustalona"} · Zadania w indeksie: ${(tasksByDoc.get(doc.id)??[]).length}`,"muted"));
  if(doc.metadata_warnings.length){const warnings=node("details");warnings.append(node("summary",`Uwagi do metadanych dokumentu (${doc.metadata_warnings.length})`));for(const warning of doc.metadata_warnings)warnings.append(node("p",warning,"warning"));article.append(warnings);}
  const observed=[];if(doc.cover_observed_year!==undefined)observed.push(`rok ${doc.cover_observed_year}`);if(doc.cover_observed_level!==undefined)observed.push(`poziom ${labels.levels[doc.cover_observed_level]??doc.cover_observed_level}`);if(doc.cover_observed_session!==undefined)observed.push(`sesja ${doc.cover_observed_session}`);
  if(observed.length)article.append(node("p","Odczyt z okładki: "+observed.join(" · "),"muted"));
  const links=node("p",undefined,"links");links.append(link(doc.relative_path+(task?"#page="+task.page_start:""),task?"Otwórz zadanie w lokalnym PDF":"Otwórz lokalny PDF"),link(doc.source_url,"Oficjalne źródło ↗",true),link(doc.landing_url,"Strona publikacji ↗",true));
  for(const rules of matchingRules(doc))links.append(link(rules.relative_path,"Zasady oceniania — "+rules.title));
  article.append(links);
  const detail=node("details"),summary=node("summary","Pochodzenie i identyfikacja pliku");detail.append(summary,node("p",`ID: ${doc.id} · Formuła: ${doc.formula||"nieustalona"} · ${doc.size_bytes.toLocaleString("pl-PL")} bajtów`,"muted"),node("code",doc.sha256));article.append(detail);return article;
 }
 function display(){const start=page*50,chunk=filtered.slice(start,start+50),fragment=document.createDocumentFragment();for(const item of chunk)fragment.append(card(item));if(!chunk.length)fragment.append(node("p","Brak wyników dla wybranych filtrów. Zmień kryteria lub wyczyść filtry.","empty"));list.replaceChildren(fragment);status.textContent=`Znaleziono: ${filtered.length.toLocaleString("pl-PL")} ${fields.view.value==="tasks"?"zadań":"dokumentów"}. Wyświetlono ${chunk.length?start+1:0}–${start+chunk.length}.`;position.textContent=`Strona ${filtered.length?page+1:0} z ${Math.ceil(filtered.length/50)}`;previous.disabled=page===0;next.disabled=start+50>=filtered.length;}
 function refresh(){page=0;const taskView=fields.view.value==="tasks";fields.classification.disabled=!taskView;const words=norm(fields.query.value).split(/\s+/).filter(Boolean),topic=fields.topic.value;
  filtered=(taskView?data.tasks:data.documents).filter(item=>{const task=taskView?item:null,doc=task?docs.get(task.document_id):item;
   if(fields.year.value&&fields.year.value!==(doc.year===null?"unknown":String(doc.year)))return false;
   if(fields.level.value&&fields.level.value!==doc.level)return false;
   if(fields.session.value&&fields.session.value!==(doc.session||"__empty__"))return false;
   if(fields.metadata.value&&fields.metadata.value!==doc.metadata_status)return false;
   if(fields.kind.value&&fields.kind.value!==doc.kind)return false;
   if(task&&fields.classification.value&&fields.classification.value!==task.classification_status)return false;
   const related=task?[task]:(tasksByDoc.get(doc.id)??[]);
   if(topic==="__unclassified__"&&(related.length&&!related.some(t=>!t.topics.length)))return false;
   if(topic&&topic!=="__unclassified__"&&!related.some(t=>t.topics.includes(topic)))return false;
   const searchable=task?taskSearch.get(task.id):docSearch.get(doc.id);return words.every(word=>searchable.includes(word));
  });display();
 }
 for(const [id,field] of Object.entries(fields)){field.disabled=false;field.addEventListener(id==="query"?"input":"change",()=>{clearTimeout(timer);timer=setTimeout(refresh,id==="query"?120:0);});}
 document.getElementById("filters").addEventListener("submit",event=>{event.preventDefault();clearTimeout(timer);refresh();});
 const reset=document.getElementById("reset");reset.disabled=false;reset.addEventListener("click",()=>{for(const [id,field] of Object.entries(fields))if(id!=="view")field.value="";clearTimeout(timer);refresh();});
 previous.addEventListener("click",()=>{if(page>0){page--;display();}});next.addEventListener("click",()=>{if((page+1)*50<filtered.length){page++;display();}});refresh();
})();
"""


def render_archive(manifest: dict) -> str:
    """Return one HTML document; the caller writes it beside its ``pdf`` folder.

    Invalid URLs, paths and references fail closed. Extra manifest fields are ignored.
    Rendering performs no I/O and does not approve the metadata or the tasks.
    """
    data = _prepare(manifest)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for char, escaped in (
        ("&", r"\u0026"),
        ("<", r"\u003c"),
        (">", r"\u003e"),
        ("\u2028", r"\u2028"),
        ("\u2029", r"\u2029"),
    ):
        payload = payload.replace(char, escaped)
    count_documents, count_tasks = len(data["documents"]), len(data["tasks"])
    review = sum(row["metadata_status"] == "REQUIRES_REVIEW" for row in data["documents"])
    filters = [
        ("year", "Rok", "Wszystkie lata"),
        ("level", "Poziom", "Wszystkie poziomy"),
        ("session", "Sesja", "Wszystkie sesje"),
        ("topic", "Temat", "Wszystkie tematy"),
        ("metadata", "Stan metadanych", "Wszystkie stany"),
        ("classification", "Stan klasyfikacji", "Wszystkie stany"),
        ("kind", "Rodzaj dokumentu", "Wszystkie rodzaje"),
    ]
    controls = "".join(
        f'<label for="{key}">{label}<select id="{key}" disabled><option value="">{all_label}</option></select></label>'
        for key, label, all_label in filters
    )
    return f"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'none'; img-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<title>Biblioteka arkuszy i zadań — lokalne archiwum</title><style>{_STYLE}</style></head>
<body><main><header><p class="eyebrow">AGENTAI KOREPETYCJE / LOKALNE ARCHIWUM</p><h1>Arkusze i zadania maturalne</h1>
<p class="warning"><strong>Zbiór jest niekompletny.</strong> Zakres pobranych roczników, brakujące dokumenty i ograniczenia opisuje <a href="CZYTAJ.md">raport pokrycia — CZYTAJ.md</a>.</p>
<p class="intro">Publiczne dokumenty CKE i OKE zapisane lokalnie, z indeksem zadań. Wyszukiwanie i filtry działają bez Internetu. Oficjalne strony otwierają się dopiero po wybraniu linku.</p>
<p class="muted">Fragmenty tekstu odczytano automatycznie; mogą zawierać błędy i służą do wyszukiwania. Pełną treść, wzory i rysunki sprawdź w oryginalnym PDF. Przypisanie tematu oznaczone jako sugestia wymaga sprawdzenia.</p>
<div class="stats"><span>Dokumenty: <strong>{count_documents}</strong></span><span>Zadania w indeksie: <strong>{count_tasks}</strong></span><span>Dokumenty z metadanymi do przeglądu: <strong>{review}</strong></span></div></header>
<form class="filters" id="filters"><label for="view">Widok<select id="view" disabled><option value="tasks">Zadania</option><option value="documents">Dokumenty</option></select></label>
<label for="query" class="search">Szukaj w metadanych i odczytanym tekście<input id="query" type="search" maxlength="300" placeholder="Np. równanie, procent, maj 2024" disabled></label>
<button type="button" id="reset" class="reset" disabled>Wyczyść filtry</button>{controls}</form>
<noscript>JavaScript jest wyłączony. Poniżej pierwsze 50 pozycji; wszystkie lokalne PDF pozostają dostępne w folderze pdf. Włącz JavaScript, aby filtrować i przeglądać kolejne strony. Katalog nie korzysta z sieci.</noscript>
<p id="result-count" class="count" role="status" aria-live="polite">Pierwsze {min(PAGE_SIZE, count_tasks or count_documents)} pozycji.</p>
<section id="results" class="list" aria-label="Wyniki biblioteki">{_fallback(data)}</section>
<nav class="pagination" aria-label="Strony wyników"><button id="previous" type="button" disabled>Poprzednia</button><span id="page-position"></span><button id="next" type="button" disabled>Następna</button></nav>
<footer class="muted">Status metadanych i klasyfikacji nie jest potwierdzeniem poprawności matematycznej zadania ani zatwierdzeniem materiału. Dokumenty „Zasady oceniania” zawierają odpowiedzi i rozwiązania. Katalog obejmuje pliki obecne w tym lokalnym zbiorze.</footer>
<script id="archive-data" type="application/json">{payload}</script><script>{_SCRIPT}</script></main></body></html>"""
