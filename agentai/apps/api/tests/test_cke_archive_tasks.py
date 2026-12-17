"""Synthetic text only: no official task statements or PDFs are stored here."""

import pytest

from tools.cke_archive_tasks import TOPICS, classify_document_cover, extract_tasks

DOCUMENT = {"id": "synthetic-2024-basic", "kind": "ARKUSZ", "sha256": "a" * 64}


def test_physical_pages_points_and_stable_identity():
    text = "Syntetyczna okładka\fZadanie 1. (0–1)\nOblicz procent liczby.\nZadanie 2 (2 pkt)\nRozwiąż równanie.\fDalszy opis drugiego zadania."
    tasks = extract_tasks(DOCUMENT, text)
    assert [task["number"] for task in tasks] == ["1", "2"]
    assert [(task["page_start"], task["page_end"]) for task in tasks] == [(2, 2), (2, 3)]
    assert [task["points"] for task in tasks] == [1, 2]
    assert tasks == extract_tasks(DOCUMENT, text)
    assert tasks[0]["id"] != tasks[1]["id"]
    assert extract_tasks({**DOCUMENT, "id": "other"}, text)[0]["id"] != tasks[0]["id"]
    assert tasks[0]["topics"] == ["Liczby rzeczywiste"]
    assert all(task["classification_status"] == "SUGGESTED" for task in tasks)


def test_shared_introduction_is_attached_to_children_without_a_parent_duplicate():
    text = "Okładka\fZadanie 7. (0–4)\nDane są współrzędne punktów.\fZadanie 7.1. (0–1)\nOblicz długość.\nZadanie 7.2. (0–3)\nUzasadnij zależność."
    tasks = extract_tasks(DOCUMENT, text)
    assert [task["number"] for task in tasks] == ["7.1", "7.2"]
    assert [task["points"] for task in tasks] == [1, 3]
    assert all(task["page_start"] == 2 and task["page_end"] == 3 for task in tasks)
    assert all("Dane są współrzędne" in task["text_excerpt"] for task in tasks)
    assert all("Geometria analityczna" in task["topics"] for task in tasks)
    assert "7.2." in tasks[1]["text_excerpt"]


def test_missing_child_points_do_not_inherit_the_total_parent_score():
    tasks = extract_tasks(
        DOCUMENT, "Zadanie 1. (0–5)\nWprowadzenie.\nZadanie 1.1.\nCzęść pierwsza."
    )
    assert len(tasks) == 1
    assert tasks[0]["points"] is None


@pytest.mark.parametrize(
    "heading,number,points",
    [
        ("Zadanie 1. (0–1)", "1", 1),
        ("Zadanie 100 (2 pkt)", "100", 2),
        ("Zadanie 2.99. (0 - 4)", "2.99", 4),
        ("  Z a d a n i e  8 . 2 . (0—3)", "8.2", 3),
        ("ZADANIE 17.", "17", None),
        ("Zadanie 2. (0−2)", "2", 2),
    ],
)
def test_tolerant_headings(heading, number, points):
    result = extract_tasks(DOCUMENT, heading + "\nTreść syntetyczna.")
    assert len(result) == 1
    assert result[0]["number"] == number
    assert result[0]["points"] == points


@pytest.mark.parametrize(
    "not_heading",
    [
        "Wypełnia egzaminator Zadanie 1. (0–1)",
        "Nr zadania 1 2 3",
        "Zadanie 1 2 3 4",
        "Zadanie 1. 0 1",
        "1. x + y = 4",
        "Zadanie 0.",
        "Zadanie 101.",
        "Zadanie 1.0.",
        "Zadanie 1.100.",
        "Zadanie 1.2.3.",
        "Zadanie 01.",
        "Porównaj z Zadanie 2.",
    ],
)
def test_tables_equations_and_invalid_numbers_are_not_task_headings(not_heading):
    assert extract_tasks(DOCUMENT, not_heading) == []


def test_repeated_continuation_heading_does_not_create_another_task():
    tasks = extract_tasks(
        DOCUMENT,
        "Zadanie 3. (0–2)\nPierwsza część.\fZadanie 3. (ciąg dalszy)\nDruga część.\nStrona 2 z 2",
    )
    assert len(tasks) == 1
    assert tasks[0]["page_start"] == 1 and tasks[0]["page_end"] == 2
    assert "Druga część." in tasks[0]["text_excerpt"]
    assert "Strona 2" not in tasks[0]["text_excerpt"]


def test_historical_parts_reset_numbering_and_shared_context():
    text = "Arkusz I\nZadanie 1.\nWspólna informacja.\nZadanie 1.1.\nCzęść I.\fArkusz II\nZadanie 1.\nNowy samodzielny problem."
    tasks = extract_tasks(DOCUMENT, text)
    assert [task["number"] for task in tasks] == ["1.1", "1"]
    assert tasks[1]["page_start"] == 2
    assert "Wspólna informacja" not in tasks[1]["text_excerpt"]
    assert tasks[0]["id"] != tasks[1]["id"]


def test_repeated_part_page_header_does_not_cut_a_task():
    tasks = extract_tasks(
        DOCUMENT, "Arkusz I\nZadanie 1.\nPierwsza strona.\fArkusz I\nKontynuacja."
    )
    assert len(tasks) == 1
    assert tasks[0]["page_end"] == 2
    assert "Kontynuacja" in tasks[0]["text_excerpt"]


