"""Offline mathematical oracles for the material catalogue; no database fixtures."""

from dataclasses import replace
from fractions import Fraction as F
from itertools import product

import pytest

from app.generation import catalogue_extra as extra
from app.generation.catalogue import (
    AREAS,
    SKILLS,
    FAMILY_LIMITS,
    PROOF_SKILLS,
    answer_for,
    check_solution,
    generate_exercise,
    grade,
    parameters,
)
from app.generation.catalogue_legacy import generate as legacy_generate
from app.tutoring.curriculum import SKILLS as LEGACY_SKILLS

# These fixed values are calculated independently of the generator. They are not
# snapshots recorded from its output. a=2,b=3,n=4,c=2,s=-1,seed=0.
GOLDEN = {
    "fraction": "5/6",
    "percent": "6",
    "power": "1/4",
    "root": "6",
    "log": "4",
    "algebra": "25",
    "linear": "1/2",
    "quadratic": "2;6",
    "inequality": "x>=1/2",
    "system": "2;3",
    "function": "5",
    "vertex": "2;3",
    "arithmetic": "11",
    "geometric": "54",
    "trig": "3/5",
    "pythagoras": "10",
    "triangle": "3",
    "trapezoid": "14",
    "circle": "4",
    "coordinate": "10",
    "line": "2",
    "sphere": "32/3",
    "prism": "24",
    "cone": "4",
    "combination": "15",
    "probability": "2/5",
    "mean": "3",
    "median": "4",
    "optimize": "4",
    "arithmetic_mix": "-1",
    "divisibility_certificate": "1;2",
    "remainder_square": "12;4;0",
    "root_odd": "-2",
    "root_simplify": "2",
    "rational_power": "1/2",
    "power_compare": ">",
    "interval_intersection": "[5;9]",
    "absolute": "-1;5",
    "compound_percent": "12167/40",
    "log_rules": "1",
    "polynomial_sum": "0;5;1",
    "polynomial_product": "4;-2;-12",
    "factor_common": "3;4",
    "difference_squares": "2;3",
    "rational_expression": "2;2",
    "linear_degenerate": "0",
    "quadratic_zero": "2",
    "quadratic_none": "0",
    "quadratic_inequality": "(-∞;2]∪[5;+∞)",
    "polynomial_roots": "-2;3;7",
    "general_system": "2;3",
    "system_classify": "1",
    "system_word": "2;3",
    "table_value": "4",
    "graph_read": "0;3",
    "piecewise": "-1",
    "function_domain": "-3;2",
    "linear_formula": "2;3",
    "quadratic_forms": "2;-8;11",
    "quadratic_fit": "2",
    "quadratic_extrema": "3;19",
    "function_translation": "4;7",
    "inverse": "4",
    "exponential": "486",
    "logarithmic": "12",
    "sequence_formula": "11/6",
    "sequence_recursive": "37",
    "sequence_monotonic": "malejący",
    "sequence_type": "geometryczny",
    "arithmetic_sum": "-10",
    "geometric_sum": "80",
    "sequence_context": "36",
    "cosine": "-8/17",
    "tangent": "2/3",
    "trig_special": "1",
    "trig_identity": "15/8",
    "cosine_rule": "7",
    "sine_rule": "8",
    "trig_triangle_area": "3/2",
    "chord": "16",
    "tangent_segment": "8",
    "triangle_classify": "rozwartokątny",
    "regular_polygon": "60",
    "parallelogram": "178",
    "rhombus": "12",
    "inscribed_angle": "1",
    "sector": "2/3",
    "arc": "2/3",
    "thales": "6",
    "similarity": "30;54",
    "triangle_centroid": "4",
    "triangle_incircle": "2",
    "triangle_circumcircle": "5",
    "geometry_proof": "8;8",
    "line_intersection": "2;7",
    "line_general": "-16",
    "circle_equation": "-4;6;-3",
    "reflection": "-2;-3",
    "pyramid": "8",
    "cylinder": "12;20",
    "prism_surface": "52",
    "cone_surface": "96",
    "sphere_surface": "16",
    "solid_angle": "3/10",
    "solid_similarity": "162",
    "space_lines": "skośne",
    "product_rule": "24",
    "sum_rule": "10",
    "digit_count": "12",
    "dice_probability": "5/36",
    "without_replacement": "1/10",
    "weighted_mean": "8/3",
    "mode": "2",
    "optimize_revenue": "2;12",
}


