"""Read-only extraction of task references from pdftotext -layout output.

Heuristic labels are suggestions, never a verification of an official task.
No answers are interpreted or graded and no network, database or AI is used.
"""

from dataclasses import dataclass, field
from hashlib import sha256
import re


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
_TOPIC_PATTERNS = (
    r"procent|logarytm|potęg|pierwiastk|liczb\w* (?:rzeczywist|wymiern|niewymiern)",
    r"wyrażeni\w* algebraiczn|wielomian|rozkład\w* na czynniki|wzor\w* skróconego|wzór skróconego",
    r"równani|nierównoś|nierównosc",
    r"układ\w* równań|uklad\w* rownan",
    r"funkcj|wykres|dziedzin|parabol",
    r"ciąg\w* (?:arytmetyczn|geometryczn)|ciag\w* (?:arytmetyczn|geometryczn)|wyraz\w* ciągu|wyraz\w* ciagu",
    r"trygonometr|sinus|cosinus|tangens|cotangens|\b(?:sin|cos|tg|ctg)\s*[αβγa-z(]",
    r"trójkąt|trojkat|prostokąt|prostokat|trapez|romb|równoległobok|okręg|okrag|wielokąt|wielokat",
    r"układ\w* współrzędnych|uklad\w* wspolrzednych|współrzędn|wspolrzedn|równani\w* prostej|symetraln",
    r"ostrosłup|ostroslup|graniastosłup|graniastoslup|prostopadłościan|prostopadloscian|sześcian|szescian|stożek|stozek|walec|kuli|objętoś|objetos",
    r"kombinacj|permutacj|wariacj|na ile sposobów|na ile sposobow|liczb\w* sposobów|liczb\w* sposobow",
    r"prawdopodobień|prawdopodobien|losuj|losowa|median|średni\w* arytmetyczn|sredni\w* arytmetyczn|odchyleni\w* standard|rozstęp|rozstep",
    r"optymal|największ\w* (?:pol|objęto|objet|przych|zysk)|najmniejsz\w* (?:koszt|pol|długo|dlugo)|maksymaliz|minimaliz",
)
_HEADING = re.compile(
    r"^[ \t]*Z[ \t]*a[ \t]*d[ \t]*a[ \t]*n[ \t]*i[ \t]*e[ \t]*"
    r"(?P<number>\d{1,3}(?:[ \t]*\.[ \t]*\d{1,3})?)[ \t]*\.?(?=$|[ \t]|\()(?P<rest>.*)$",
    re.IGNORECASE,
)
_POINTS = re.compile(
    r"^\s*\(\s*(?:0\s*[–—−-]\s*(?P<range>\d{1,2})|(?P<single>\d{1,2})\s*pkt\.?)\s*\)",
    re.IGNORECASE,
)
_PART = re.compile(r"^\s*ARKUSZ\s+(?P<part>I|II)\s*(?:[–—:-].*)?$", re.IGNORECASE)
_FOOTER = re.compile(
    r"^\s*(?:Strona\s+\d+(?:\s+z\s+\d+)?|Wypełnia egzaminator(?:\s+.*)?)\s*$", re.IGNORECASE
)


@dataclass
class _Block:
    number: str
    points: int | None
    page_start: int
    page_end: int
    part: int
    lines: list[str] = field(default_factory=list)


def _heading(line: str) -> tuple[str, int | None] | None:
    # Some layouts put the examiner's task number in a separate left column.
    # Accept that narrow prefix only when it agrees with the actual heading.
    margin = re.match(r'^\s*(?P<number>\d{1,3}(?:\.\d{1,3})?)\.?\s+(?P<heading>Z.*)$', line, re.IGNORECASE)
    candidate = margin['heading'] if margin is not None else line
    match = _HEADING.fullmatch(candidate)
    if match is None:
        return None
    components = re.sub(r"\s+", "", match["number"]).split(".")
    if not 1 <= int(components[0]) <= 100 or components[0].startswith("0"):
        return None
    if len(components) == 2 and (
        not 1 <= int(components[1]) <= 99 or components[1].startswith("0")
    ):
        return None
    if margin is not None and margin['number'] != '.'.join(components):
        return None
    rest = match["rest"].strip()
    # A grading table contains successive task/score numbers, not task prose.
    if rest and re.fullmatch(r"[\d\s.]+", rest):
        return None
    if rest.startswith("."):
        return None
    points = _POINTS.match(rest)
    return ".".join(components), int(points["range"] or points["single"]) if points else None


def _topics(text: str) -> list[str]:
    normalized = text.casefold()
    return [
        topic
        for topic, pattern in zip(TOPICS, _TOPIC_PATTERNS, strict=True)
        if re.search(pattern, normalized)
    ]


def _excerpt(text: str, limit: int = 500) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    fragment = text[: limit - 1]
    if not text[limit - 1].isspace() and not fragment[-1].isspace():
        fragment = fragment.rsplit(" ", 1)[0] if " " in fragment else ""
    return fragment.rstrip() + "…"


