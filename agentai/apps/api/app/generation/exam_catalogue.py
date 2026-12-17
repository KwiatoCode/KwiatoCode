"""Original, bounded exam-style exercises; no official CKE task text is used.

The catalogue is intentionally separate from the existing generators.  Grading
rechecks numerical conditions from parameters and never trusts the displayed
answer or solution.  Open tasks accept final answers only; rubric criteria are
for a teacher reviewing the student's written reasoning, not automatic partial
credit awarded from the final answer.
"""

from dataclasses import dataclass
from fractions import Fraction
from math import comb
from random import Random
import re
from typing import Literal


ExamFormat = Literal["CHOICE", "TRUE_FALSE", "OPEN"]
Grade = Literal["CORRECT", "INCORRECT", "UNANSWERED", "UNRECOGNIZED"]
Number = int | Fraction

EXAM_SKILLS: dict[str, tuple[str, str]] = {
    "discount_original": ("I", "Cena przed obniżką"),
    "power_rules": ("I", "Potęgi o naturalnych wykładnikach"),
    "square_difference": ("II", "Kwadrat różnicy"),
    "shopping_expression": ("II", "Wyrażenie opisujące koszt zakupów"),
    "fraction_equation": ("III", "Równanie z ilorazem"),
    "quadratic_roots": ("III", "Dwa pierwiastki równania kwadratowego"),
    "ticket_system": ("IV", "Liczby biletów dwóch rodzajów"),
    "system_statements": ("IV", "Sprawdzenie rozwiązania układu"),
    "function_linear_value": ("V", "Wartość funkcji liniowej"),
    "optimize_revenue": ("XIII", "Największy przychód ze sprzedaży biletów"),
    "parabola_statements": ("V", "Własności paraboli z postaci kanonicznej"),
    "fence_optimization": ("XIII", "Największe pole ogrodzonej działki"),
    "arithmetic_savings": ("VI", "Suma regularnych oszczędności"),
    "geometric_term": ("VI", "Czwarty wyraz ciągu geometrycznego"),
    "ladder_height": ("VII", "Drabina i stosunki trygonometryczne"),
    "trig_statements": ("VII", "Sinus, cosinus i tangens kąta ostrego"),
    "rectangle_diagonal": ("VIII", "Obwód prostokąta i przekątna"),
    "trapezoid_area": ("VIII", "Pole trapezu"),
    "midpoint_ordinate": ("IX", "Druga współrzędna środka odcinka"),
    "line_coefficients": ("IX", "Równanie prostej przez dwa punkty"),
    "box_volume_diagonal": ("X", "Objętość i przekątna prostopadłościanu"),
    "cone_volume": ("X", "Objętość stożka"),
    "mixed_pair": ("XI", "Wybór dwuosobowej reprezentacji"),
    "four_person_team": ("XI", "Wybór czteroosobowej reprezentacji"),
    "urn_probability": ("XII", "Losowanie jednej kuli"),
    "urn_statements": ("XII", "Losowanie bez zwracania"),
    "missing_mean": ("XII", "Brakujący wynik, średnia i rozstęp"),
    "median_statements": ("XII", "Mediana i rozstęp pięciu obserwacji"),
}

_CHOICE = frozenset(
    {
        "discount_original",
        "square_difference",
        "fraction_equation",
        "function_linear_value",
        "geometric_term",
        "trapezoid_area",
        "midpoint_ordinate",
        "cone_volume",
        "mixed_pair",
        "urn_probability",
    }
)
_TRUE_FALSE = frozenset(
    {
        "power_rules",
        "system_statements",
        "parabola_statements",
        "trig_statements",
        "urn_statements",
        "median_statements",
    }
)
_PAIR = frozenset(
    {
        "shopping_expression",
        "quadratic_roots",
        "ticket_system",
        "fence_optimization",
        "optimize_revenue",
        "ladder_height",
        "rectangle_diagonal",
        "line_coefficients",
        "box_volume_diagonal",
        "missing_mean",
    }
)


@dataclass(frozen=True)
class ExamExercise:
    skill: str
    seed: int
    difficulty: str
    format: ExamFormat
    statement: str
    answer: str
    solution_steps: tuple[str, ...]
    rubric: tuple[tuple[str, int], ...]
    points: int
    estimated_minutes: int
    parameters: dict[str, int]


@dataclass(frozen=True)
class _Draft:
    statement: str
    values: tuple[Number, ...]
    steps: tuple[str, ...]
    criteria: tuple[str, ...]
    distractors: tuple[Number, ...] = ()


def _n(value: Number) -> str:
    value = Fraction(value)
    return str(value.numerator) if value.denominator == 1 else str(value)


def _signed(value: int) -> str:
    return f"+ {value}" if value >= 0 else f"− {abs(value)}"


def _triple(rng: Random, difficulty: str) -> tuple[int, int, int]:
    m = rng.randint(2, 11 if difficulty == "P0" else 15)
    n = rng.randint(1, m - 1)
    return m * m - n * n, 2 * m * n, m * m + n * n