@pytest.mark.parametrize("skill", list(SKILLS))
def test_golden_answers_for_every_family(skill):
    p = {"a": 2, "b": 3, "n": 4, "c": 2, "s": -1, "seed": 0, "level": 1}
    exercise = legacy_generate(skill, p) if skill in LEGACY_SKILLS else extra.generate(skill, p)
    assert grade(exercise, GOLDEN[skill]) == "CORRECT"
    assert grade(replace(exercise, expected=("999999999",)), GOLDEN[skill]) == "CORRECT"
    assert grade(exercise, "999999999") != "CORRECT"


@pytest.mark.parametrize("skill", list(SKILLS))
@pytest.mark.parametrize("difficulty", ["P0", "P1"])
def test_generators_invariants_and_material_limits(skill, difficulty):
    for seed in (*range(50), 999_999_999, 1_000_000_000, 2**63 - 1, -1):
        exercise = generate_exercise(skill, seed, difficulty)
        response = answer_for(exercise)
        assert grade(exercise, response) == "CORRECT", (skill, seed, exercise)
        assert grade(replace(exercise, expected=("999999999",)), response) == "CORRECT"
        assert grade(exercise, "999999999") != "CORRECT"
        assert grade(exercise, "") == "UNANSWERED"
        assert grade(exercise, "__import__('os').system('forbidden')") == "UNRECOGNIZED"
        assert grade(exercise, "0" * 301) == "UNRECOGNIZED"
        assert check_solution(exercise, [exercise.solution])
        assert not check_solution(exercise, [exercise.solution + " Nieprawdziwy krok."])
        assert not check_solution(
            replace(exercise, statement=exercise.statement + " Zmieniona treść."),
            [exercise.solution],
        )
        assert exercise == generate_exercise(skill, seed, difficulty)
        assert len(exercise.statement + " " + exercise.answer_format) <= 1000
        assert len(response) <= 300
        assert len(exercise.solution) <= 1500
        assert len(exercise.hints) == 3
        assert len(exercise.parameters) <= 12
        assert all(
            type(value) is int and abs(value) <= 1_000_000_000
            for value in exercise.parameters.values()
        )


@pytest.mark.parametrize("skill", list(extra.SKILLS))
def test_parameter_boundaries_and_wrong_component_rejected(skill):
    for a, b, n, c, s in product((2, 100), (2, 9), (3, 6), (1, 4), (-1, 1)):
        p = {"a": a, "b": b, "n": n, "c": c, "s": s, "seed": 999_999_999, "level": 1}
        exercise = extra.generate(skill, p)
        values = [F(value) for value in exercise.expected]
        assert extra.verifies(skill, p, values), (skill, p, values)
        for index in range(len(values)):
            damaged = list(values)
            damaged[index] += 100000
            assert not extra.verifies(skill, p, damaged), (skill, p, damaged)
        assert not extra.verifies(skill, p, [])
        assert not extra.verifies(skill, p, values + [F(1)])


@pytest.mark.parametrize("skill", list(SKILLS))
@pytest.mark.parametrize("difficulty", ["P0", "P1"])
def test_enough_unique_statements_or_declared_cap(skill, difficulty):
    statements = {generate_exercise(skill, seed, difficulty).statement for seed in range(300)}
    assert len(statements) >= FAMILY_LIMITS.get(skill, 30), (skill, difficulty, len(statements))