def extract_tasks(document: dict, text: str) -> list[dict]:
    """Return stable task references; page 1 always means PDF physical page 1."""
    if not isinstance(document.get("id"), str) or not document["id"].strip():
        raise ValueError("A nonempty document id is required")
    if document.get("kind") != "ARKUSZ":
        return []
    if not isinstance(text, str):
        raise TypeError("pdftotext output must be a string")
    blocks: list[_Block] = []
    current: _Block | None = None
    part = 0
    part_label: str | None = None
    for page_number, page in enumerate(text.split("\f"), 1):
        for line in page.splitlines():
            section = _PART.fullmatch(line)
            if section is not None:
                observed_part = section["part"].upper()
                if observed_part != part_label:
                    current = None
                    part += 1
                    part_label = observed_part
                continue
            if _FOOTER.fullmatch(line):
                continue
            found = _heading(line)
            if found is not None:
                number, points = found
                if current is not None and current.number == number and current.part == part:
                    current.page_end = page_number
                    if current.points is None:
                        current.points = points
                    continue
                current = _Block(number, points, page_number, page_number, part, [line.strip()])
                blocks.append(current)
            elif current is not None and line.strip():
                current.lines.append(line.strip())
                current.page_end = page_number

    tasks: list[dict] = []
    common: _Block | None = None
    for index, block in enumerate(blocks):
        next_block = blocks[index + 1] if index + 1 < len(blocks) else None
        is_parent = (
            "." not in block.number
            and next_block is not None
            and next_block.number.startswith(block.number + ".")
            and next_block.part == block.part
        )
        if is_parent:
            common = block
            continue
        if common is not None and (
            common.part != block.part or not block.number.startswith(common.number + ".")
        ):
            common = None
        page_start = common.page_start if common is not None else block.page_start
        lines = (common.lines if common is not None else []) + block.lines
        body = "\n".join(lines)
        topics = _topics(body)
        excerpt_body = (
            _excerpt(" ".join(common.lines), 200) + " " if common is not None else ""
        ) + " ".join(block.lines)
        identity = f"{document['id']}\x1f{block.number}\x1f{page_start}"
        tasks.append(
            {
                "id": sha256(identity.encode("utf-8")).hexdigest(),
                "document_id": document["id"],
                "number": block.number,
                "page_start": page_start,
                "page_end": max(page_start, block.page_end),
                "points": block.points,
                "topics": topics,
                "classification_status": "SUGGESTED" if topics else "UNCLASSIFIED",
                "text_excerpt": _excerpt(excerpt_body),
            }
        )
    return tasks


def classify_document_cover(text: str) -> dict:
    """Read only explicit first-page labels; do not infer session from a month."""
    cover = text.split("\f", 1)[0]
    warnings: list[str] = []
    years: set[int] = set()
    year_context = re.compile(
        r"egzamin\s+maturalny|\brok\b|\bdata\b|\btermin\b|"
        r"stycz|lutego|marca|kwiet|maj|czerw|lipca|sierp|wrze|paźdz|pazdz|listop|grud",
        re.IGNORECASE,
    )
    for line in cover.splitlines():
        # A formula year describes the exam format, not the date of this session.
        line = re.sub(r"\bformu[łl]a\s+(?:19[89]\d|20\d{2})\b", "", line, flags=re.IGNORECASE)
        if year_context.search(line) or re.fullmatch(
            r"\s*(?:19[89]\d|20\d{2})\s*(?:r\.?)?\s*", line
        ):
            years.update(
                int(value) for value in re.findall(r"(?<!\d)(19[89]\d|20\d{2})(?!\d)", line)
            )
    levels = set()
    if re.search(r"poziom\s+podstawowy", cover, re.IGNORECASE):
        levels.add("BASIC")
    if re.search(r"poziom\s+rozszerzony", cover, re.IGNORECASE):
        levels.add("EXTENDED")
    months: set[int] = set()
    month_words = (
        r"stycze[ńn]|stycznia",
        r"luty|lutego",
        r"marzec|marca",
        r"kwiecie[ńn]|kwietnia",
        r"maj|maja",
        r"czerwiec|czerwca",
        r"lipiec|lipca",
        r"sierpie[ńn]|sierpnia",
        r"wrzesie[ńn]|wrze[śs]nia",
        r"pa[źz]dziernik|pa[źz]dziernika",
        r"listopad|listopada",
        r"grudzie[ńn]|grudnia",
    )
    for month, words in enumerate(month_words, 1):
        if re.search(r"\b(?:" + words + r")\b", cover, re.IGNORECASE):
            months.add(month)
    for line in cover.splitlines():
        if re.search(r"\b(?:data|termin)\b", line, re.IGNORECASE):
            for value in re.findall(
                r"(?<!\d)\d{1,2}[./-](\d{1,2})[./-](?:19[89]\d|20\d{2})(?!\d)", line
            ):
                if 1 <= int(value) <= 12:
                    months.add(int(value))
    sessions = set()
    for value, expression in (
        ("GLOWNA", r"(?:sesj\w*|termin\w*)\s+główn\w*|(?:sesj\w*|termin\w*)\s+glown\w*"),
        ("DODATKOWA", r"(?:sesj\w*|termin\w*)\s+dodatkow\w*"),
        ("POPRAWKOWA", r"(?:sesj\w*|termin\w*|egzamin\w*)\s+poprawkow\w*"),
    ):
        if re.search(expression, cover, re.IGNORECASE):
            sessions.add(value)
    for label, values in (
        ("roku", years),
        ("miesiąca", months),
        ("poziomu", levels),
        ("sesji", sessions),
    ):
        if not values:
            warnings.append(f"Brak jawnego oznaczenia {label} na pierwszej stronie.")
        elif len(values) > 1:
            warnings.append(
                f"Niejednoznaczne oznaczenia {label} na pierwszej stronie; wymagany przegląd."
            )
    return {
        "cover_observed_year": next(iter(years)) if len(years) == 1 else None,
        "cover_observed_month": next(iter(months)) if len(months) == 1 else None,
        "cover_observed_level": next(iter(levels)) if len(levels) == 1 else None,
        "cover_observed_session": next(iter(sessions)) if len(sessions) == 1 else None,
        "metadata_warnings": warnings,
    }