def _parameters(skill: str, rng: Random, difficulty: str) -> dict[str, int]:
    larger = difficulty == "P1"
    if skill == "discount_original":
        price = rng.randint(8, 70 if larger else 45) * 10
        discount = rng.choice((10, 20, 30, 40, 50))
        return {"sale": price * (100 - discount) // 100, "discount": discount}
    if skill == "power_rules":
        return {
            "base": rng.randint(2, 7),
            "a": rng.randint(2, 8),
            "b": rng.randint(1, 6),
            "claim1": rng.randint(0, 1),
            "claim2": rng.randint(0, 1),
        }
    if skill == "square_difference":
        b = rng.randint(1, 12 if larger else 8)
        return {"a": b + rng.randint(1, 14), "b": b}
    if skill == "shopping_expression":
        return {
            "notebooks": rng.randint(2, 12),
            "pens": rng.randint(2, 12),
            "discount": rng.randint(1, 9 if larger else 5),
        }
    if skill == "fraction_equation":
        return {
            "a": rng.randint(-15 if larger else 1, 18),
            "b": rng.randint(2, 9),
            "c": rng.randint(-9 if larger else 2, 15),
        }
    if skill == "quadratic_roots":
        first = rng.randint(-12 if larger else -5, 10)
        return {"first": first, "second": first + rng.randint(1, 12)}
    if skill == "ticket_system":
        reduced = rng.randint(4, 12)
        adult = reduced + rng.randint(2, 12)
        adults, children = rng.randint(2, 25), rng.randint(2, 25)
        return {
            "adult_price": adult,
            "reduced_price": reduced,
            "total": adults + children,
            "revenue": adult * adults + reduced * children,
        }
    if skill == "system_statements":
        x, y = rng.randint(-12, 15), rng.randint(-12, 15)
        return {
            "sum": x + y,
            "weighted": 2 * x + y,
            "x_claim": x + rng.randint(0, 1),
            "y_claim": y + rng.randint(0, 1),
        }
    if skill == "parabola_statements":
        h, k = rng.randint(-12, 12), rng.randint(-12, 12)
        return {
            "a": rng.randint(1, 5),
            "h": h,
            "k": k,
            "axis_claim": h + rng.randint(0, 1),
            "minimum_claim": k + rng.randint(0, 1),
        }
    if skill == "function_linear_value":
        return {
            "slope": rng.choice((-6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6)),
            "intercept": rng.randint(-15, 15),
            "argument": rng.randint(-12, 12),
        }
    if skill == "optimize_revenue":
        price, increase, drop = rng.randint(10, 30), rng.randint(1, 15), rng.randint(1, 5)
        return {
            "base_price": price,
            "base_quantity": drop * (price + 2 * increase),
            "step_drop": drop,
        }
    if skill == "fence_optimization":
        return {"fence": 4 * rng.randint(5, 65 if larger else 50)}
    if skill == "arithmetic_savings":
        return {
            "first": 5 * rng.randint(2, 12),
            "increment": rng.randint(1, 12),
            "weeks": rng.randint(4, 20 if larger else 12),
        }
    if skill == "geometric_term":
        return {"first": rng.randint(2, 25), "ratio": rng.randint(2, 6 if larger else 4)}
    if skill in ("ladder_height", "trig_statements", "rectangle_diagonal"):
        u, v, w = _triple(rng, difficulty)
        if skill == "ladder_height":
            # Decimetres allow realistic ladders while retaining exact arithmetic.
            return {"u": u, "v": v, "w": w, "length": w}
        if skill == "rectangle_diagonal":
            return {"side": u, "perimeter": 2 * (u + v)}
        return {
            "u": u,
            "v": v,
            "w": w,
            "cos_claim_n": v + rng.randint(0, 1),
            "tan_claim_n": u + rng.randint(0, 1),
        }
    if skill == "trapezoid_area":
        a = rng.randint(3, 15)
        return {"a": a, "b": a + rng.randint(1, 12), "height": rng.randint(2, 15)}
    if skill == "midpoint_ordinate":
        return {
            "x1": rng.randint(-15, 15),
            "x2": rng.randint(-15, 15),
            "y1": rng.randint(-15, 15),
            "y2": rng.randint(-15, 15),
        }
    if skill == "line_coefficients":
        slope = rng.choice((-5, -4, -3, -2, -1, 1, 2, 3, 4, 5))
        intercept, x1 = rng.randint(-15, 15), rng.randint(-8, 8)
        x2 = x1 + rng.randint(1, 8)
        return {"x1": x1, "x2": x2, "y1": slope * x1 + intercept, "y2": slope * x2 + intercept}
    if skill == "box_volume_diagonal":
        a, b, c, diagonal = rng.choice(
            ((1, 2, 2, 3), (2, 3, 6, 7), (4, 4, 7, 9), (3, 4, 12, 13), (2, 6, 9, 11), (6, 6, 7, 11))
        )
        scale = rng.randint(1, 15 if larger else 12)
        return {"a": a * scale, "b": b * scale, "c": c * scale, "diagonal": diagonal * scale}
    if skill == "cone_volume":
        return {"radius": rng.randint(2, 15), "height": 3 * rng.randint(1, 12)}
    if skill in ("mixed_pair", "four_person_team"):
        return {"girls": rng.randint(4, 20), "boys": rng.randint(4, 20)}
    if skill in ("urn_probability", "urn_statements"):
        result = {"red": rng.randint(2, 18), "blue": rng.randint(2, 18)}
        if skill == "urn_statements":
            result.update({"first_error": rng.randint(0, 1), "both_error": rng.randint(0, 1)})
        return result
    if skill == "missing_mean":
        mean = rng.randint(20, 60)
        return {
            "mean": mean,
            "a": mean + rng.randint(-5, 5),
            "b": mean + rng.randint(-5, 5),
            "c": mean + rng.randint(-5, 5),
        }
    if skill == "median_statements":
        values = [rng.randint(2, 15)]
        for _ in range(4):
            values.append(values[-1] + rng.randint(1, 8))
        return {
            **{f"v{i}": value for i, value in enumerate(values)},
            "median_claim": values[2] + rng.randint(0, 1),
            "range_claim": values[4] - values[0] + rng.randint(0, 1),
        }
    raise ValueError("Unknown exam skill")


def _draft(skill: str, p: dict[str, int]) -> _Draft:
    if skill == "discount_original":
        sale, discount = p["sale"], p["discount"]
        original = Fraction(100 * sale, 100 - discount)
        return _Draft(
            f"Po obniżce o {discount}% plecak kosztuje {sale} zł. Ile kosztował przed obniżką?",
            (original,),
            (
                f"Po obniżce pozostaje {100 - discount}% ceny początkowej.",
                f"Cena początkowa to {sale} : {(100 - discount) / 100:g} = {_n(original)} zł.",
            ),
            (
                "Wyznaczenie ceny przed obniżką przez podzielenie ceny końcowej przez właściwy ułamek.",
            ),
            (Fraction(sale * (100 + discount), 100), sale, Fraction(sale * (100 - discount), 100)),
        )
    if skill == "power_rules":
        base, a, b = p["base"], p["a"], p["b"]
        exponent1, exponent2 = a + b + p["claim1"], a * b + p["claim2"]
        return _Draft(
            f"Oceń oba stwierdzenia.\n1. {base}^{a} · {base}^{b} = {base}^{exponent1}.\n"
            f"2. ({base}^{a})^{b} = {base}^{exponent2}.",
            (),
            (
                f"Iloczyn potęg o tej samej podstawie ma wykładnik {a}+{b}={a + b}.",
                f"Potęga potęgi ma wykładnik {a}·{b}={a * b}.",
            ),
            ("Poprawna ocena obu stwierdzeń dotyczących działań na potęgach.",),
        )
    if skill == "square_difference":
        a, b = p["a"], p["b"]
        return _Draft(
            f"Oblicz wartość wyrażenia {a}² − 2 · {a} · {b} + {b}².",
            ((a - b) ** 2,),
            ("Korzystamy ze wzoru a²−2ab+b²=(a−b)².", f"({a}−{b})² = {a - b}² = {(a - b) ** 2}."),
            ("Poprawne obliczenie kwadratu różnicy.",),
            (a * a + b * b, a * a - b * b, (a + b) ** 2),
        )
    if skill == "shopping_expression":
        m, n, d = p["notebooks"], p["pens"], p["discount"]
        return _Draft(
            f"Zeszyt kosztuje x zł, a długopis jest o {d} zł tańszy (x > {d}). "
            f"Kupiono {m} zeszytów i {n} długopisów. Zapisz łączny koszt w postaci ax+b. "
            "Podaj najpierw współczynnik a, a następnie b.",
            (m + n, -n * d),
            (
                f"Koszt zeszytów to {m}x, a długopisów {n}(x−{d}).",
                f"Po redukcji wyrazów podobnych koszt wynosi {m + n}x−{n * d}.",
            ),
            (
                f"Zapisanie kosztu jako {m}x+{n}(x−{d}).",
                f"Poprawne współczynniki a={m + n}, b={-n * d}.",
            ),
        )
    if skill == "fraction_equation":
        a, b, c = p["a"], p["b"], p["c"]
        return _Draft(
            f"Rozwiąż równanie (x {_signed(a)})/{b} = {c}.",
            (b * c - a,),
            (
                f"Mnożymy obie strony przez {b}: x {_signed(a)} = {b * c}.",
                f"Odejmujemy {a}: x = {b * c - a}.",
            ),
            ("Wyznaczenie rozwiązania równania po poprawnym usunięciu mianownika.",),
            (b * c + a, Fraction(c, b) - a, b * c),
        )
    if skill == "quadratic_roots":
        a, b = p["first"], p["second"]
        return _Draft(
            f"Rozwiąż równanie x² {_signed(-(a + b))}x {_signed(a * b)} = 0. "
            "Podaj dwa pierwiastki w kolejności rosnącej.",
            (a, b),
            (
                f"Lewą stronę rozkładamy: (x {_signed(-a)})(x {_signed(-b)}) = 0.",
                f"Iloczyn jest zerem, więc x={a} lub x={b}.",
            ),
            (
                "Poprawny rozkład trójmianu na czynniki lub obliczenie wyróżnika.",
                f"Wyznaczenie obu pierwiastków {a} i {b}.",
            ),
        )
    if skill == "ticket_system":
        adult, reduced, total, revenue = (
            p["adult_price"],
            p["reduced_price"],
            p["total"],
            p["revenue"],
        )
        x = (revenue - reduced * total) // (adult - reduced)
        y = total - x
        return _Draft(
            f"Na warsztaty sprzedano łącznie {total} biletów: normalne po {adult} zł "
            f"i ulgowe po {reduced} zł. Wpływy wyniosły {revenue} zł. Ile sprzedano biletów "
            "normalnych, a ile ulgowych? Podaj najpierw liczbę biletów normalnych, a następnie ulgowych.",
            (x, y),
            (
                f"Dla x biletów normalnych i y ulgowych: x+y={total}, {adult}x+{reduced}y={revenue}.",
                f"Podstawiamy y={total}−x: {adult - reduced}x={revenue - reduced * total}, więc x={x}.",
                f"y={total}−{x}={y}. Sprawdzenie wpływów: {adult}·{x}+{reduced}·{y}={revenue}.",
            ),
            (
                "Zapisanie obu równań opisujących liczbę biletów i wpływy.",
                f"Poprawna eliminacja niewiadomej i wyznaczenie x={x}.",
                f"Wyznaczenie y={y} i przypisanie obu wyników właściwym rodzajom biletów.",
            ),
        )
    if skill == "system_statements":
        x, y = p["weighted"] - p["sum"], 2 * p["sum"] - p["weighted"]
        return _Draft(
            f"Liczby x,y spełniają układ x+y={p['sum']}, 2x+y={p['weighted']}. "
            f"Oceń stwierdzenia.\n1. x={p['x_claim']}.\n2. y={p['y_claim']}.",
            (),
            (
                f"Odejmowanie równań daje x={p['weighted']}−({p['sum']})={x}.",
                f"Z pierwszego równania y={p['sum']}−({x})={y}.",
            ),
            ("Poprawna ocena obu stwierdzeń po rozwiązaniu układu.",),
        )
    if skill == "parabola_statements":
        a, h, k = p["a"], p["h"], p["k"]
        return _Draft(
            f"Dana jest funkcja f(x)={a}(x {_signed(-h)})² {_signed(k)} "
            "dla wszystkich liczb rzeczywistych. Oceń stwierdzenia.\n"
            f"1. Osią symetrii wykresu jest prosta x={p['axis_claim']}.\n"
            f"2. Najmniejsza wartość funkcji wynosi {p['minimum_claim']}.",
            (),
            (
                f"Wierzchołek paraboli ma współrzędne ({h};{k}), a oś symetrii to x={h}.",
                f"Współczynnik {a} jest dodatni, więc f(x)≥{k}; równość zachodzi dla x={h}.",
            ),
            ("Poprawna ocena osi symetrii i najmniejszej wartości funkcji.",),
        )
    if skill == "function_linear_value":
        m, b, x = p["slope"], p["intercept"], p["argument"]
        linear_value = m * x + b
        return _Draft(
            f"Dana jest funkcja f(x)={m}x {_signed(b)}. Oblicz f({x}).",
            (linear_value,),
            (
                f"Podstawiamy argument {x}: f({x})={m}·({x}) {_signed(b)}.",
                f"Wykonujemy mnożenie przed dodawaniem: f({x})={linear_value}.",
            ),
            ("Poprawne podstawienie argumentu i obliczenie wartości funkcji.",),
            (m + x + b, m * x - b, m + b),
        )
    if skill == "optimize_revenue":
        price, quantity, drop = p["base_price"], p["base_quantity"], p["step_drop"]
        increase = (quantity - drop * price) // (2 * drop)
        optimum = price + increase
        revenue = optimum * (quantity - drop * increase)
        end = quantity // drop
        return _Draft(
            f"Organizator warsztatów przyjął model sprzedaży: przy cenie biletu {price} zł "
            f"sprzeda {quantity} biletów, a podwyżka o każde 1 zł zmniejsza przewidywaną sprzedaż "
            f"o {drop} biletów. Rozpatruje podwyżkę x zł w przedziale 0≤x≤{end}; "
            "liczba biletów według modelu nie może być ujemna. Wyznacz cenę biletu dającą "
            "największy przewidywany przychód oraz ten przychód. Podaj najpierw cenę biletu, a następnie przychód, w złotych.",
            (optimum, revenue),
            (
                f"Przychód R(x)=({price}+x)({quantity}−{drop}x), dla 0≤x≤{end}.",
                f"R(x)=−{drop}x²+{quantity - drop * price}x+{price * quantity}, więc wierzchołek ma x={increase}.",
                f"Współczynnik przy x² jest ujemny, a {increase} należy do dziedziny: tutaj jest maksimum.",
                f"Cena wynosi {price}+{increase}={optimum} zł, a przychód {revenue} zł.",
            ),
            (
                "Zapisanie przychodu jako iloczynu ceny i liczby biletów z uwzględnieniem dziedziny.",
                f"Wyznaczenie argumentu wierzchołka x={increase}.",
                "Uzasadnienie, że otrzymany argument daje maksimum w rozpatrywanym przedziale.",
                f"Podanie ceny {optimum} zł i największego przychodu {revenue} zł.",
            ),
        )
    if skill == "fence_optimization":
        length = p["fence"]
        x, y = length // 4, length // 2
        return _Draft(
            f"Prostokątną działkę przy prostej ścianie ogrodzono z trzech pozostałych stron. "
            f"Dostępne jest {length} m ogrodzenia; całość należy wykorzystać. Nie planuje się bramy. "
            "Jaką długość powinien mieć bok prostopadły do ściany, aby pole było największe? "
            "Podaj najpierw długość w metrach, a następnie największe pole w m².",
            (x, x * y),
            (
                f"Dwa boki prostopadłe mają długość x, a trzeci {length}−2x, gdzie 0<x<{length // 2}.",
                f"Pole P(x)=x({length}−2x)=−2(x−{x})²+{x * y}.",
                f"Maksimum {x * y} m² otrzymujemy dla x={x} m; trzeci bok ma {y} m.",
            ),
            (
                "Zapisanie modelu P(x)=x(L−2x) oraz dziedziny 0<x<L/2.",
                f"Wyznaczenie argumentu wierzchołka x={x}.",
                "Uzasadnienie maksimum pola z ujemnego współczynnika kwadratowego i przynależności argumentu do dziedziny.",
                f"Podanie długości {x} m oraz największego pola {x * y} m².",
            ),
        )
    if skill == "arithmetic_savings":
        a, d, n = p["first"], p["increment"], p["weeks"]
        last, total = a + (n - 1) * d, n * (2 * a + (n - 1) * d) // 2
        return _Draft(
            f"W pierwszym tygodniu Lena odłożyła {a} zł. W każdym następnym odkłada "
            f"o {d} zł więcej niż tydzień wcześniej. Ile łącznie odłoży przez {n} tygodni? "
            "Podaj kwotę w złotych.",
            (total,),
            (
                f"Kwoty tworzą ciąg arytmetyczny: a₁={a}, r={d}.",
                f"W ostatnim tygodniu odłożono a{n}={a}+({n}−1)·{d}={last} zł.",
                f"Suma wynosi {n}·({a}+{last})/2={total} zł.",
            ),
            (
                "Ustalenie parametrów sumy ciągu arytmetycznego lub równoważnego modelu oszczędności.",
                f"Poprawne zsumowanie wpłat i wynik {total} zł.",
            ),
        )
    if skill == "geometric_term":
        a, q = p["first"], p["ratio"]
        return _Draft(
            f"Ciąg geometryczny ma pierwszy wyraz a₁={a} i iloraz q={q}. "
            "Ile wynosi jego czwarty wyraz?",
            (a * q**3,),
            ("Dla ciągu geometrycznego aₙ=a₁·qⁿ⁻¹.", f"a₄={a}·{q}³={a * q**3}."),
            ("Wyznaczenie a₄ przy użyciu trzech mnożeń przez iloraz.",),
            (a + 3 * q, a * q * q, a * q**4),
        )
    if skill == "ladder_height":
        u, v, w, length = p["u"], p["v"], p["w"], p["length"]
        height, distance = Fraction(length * u, w), Fraction(length * v, w)
        return _Draft(
            f"Drabina długości {length} dm opiera się o pionową ścianę na poziomym podłożu. "
            f"Dla kąta α między drabiną a podłożem sin α={_n(Fraction(u, w))}. "
            "Oblicz wysokość oparcia drabiny i odległość jej dolnego końca od ściany. "
            "Podaj najpierw wysokość, a następnie odległość od ściany, w dm.",
            (height, distance),
            (
                f"Wysokość h={length}·{_n(Fraction(u, w))}={_n(height)} dm.",
                f"Z twierdzenia Pitagorasa d²={length}²−({_n(height)})²={_n(distance * distance)}.",
                f"Długość jest dodatnia, więc d={_n(distance)} dm.",
            ),
            (
                f"Zastosowanie sinusa i obliczenie wysokości {_n(height)} dm.",
                "Zapisanie poprawnej zależności geometrycznej lub trygonometrycznej wyznaczającej odległość od ściany.",
                f"Wybranie dodatniej długości {_n(distance)} dm.",
            ),
        )
    if skill == "trig_statements":
        u, v, w = p["u"], p["v"], p["w"]
        return _Draft(
            f"Kąt α jest ostry i sin α={_n(Fraction(u, w))}. Oceń stwierdzenia.\n"
            f"1. cos α={_n(Fraction(p['cos_claim_n'], w))}.\n"
            f"2. tg α={_n(Fraction(p['tan_claim_n'], v))}.",
            (),
            (
                f"Cosinus jest dodatni. Z sin²α+cos²α=1 otrzymujemy cos α={_n(Fraction(v, w))}.",
                f"tg α=sin α/cos α={_n(Fraction(u, v))}.",
            ),
            ("Poprawna ocena obu wartości trygonometrycznych dla kąta ostrego.",),
        )
    if skill == "rectangle_diagonal":
        a, perimeter = p["side"], p["perimeter"]
        b = perimeter // 2 - a
        diagonal = _integer_root(a * a + b * b)
        return _Draft(
            f"Prostokąt ma obwód {perimeter} cm, a jeden bok ma długość {a} cm. "
            "Oblicz długość drugiego boku i przekątnej. Podaj najpierw długość boku, a następnie przekątnej, w cm.",
            (b, diagonal),
            (
                f"Z 2({a}+b)={perimeter} wynika {a}+b={perimeter // 2}.",
                f"Drugi bok b={perimeter // 2}−{a}={b} cm.",
                f"Przekątna spełnia d²={a}²+{b}²={diagonal * diagonal}, więc d={diagonal} cm.",
            ),
            (
                "Zapisanie równania obwodu i obliczenie połowy obwodu.",
                f"Wyznaczenie długości drugiego boku {b} cm.",
                f"Zastosowanie twierdzenia Pitagorasa i przekątna {diagonal} cm.",
            ),
        )
    if skill == "trapezoid_area":
        a, b, h = p["a"], p["b"], p["height"]
        return _Draft(
            f"Trapez ma podstawy długości {a} cm i {b} cm oraz wysokość {h} cm. "
            "Jakie jest jego pole w cm²?",
            (Fraction((a + b) * h, 2),),
            (
                "Pole trapezu jest połową iloczynu sumy długości podstaw i wysokości.",
                f"P=({a}+{b})·{h}/2={_n(Fraction((a + b) * h, 2))} cm².",
            ),
            ("Poprawne obliczenie pola z obu podstaw i wysokości.",),
            ((a + b) * h, Fraction((b - a) * h, 2), Fraction(a + b + h, 2)),
        )
    if skill == "midpoint_ordinate":
        x1, x2, y1, y2 = p["x1"], p["x2"], p["y1"], p["y2"]
        return _Draft(
            f"Dane są punkty A=({x1};{y1}) i B=({x2};{y2}). "
            "Jaka jest druga współrzędna (y) środka odcinka AB?",
            (Fraction(y1 + y2, 2),),
            (
                "Współrzędna y środka jest średnią współrzędnych y końców odcinka.",
                f"yS=({y1}+({y2}))/2={_n(Fraction(y1 + y2, 2))}.",
            ),
            ("Wyznaczenie średniej arytmetycznej drugich współrzędnych.",),
            (y1 + y2, Fraction(y2 - y1, 2), Fraction(x1 + x2, 2)),
        )
    if skill == "line_coefficients":
        x1, x2, y1, y2 = p["x1"], p["x2"], p["y1"], p["y2"]
        slope = Fraction(y2 - y1, x2 - x1)
        intercept = y1 - slope * x1
        return _Draft(
            f"Prosta przechodzi przez A=({x1};{y1}) i B=({x2};{y2}). "
            "Zapisz jej równanie w postaci y=mx+b. Podaj najpierw współczynnik m, a następnie b.",
            (slope, intercept),
            (
                f"m=({y2}−({y1}))/({x2}−({x1}))={_n(slope)}.",
                f"Podstawiamy punkt A: b={y1}−({_n(slope)})·({x1})={_n(intercept)}.",
            ),
            (
                f"Obliczenie współczynnika kierunkowego m={_n(slope)}.",
                f"Wyznaczenie wyrazu wolnego b={_n(intercept)} z jednej pary współrzędnych.",
            ),
        )
    if skill == "box_volume_diagonal":
        a, b, c = p["a"], p["b"], p["c"]
        volume, diagonal = a * b * c, _integer_root(a * a + b * b + c * c)
        return _Draft(
            f"Prostopadłościan ma krawędzie {a} cm, {b} cm i {c} cm. "
            "Oblicz jego objętość w cm³ oraz długość przekątnej bryły w cm. "
            "Podaj najpierw objętość, a następnie długość przekątnej.",
            (volume, diagonal),
            (
                f"Objętość V={a}·{b}·{c}={volume} cm³.",
                f"Kwadrat przekątnej podstawy to {a}²+{b}²={a * a + b * b}.",
                f"Przekątna bryły spełnia D²={a * a + b * b}+{c}²={diagonal * diagonal}, więc D={diagonal} cm.",
            ),
            (
                f"Obliczenie objętości {volume} cm³.",
                "Prawidłowe zastosowanie twierdzenia Pitagorasa w przestrzeni: D²=a²+b²+c².",
                f"Wyznaczenie dodatniej przekątnej {diagonal} cm.",
            ),
        )
    if skill == "cone_volume":
        r, h = p["radius"], p["height"]
        value = Fraction(r * r * h, 3)
        return _Draft(
            f"Stożek ma promień podstawy {r} cm i wysokość {h} cm. "
            "Jego objętość wynosi Vπ cm³. Wskaż liczbę V.",
            (value,),
            (
                f"Pole podstawy to π·{r}²={r * r}π cm².",
                f"Objętość wynosi (1/3)·{r * r}π·{h}={_n(value)}π cm³, zatem V={_n(value)}.",
            ),
            ("Obliczenie współczynnika przy π we wzorze na objętość stożka.",),
            (r * r * h, Fraction(r * h, 3), r * r + h),
        )
    if skill == "mixed_pair":
        g, b = p["girls"], p["boys"]
        return _Draft(
            f"W grupie jest {g} dziewcząt i {b} chłopców. "
            "Na ile sposobów można wybrać reprezentację złożoną z jednej dziewczyny i jednego chłopca? "
            "Osoby nie pełnią dodatkowych funkcji.",
            (g * b,),
            (
                f"Dziewczynę można wybrać na {g} sposobów, a chłopca na {b} sposobów.",
                f"Reguła mnożenia daje {g}·{b}={g * b} reprezentacji.",
            ),
            ("Zastosowanie reguły mnożenia do dwóch niezależnych wyborów.",),
            (g + b, 2 * g * b, comb(g + b, 2)),
        )
    if skill == "four_person_team":
        g, b = p["girls"], p["boys"]
        cg, cb = comb(g, 2), comb(b, 2)
        return _Draft(
            f"Z grupy {g} dziewcząt i {b} chłopców wybierana jest reprezentacja "
            "złożona z dwóch dziewcząt i dwóch chłopców. Kolejność wyboru nie ma znaczenia. "
            "Ile różnych reprezentacji można utworzyć?",
            (cg * cb,),
            (
                f"Dwie dziewczyny można wybrać na {g}·{g - 1}/2={cg} sposobów.",
                f"Dwóch chłopców można wybrać na {b}·{b - 1}/2={cb} sposobów.",
                f"Łącznie otrzymujemy {cg}·{cb}={cg * cb} reprezentacji.",
            ),
            (
                f"Policzenie nieuporządkowanych par dziewcząt: {cg}.",
                f"Policzenie nieuporządkowanych par chłopców: {cb}.",
                f"Zastosowanie reguły mnożenia i wynik {cg * cb}.",
            ),
        )
    if skill == "urn_probability":
        r, b = p["red"], p["blue"]
        return _Draft(
            f"W nieprzezroczystym pudełku są {r} czerwonych i {b} niebieskich kul "
            "nierozróżnialnych dotykiem. Losujemy jedną kulę; każda jest jednakowo prawdopodobna. "
            "Jakie jest prawdopodobieństwo wylosowania czerwonej kuli?",
            (Fraction(r, r + b),),
            (
                f"Wszystkich jednakowo prawdopodobnych wyników jest {r + b}, a sprzyjających {r}.",
                f"P(czerwona)={r}/{r + b}={_n(Fraction(r, r + b))}.",
            ),
            ("Poprawne określenie ilorazu liczby wyników sprzyjających i wszystkich.",),
            (Fraction(b, r + b), Fraction(r, b), Fraction(1, r + b)),
        )
    if skill == "urn_statements":
        r, b = p["red"], p["blue"]
        total = r + b
        first = Fraction(r + p["first_error"], total)
        both = Fraction(r * (r - 1) + p["both_error"], total * (total - 1))
        return _Draft(
            f"W pudełku są {r} czerwonych i {b} niebieskich kul. Losujemy kolejno dwie "
            "kule bez zwracania; za każdym razem wszystkie pozostałe kule mają jednakowe szanse. "
            f"Oceń stwierdzenia.\n1. Prawdopodobieństwo czerwonej kuli w pierwszym losowaniu to {_n(first)}.\n"
            f"2. Prawdopodobieństwo dwóch czerwonych kul to {_n(both)}.",
            (),
            (
                f"W pierwszym losowaniu P(czerwona)={_n(Fraction(r, total))}.",
                f"Po czerwonej pozostaje {r - 1} czerwonych z {total - 1} kul. "
                f"P(dwie czerwone)=({r}/{total})·({r - 1}/{total - 1})={_n(Fraction(r * (r - 1), total * (total - 1)))}.",
            ),
            ("Poprawna ocena obu stwierdzeń z uwzględnieniem losowania bez zwracania.",),
        )
    if skill == "missing_mean":
        a, b, c, m = p["a"], p["b"], p["c"], p["mean"]
        x = 4 * m - a - b - c
        span = max(a, b, c, x) - min(a, b, c, x)
        return _Draft(
            f"Czasy czterech przejazdów, w minutach, wynoszą {a}, {b}, {c}, x. "
            f"Ich średnia arytmetyczna wynosi {m}. Oblicz x i rozstęp czterech czasów. "
            "Podaj najpierw brakujący czas, a następnie rozstęp.",
            (x, span),
            (
                f"Suma czasów wynosi 4·{m}={4 * m} minut.",
                f"x={4 * m}−({a}+{b}+{c})={x} minut.",
                f"Rozstęp to maksimum minus minimum: {max(a, b, c, x)}−{min(a, b, c, x)}={span} minut.",
            ),
            (
                f"Wyznaczenie sumy czterech czasów {4 * m}.",
                f"Obliczenie brakującego czasu x={x}.",
                f"Obliczenie rozstępu {span} z uwzględnieniem brakującego czasu.",
            ),
        )
    if skill == "median_statements":
        values = [p[f"v{i}"] for i in range(5)]
        return _Draft(
            f"Zarejestrowano pięć czasów oczekiwania (w minutach): "
            f"{', '.join(str(v) for v in values)}. Oceń stwierdzenia.\n"
            f"1. Mediana wynosi {p['median_claim']} min.\n"
            f"2. Rozstęp wynosi {p['range_claim']} min.",
            (),
            (
                f"W uporządkowanym zbiorze pięciu wyników mediana jest trzecia: {values[2]} min.",
                f"Rozstęp wynosi {values[4]}−{values[0]}={values[4] - values[0]} min.",
            ),
            ("Poprawna ocena zarówno mediany, jak i rozstępu.",),
        )
    raise ValueError("Unknown exam skill")


def _integer_root(value: int) -> int:
    from math import isqrt

    root = isqrt(value)
    if root * root != value:
        raise ValueError("Expected an exact nonnegative square")
    return root


def _truths(skill: str, p: dict[str, int]) -> tuple[bool, bool]:
    if skill == "power_rules":
        base, a, b = p["base"], p["a"], p["b"]
        return (
            base**a * base**b == base ** (a + b + p["claim1"]),
            (base**a) ** b == base ** (a * b + p["claim2"]),
        )
    if skill == "system_statements":
        return (
            2 * p["x_claim"] + (p["sum"] - p["x_claim"]) == p["weighted"],
            2 * (p["sum"] - p["y_claim"]) + p["y_claim"] == p["weighted"],
        )
    if skill == "parabola_statements":
        # The square is nonnegative and a > 0: the minimum is attained at h.
        return (
            p["a"] * (p["axis_claim"] - p["h"]) ** 2 == 0,
            p["a"] > 0 and p["minimum_claim"] == p["k"],
        )
    if skill == "trig_statements":
        cos = Fraction(p["cos_claim_n"], p["w"])
        tan = Fraction(p["tan_claim_n"], p["v"])
        return (
            cos > 0 and cos * cos + Fraction(p["u"], p["w"]) ** 2 == 1,
            tan > 0 and tan * tan * (p["w"] ** 2 - p["u"] ** 2) == p["u"] ** 2,
        )
    if skill == "urn_statements":
        r, total = p["red"], p["red"] + p["blue"]
        # Count ordered favourable pairs, rather than using the displayed solution.
        favourable = sum(1 for first in range(r) for second in range(r) if first != second)
        return (
            Fraction(r + p["first_error"], total) * total == r,
            Fraction(r * (r - 1) + p["both_error"], total * (total - 1)) * total * (total - 1)
            == favourable,
        )
    if skill == "median_statements":
        values = sorted(p[f"v{i}"] for i in range(5))
        return (
            p["median_claim"] == values[len(values) // 2],
            p["range_claim"] == max(values) - min(values),
        )
    raise ValueError("Not a true/false family")


def _satisfies(skill: str, p: dict[str, int], values: tuple[Fraction, ...]) -> bool:
    x = values[0]
    if skill == "function_linear_value":
        return x - p["intercept"] == p["slope"] * p["argument"]
    if skill == "discount_original":
        return x * (100 - p["discount"]) == 100 * p["sale"]
    if skill == "square_difference":
        return x == p["a"] ** 2 - 2 * p["a"] * p["b"] + p["b"] ** 2
    if skill == "fraction_equation":
        return (x + p["a"]) / p["b"] == p["c"]
    if skill == "geometric_term":
        term = Fraction(p["first"])
        for _ in range(3):
            term *= p["ratio"]
        return x == term
    if skill == "trapezoid_area":
        return 2 * x == (p["a"] + p["b"]) * p["height"]
    if skill == "midpoint_ordinate":
        return x - p["y1"] == p["y2"] - x
    if skill == "cone_volume":
        return 3 * x == p["radius"] ** 2 * p["height"]
    if skill == "mixed_pair":
        return x == sum(1 for _ in range(p["girls"]) for _ in range(p["boys"]))
    if skill == "urn_probability":
        return 0 <= x <= 1 and x * (p["red"] + p["blue"]) == p["red"]
    if skill == "arithmetic_savings":
        return x == sum(p["first"] + week * p["increment"] for week in range(p["weeks"]))
    if skill == "four_person_team":
        girls = sum(1 for i in range(p["girls"]) for j in range(p["girls"]) if i < j)
        boys = sum(1 for i in range(p["boys"]) for j in range(p["boys"]) if i < j)
        return x == girls * boys
    y = values[1]
    if skill == "shopping_expression":
        # Two substitutions independently determine both coefficients of a line.
        return all(
            x * t + y == p["notebooks"] * t + p["pens"] * (t - p["discount"])
            for t in (p["discount"] + 1, p["discount"] + 2)
        )
    if skill == "quadratic_roots":

        def polynomial(t: Fraction) -> Fraction:
            return t * t - (p["first"] + p["second"]) * t + p["first"] * p["second"]

        return x < y and polynomial(x) == 0 and polynomial(y) == 0
    if skill == "ticket_system":
        return (
            x.denominator == y.denominator == 1
            and x >= 0
            and y >= 0
            and x + y == p["total"]
            and p["adult_price"] * x + p["reduced_price"] * y == p["revenue"]
        )
    if skill == "optimize_revenue":
        increase = x - p["base_price"]
        return (
            0 <= increase <= Fraction(p["base_quantity"], p["step_drop"])
            and 2 * p["step_drop"] * increase
            == p["base_quantity"] - p["step_drop"] * p["base_price"]
            and y == x * (p["base_quantity"] - p["step_drop"] * increase)
        )
    if skill == "fence_optimization":
        return (
            0 < x < Fraction(p["fence"], 2)
            and 4 * x == p["fence"]
            and y == x * (p["fence"] - 2 * x)
        )
    if skill == "ladder_height":
        return (
            x > 0
            and y > 0
            and x * p["w"] == p["length"] * p["u"]
            and x * x + y * y == p["length"] ** 2
        )
    if skill == "rectangle_diagonal":
        return (
            x > 0
            and y > 0
            and 2 * (x + p["side"]) == p["perimeter"]
            and y * y == x * x + p["side"] ** 2
        )
    if skill == "line_coefficients":
        return x * p["x1"] + y == p["y1"] and x * p["x2"] + y == p["y2"]
    if skill == "box_volume_diagonal":
        return (
            x == p["a"] * p["b"] * p["c"]
            and y > 0
            and y * y == sum(p[k] ** 2 for k in ("a", "b", "c"))
        )
    if skill == "missing_mean":
        times = (Fraction(p["a"]), Fraction(p["b"]), Fraction(p["c"]), x)
        return sum(times) == 4 * p["mean"] and y == max(times) - min(times)
    raise ValueError("Unknown numerical family")


def _format(skill: str) -> ExamFormat:
    return "CHOICE" if skill in _CHOICE else "TRUE_FALSE" if skill in _TRUE_FALSE else "OPEN"


def generate_exam_exercise(skill: str, seed: int, difficulty: str) -> ExamExercise:
    if skill not in EXAM_SKILLS or difficulty not in ("P0", "P1"):
        raise ValueError("Unknown skill or difficulty")
    if type(seed) is not int or not 0 <= seed <= 2147483647:
        raise ValueError("Seed must be an integer from 0 to 2147483647")
    rng = Random(f"original-exam-v1:{skill}:{seed}:{difficulty}")
    p = _parameters(skill, rng, difficulty)
    draft = _draft(skill, p)
    form = _format(skill)
    statement = draft.statement
    if form == "CHOICE":
        correct = Fraction(draft.values[0])
        options = [correct]
        for candidate in draft.distractors:
            if Fraction(candidate) not in options:
                options.append(Fraction(candidate))
        # Coinciding typical errors are replaced by small arithmetic errors.
        offset = 1
        while len(options) < 4:
            candidate = correct + offset
            if candidate not in options:
                options.append(candidate)
            offset = -offset if offset > 0 else 1 - offset
        options = options[:4]
        rng.shuffle(options)
        for letter, value in zip("ABCD", options, strict=True):
            p[f"{letter}_n"], p[f"{letter}_d"] = value.numerator, value.denominator
        answer = "ABCD"[options.index(correct)]
        statement += "\n" + "\n".join(
            f"{letter}. {_n(value)}" for letter, value in zip("ABCD", options, strict=True)
        )
        statement += "\nWybierz jedną odpowiedź. Wpisz tylko A, B, C albo D."
    elif form == "TRUE_FALSE":
        answer = "".join("P" if value else "F" for value in _truths(skill, p))
        statement += "\nWpisz dwie litery w kolejności stwierdzeń: PP, PF, FP albo FF (P — prawda, F — fałsz)."
    else:
        answer = ";".join(_n(value) for value in draft.values)
        statement += "\nZapisz obliczenia i uzasadnienia."
    points = len(draft.criteria)
    return ExamExercise(
        skill,
        seed,
        difficulty,
        form,
        statement,
        answer,
        draft.steps,
        tuple((criterion, 1) for criterion in draft.criteria),
        points,
        2 if points == 1 else 3 * points,
        p,
    )


_NUMBER = re.compile(r"[+−-]?(?:\d{1,12}(?:[.,]\d{1,8})?|\d{1,12}\s*/\s*[+−-]?\d{1,12})\Z")


def _parse_number(text: str) -> Fraction | None:
    text = text.strip()
    if not _NUMBER.fullmatch(text):
        return None
    try:
        return Fraction(text.replace("−", "-").replace(",", ".").replace(" ", ""))
    except (ValueError, ZeroDivisionError):
        return None


def grade_exam(exercise: ExamExercise, text: str) -> Grade:
    if not isinstance(text, str) or len(text) > 300:
        return "UNRECOGNIZED"
    text = text.strip()
    if not text:
        return "UNANSWERED"
    if exercise.skill not in EXAM_SKILLS:
        return "UNRECOGNIZED"
    p = exercise.parameters
    if not all(type(value) is int for value in p.values()):
        return "UNRECOGNIZED"
    try:
        form = _format(exercise.skill)
        if form == "CHOICE":
            letter = text.upper()
            if letter not in ("A", "B", "C", "D"):
                return "UNRECOGNIZED"
            answer = Fraction(p[f"{letter}_n"], p[f"{letter}_d"])
            correct = _satisfies(exercise.skill, p, (answer,))
        elif form == "TRUE_FALSE":
            match = re.fullmatch(r"([PF])\s*;?\s*([PF])", text.upper())
            if match is None:
                return "UNRECOGNIZED"
            submitted = (match[1] == "P", match[2] == "P")
            correct = submitted == _truths(exercise.skill, p)
        else:
            parts = text.split(";")
            if len(parts) != (2 if exercise.skill in _PAIR else 1):
                return "UNRECOGNIZED"
            values = tuple(_parse_number(part) for part in parts)
            if any(value is None for value in values):
                return "UNRECOGNIZED"
            parsed = tuple(value for value in values if value is not None)
            correct = _satisfies(exercise.skill, p, parsed)
    except (KeyError, ValueError, ZeroDivisionError, IndexError, OverflowError):
        return "UNRECOGNIZED"
    return "CORRECT" if correct else "INCORRECT"