def test_scope_is_complete_catalogue_not_automatic_proof_grading():
    assert set(GOLDEN) == set(SKILLS)
    assert len(SKILLS) == 114
    assert set(area for area, _ in SKILLS.values()) == set(AREAS)
    assert set(LEGACY_SKILLS) <= set(SKILLS)
    for skill in PROOF_SKILLS:
        exercise = generate_exercise(skill, 17)
        assert "ocenia nauczyciel" in exercise.statement
        assert (
            grade(exercise, "Ponieważ zachodzi tożsamość, twierdzenie jest prawdziwe.")
            == "UNRECOGNIZED"
        )


def test_difficulty_really_controls_parameter_ranges():
    for seed in range(100):
        easy = parameters(seed, "P0")
        hard = parameters(seed, "P1")
        assert (
            2 <= easy["a"] <= 45 and 2 <= easy["b"] <= 4 and 3 <= easy["n"] <= 4 and easy["s"] == 1
        )
        assert 3 <= hard["a"] <= 100 and 2 <= hard["b"] <= 9 and 3 <= hard["n"] <= 6
    assert generate_exercise("arithmetic_sum", 14, "P0") != generate_exercise(
        "arithmetic_sum", 14, "P1"
    )


def test_roots_sets_signs_intervals_and_named_answers():
    absolute = generate_exercise("absolute", 17)
    assert grade(absolute, ";".join(reversed(absolute.expected))) == "CORRECT"
    assert grade(absolute, ";".join([absolute.expected[0]] * 2)) == "INCORRECT"
    roots = generate_exercise("polynomial_roots", 17)
    assert grade(roots, ";".join(reversed(roots.expected))) == "CORRECT"
    inequality = generate_exercise("quadratic_inequality", 17)
    left, right, kind = inequality.expected
    wrong = f"[{left};{right}]" if kind == "1" else f"(-∞;{left}]∪[{right};+∞)"
    assert grade(inequality, wrong) == "INCORRECT"
    assert grade(inequality, f"({left};{right})") == "UNRECOGNIZED"
    for skill in ("cosine", "root_simplify", "rational_power", "chord", "solid_angle"):
        exercise = generate_exercise(skill, 17)
        assert grade(exercise, str(-F(exercise.expected[0]))) == "INCORRECT"
    named = extra.generate(
        "sequence_monotonic", {"a": 2, "b": 3, "n": 4, "c": 2, "s": 1, "seed": 0, "level": 1}
    )
    assert grade(named, "rosnacy") == "CORRECT"
    assert grade(named, "malejacy") == "INCORRECT"


def test_unknown_family_difficulty_and_incomplete_certificate():
    with pytest.raises(ValueError):
        generate_exercise("unsupported", 17)
    with pytest.raises(ValueError):
        generate_exercise("linear", 17, "P2")
    exercise = generate_exercise("linear", 17)
    assert not check_solution(replace(exercise, parameters={}), [exercise.solution])
    assert grade(exercise, "1/0") == "UNRECOGNIZED"


def test_geometric_models_are_realizable_and_cover_all_triangle_types():
    types = set()
    for seed in range(100):
        rectangle = generate_exercise("similarity", seed)
        perimeter, area = map(F, rectangle.expected)
        assert "Mniejszy ma boki" in rectangle.statement
        assert area > 0 and area <= perimeter * perimeter / 16
        triangle = generate_exercise("triangle_classify", seed)
        types.add(answer_for(triangle))
    assert types == {"ostrokątny", "prostokątny", "rozwartokątny"}


def test_solutions_show_named_answers_and_real_interval_not_internal_codes():
    for skill in (
        "power_compare",
        "sequence_monotonic",
        "sequence_type",
        "triangle_classify",
        "space_lines",
        "quadratic_inequality",
    ):
        for seed in range(30):
            exercise = generate_exercise(skill, seed)
            assert exercise.solution.endswith("Wynik: " + answer_for(exercise) + ".")