def test_excerpt_is_plain_bounded_and_keeps_child_text_after_long_introduction():
    tasks = extract_tasks(
        DOCUMENT,
        "Zadanie 2.\n"
        + "Wspólne dane. " * 100
        + "\nZadanie 2.1.\nWłaściwe polecenie. "
        + "Wyjaśnienie. " * 100,
    )
    excerpt = tasks[0]["text_excerpt"]
    assert len(excerpt) <= 500
    assert "Właściwe polecenie." in excerpt
    assert "\n" not in excerpt and "\t" not in excerpt
    assert excerpt.endswith("…")
    assert not excerpt.endswith("Wyjaśni…")


def test_unknown_topic_stays_unclassified_and_non_worksheets_are_not_extracted():
    task = extract_tasks(DOCUMENT, "Zadanie 4.\nSpójrz na podany rysunek.")[0]
    assert task["topics"] == []
    assert task["classification_status"] == "UNCLASSIFIED"
    assert extract_tasks({**DOCUMENT, "kind": "ZASADY_OCENIANIA"}, "Zadanie 1.\nTreść.") == []
    assert len(TOPICS) == 13
    assert "Optymalizacja" in TOPICS
    with pytest.raises(ValueError):
        extract_tasks({"kind": "ARKUSZ"}, "Zadanie 1.")


def test_cover_uses_explicit_metadata_and_physical_first_page_only():
    cover = classify_document_cover(
        "EGZAMIN MATURALNY\nPOZIOM PODSTAWOWY\nTermin główny\nDATA: 8 czerwca 2020\fPOZIOM ROZSZERZONY\nMAJ 2024"
    )
    assert cover["cover_observed_year"] == 2020
    assert cover["cover_observed_month"] == 6
    assert cover["cover_observed_level"] == "BASIC"
    assert cover["cover_observed_session"] == "GLOWNA"
    assert cover["metadata_warnings"] == []


def test_cover_does_not_infer_session_from_month_or_level_from_arkusz_number():
    cover = classify_document_cover("Arkusz II\nMAJ 2024")
    assert cover["cover_observed_year"] == 2024
    assert cover["cover_observed_month"] == 5
    assert cover["cover_observed_level"] is None
    assert cover["cover_observed_session"] is None
    assert len(cover["metadata_warnings"]) == 2


def test_cover_numeric_date_and_explicit_additional_session():
    cover = classify_document_cover("Poziom rozszerzony\nTermin dodatkowy\nData: 12.06.2024")
    assert cover["cover_observed_year"] == 2024
    assert cover["cover_observed_month"] == 6
    assert cover["cover_observed_level"] == "EXTENDED"
    assert cover["cover_observed_session"] == "DODATKOWA"


def test_conflicting_cover_values_are_warnings_never_guesses():
    cover = classify_document_cover(
        "Poziom podstawowy i poziom rozszerzony\nMAJ 2023\nCZERWIEC 2024\nTermin główny oraz termin poprawkowy"
    )
    assert cover["cover_observed_year"] is None
    assert cover["cover_observed_month"] is None
    assert cover["cover_observed_level"] is None
    assert cover["cover_observed_session"] is None
    assert len(cover["metadata_warnings"]) == 4


def test_copyright_year_is_not_mistaken_for_the_exam_date():
    cover = classify_document_cover("Zasady oceniania\nCopyright CKE 2025\fData: 8 maja 2024")
    assert cover["cover_observed_year"] is None
    assert cover["cover_observed_month"] is None
    assert len(cover["metadata_warnings"]) == 4




def test_matching_margin_number_is_not_mistaken_for_a_grading_table():
    text = ('Okładka\f 5.     Zadanie 5. (0–2)\n0–1–2   Syntetyczne polecenie pierwsze.'
            '\f10.    Zadanie 10. (0–2)\nDrugie polecenie.'
            '\fZadanie 12.\nWspólna informacja.\n12.1.   Zadanie 12.1. (0–2)\nCzęść pierwsza.'
            '\fZadanie 12.2. (0–1)\nCzęść druga.'
            '\f15.    Zadanie 15. (0–3)\nOstatnie polecenie.')
    tasks = extract_tasks(DOCUMENT, text)
    assert [task['number'] for task in tasks] == ['5', '10', '12.1', '12.2', '15']
    assert sum(task['points'] for task in tasks) == 10
    assert [task['page_start'] for task in tasks] == [2, 3, 4, 4, 6]
    assert 'Wspólna informacja.' in tasks[2]['text_excerpt']
    assert 'Część pierwsza.' in tasks[2]['text_excerpt']
    assert 'Wspólna informacja.' in tasks[3]['text_excerpt']
    assert 'Część druga.' in tasks[3]['text_excerpt']
    assert 'Drugie polecenie.' not in tasks[0]['text_excerpt']


@pytest.mark.parametrize('line', [
    '9. Zadanie 10. (0–3)', '12.2. Zadanie 12.1. (0–2)',
    'Wypełnia egzaminator Zadanie 9. (0–3)', '0–1–2 Zadanie 9. (0–3)',
])
def test_conflicting_margin_or_examiner_label_is_not_a_heading(line):
    assert extract_tasks(DOCUMENT, line) == []


@pytest.mark.parametrize('formula,year', [(2015, 2024), (2023, 2025)])
def test_formula_year_is_not_the_observed_exam_year(formula, year):
    cover = classify_document_cover(f'Egzamin maturalny      Formuła {formula}\nPoziom podstawowy\nDATA: 6 maja {year} r.')
    assert cover['cover_observed_year'] == year
    assert cover['cover_observed_month'] == 5
    assert not any('roku' in warning for warning in cover['metadata_warnings'])


def test_formula_without_a_date_does_not_supply_an_exam_year():
    cover = classify_document_cover('Egzamin maturalny     Formuła 2023\nPoziom podstawowy')
    assert cover['cover_observed_year'] is None