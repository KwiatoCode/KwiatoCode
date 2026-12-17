"""Material exercise catalogue, independent of historical learning-session hashes."""

from dataclasses import replace
from random import Random
import re
import unicodedata

from app.assessments.answers import numeric_answer
from app.tutoring.curriculum import AREAS as AREAS, SKILLS as LEGACY_SKILLS, Exercise
from app.tutoring.curriculum import grade as legacy_grade
from app.generation.catalogue_legacy import generate as legacy_generate
from app.generation import catalogue_extra as extra

SKILLS = {**LEGACY_SKILLS, **extra.SKILLS}
PROOF_SKILLS = extra.PROOF_SKILLS
FAMILY_LIMITS = {"space_lines": 3, "dice_probability": 2}
LABELS = {
    "power_compare": {-1: "<", 0: "=", 1: ">"},
    "sequence_monotonic": {-1: "malejący", 1: "rosnący"},
    "sequence_type": {-1: "geometryczny", 1: "arytmetyczny"},
    "triangle_classify": {-1: "ostrokątny", 0: "prostokątny", 1: "rozwartokątny"},
    "space_lines": {0: "równoległe", 1: "przecinające się", 2: "skośne"},
}


def parameters(seed: int, difficulty: str) -> dict[str, int]:
    normalized = seed % 1_000_000_000
    r = Random(normalized)
    return {
        "a": r.randint(2, 45) if difficulty == "P0" else r.randint(3, 100),
        "b": r.randint(2, 4) if difficulty == "P0" else r.randint(2, 9),
        "n": r.randint(3, 4) if difficulty == "P0" else r.randint(3, 6),
        "c": r.randint(1, 4),
        "s": 1 if difficulty == "P0" else r.choice((-1, 1)),
        "seed": normalized,
        "level": int(difficulty == "P1"),
    }


def generate_exercise(skill: str, seed: int, difficulty: str = "P1") -> Exercise:
    if difficulty not in {"P0", "P1"}:
        raise ValueError("Unsupported difficulty")
    if skill not in SKILLS:
        raise ValueError("Unknown skill")
    p = parameters(seed, difficulty)
    if skill in extra.SKILLS:
        exercise = extra.generate(skill, p)
        if skill not in PROOF_SKILLS:
            exercise = replace(
                exercise, solution=exercise.solution + f" Wynik: {answer_for(exercise)}."
            )
        return exercise
    exercise = legacy_generate(skill, p)
    return replace(
        exercise, parameters={**exercise.parameters, "seed": p["seed"], "level": p["level"]}
    )


def answer_for(exercise: Exercise) -> str:
    if exercise.skill in LABELS:
        return LABELS[exercise.skill][int(exercise.expected[0])]
    if exercise.skill == "interval_intersection":
        return f"[{exercise.expected[0]};{exercise.expected[1]}]"
    if exercise.skill == "quadratic_inequality":
        left, right, kind = exercise.expected
        return f"[{left};{right}]" if kind == "0" else f"(-∞;{left}]∪[{right};+∞)"
    value = ";".join(exercise.expected)
    if exercise.skill == "inequality":
        return ("x>=" if exercise.parameters["a"] > 0 else "x<=") + value
    return value


def normalize_label(value: str) -> str:
    return "".join(
        ch
        for ch in unicodedata.normalize("NFKD", value.lower().replace("ł", "l"))
        if not unicodedata.combining(ch)
    )


def grade(exercise: Exercise, text: str) -> str:
    if not text.strip():
        return "UNANSWERED"
    if len(text) > 300:
        return "UNRECOGNIZED"
    if exercise.skill in LEGACY_SKILLS:
        return legacy_grade(exercise, text)
    if exercise.skill not in extra.SKILLS:
        return "UNRECOGNIZED"
    value_text = text.strip().replace("−", "-")
    if exercise.skill in LABELS:
        codes = {
            normalize_label(value): str(code) for code, value in LABELS[exercise.skill].items()
        }
        value_text = codes.get(normalize_label(value_text), "")
    if exercise.skill in {"interval_intersection", "quadratic_inequality"}:
        inside = re.fullmatch(r"\s*\[\s*([^;]+);\s*([^;]+)\]\s*", value_text)
        outside = re.fullmatch(
            r"\s*\(\s*-∞\s*;\s*([^;]+)\]\s*∪\s*\[\s*([^;]+);\s*\+?∞\s*\)\s*", value_text
        )
        if inside:
            value_text = (
                inside[1]
                + ";"
                + inside[2]
                + (";0" if exercise.skill == "quadratic_inequality" else "")
            )
        elif outside and exercise.skill == "quadratic_inequality":
            value_text = outside[1] + ";" + outside[2] + ";1"
        else:
            return "UNRECOGNIZED"
    values = [numeric_answer(part) for part in value_text.split(";")]
    if any(value is None for value in values):
        return "UNRECOGNIZED"
    try:
        accepted = extra.verifies(
            exercise.skill, exercise.parameters, [value for value in values if value is not None]
        )
    except (ValueError, KeyError, ZeroDivisionError, OverflowError):
        return "UNRECOGNIZED"
    return "CORRECT" if accepted else "INCORRECT"


def check_solution(exercise: Exercise, steps: list[str]) -> bool:
    try:
        canonical = generate_exercise(
            exercise.skill,
            exercise.parameters["seed"],
            "P1" if exercise.parameters["level"] else "P0",
        )
    except (KeyError, TypeError, ValueError):
        return False
    return (
        canonical.parameters == exercise.parameters
        and canonical.statement == exercise.statement
        and steps == [canonical.solution]
    )
