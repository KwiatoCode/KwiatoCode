"""Material variants of established families; historical learning catalogue stays unchanged.

The mathematical templates are retained, while bounded parameters are supplied by
this material catalogue. Validation continues to use the separate invariants.
"""

from fractions import Fraction as F
from app.tutoring.curriculum import Exercise, SKILLS


def generate(skill: str, parameters: dict[str, int]) -> Exercise:
    if skill not in SKILLS:
        raise ValueError("Unknown skill")

    a, b, n = parameters["a"], parameters["b"], parameters["n"]
    p = {"a": a, "b": b, "n": n}
    fmt = "Podaj liczbę, ułamek zwykły lub dziesiętny (np. 3/4 lub 0,75)."
    expected: tuple[str, ...]
    if skill == "fraction":
        q, hint, value = (
            f"Oblicz 1/{a} + 1/{b}.",
            "Sprowadź ułamki do wspólnego mianownika.",
            F(1, a) + F(1, b),
        )
        work = f"1/{a} + 1/{b} = ({b}+{a})/({a}·{b})"
    elif skill == "percent":
        q, hint, value = (
            f"Oblicz {a * 5}% liczby {b * 20}.",
            "Procent podziel przez 100 i pomnóż przez liczbę.",
            F(a * 5 * b * 20, 100),
        )
        work = f"({a * 5}/100)·{b * 20}"
    elif skill == "power":
        q, hint, value = (
            f"Oblicz {a}^(-{n % 3 + 1}).",
            "Ujemny wykładnik oznacza odwrotność potęgi.",
            F(1, a ** (n % 3 + 1)),
        )
        work = f"1/({a}^{n % 3 + 1})"
    elif skill == "root":
        q, hint, value = (
            f"Oblicz √{a * a * b * b}.",
            "Pierwiastek kwadratowy jest nieujemny. Poszukaj liczby, której kwadrat daje podaną liczbę.",
            F(a * b),
        )
        work = f"({a * b})² = {a * a * b * b}"
    elif skill == "log":
        q, hint, value = (
            f"Oblicz log o podstawie {a} z liczby {a**n}.",
            "Logarytm to wykładnik potęgi: do jakiej potęgi podnieść podstawę?",
            F(n),
        )
        work = f"{a}^{n} = {a**n}"
    elif skill == "algebra":
        q, hint, value = (
            f"Oblicz x² + {2 * a}x + {a * a} dla x = {b}.",
            "Możesz podstawić x lub rozpoznać kwadrat sumy.",
            F((a + b) ** 2),
        )
        work = f"(x+{a})² = ({b}+{a})²"
    elif skill == "linear":
        q, hint, value = (
            f"Rozwiąż {a}x + {b} = {n}.",
            "Odejmij ten sam wyraz od obu stron, potem podziel przez współczynnik przy x.",
            F(n - b, a),
        )
        work = f"x = ({n}−{b})/{a}"
    elif skill == "quadratic":
        p["b"] = b = a + n
        q, hint = (
            f"Podaj oba rozwiązania x² − {a + b}x + {a * b} = 0.",
            "Poszukaj dwóch liczb o podanej sumie i iloczynie; użyj postaci iloczynowej.",
        )
        expected = (str(a), str(b))
        fmt = "Podaj oba pierwiastki rozdzielone średnikiem, np. 2;5 (kolejność dowolna)."
        return Exercise(
            skill,
            q,
            fmt,
            (
                hint,
                f"Rozkład ma postać (x−r)(x−s), gdzie r+s={a + b}, r·s={a * b}.",
                "Iloczyn jest zerem, gdy co najmniej jeden czynnik jest zerem.",
            ),
            f"(x−{a})(x−{b})=0, więc x={a} lub x={b}.",
            expected,
            p,
        )
    elif skill == "inequality":
        p["a"] = a = -a if n % 2 else a
        bound = F(n - b, a)
        sign = ">=" if a > 0 else "<="
        q, hint = (
            f"Rozwiąż nierówność {a}x + {b} ≥ {n}.",
            "Przy dzieleniu przez liczbę ujemną odwróć znak nierówności.",
        )
        fmt = "Podaj nierówność, np. x>=3/2 lub x<=-2."
        return Exercise(
            skill,
            q,
            fmt,
            (
                hint,
                f"Najpierw otrzymasz {a}x ≥ {n - b}.",
                "Podziel obie strony przez współczynnik przy x i ustal zwrot nierówności.",
            ),
            f"x {sign} {bound}",
            (str(bound),),
            p,
        )
    elif skill == "system":
        q, hint = (
            f"Rozwiąż układ: x + y = {a + b}, x − y = {a - b}.",
            "Dodaj stronami oba równania, a następnie wyznacz drugą niewiadomą.",
        )
        fmt = "Podaj x;y, np. 2;5 (kolejność ma znaczenie)."
        return Exercise(
            skill,
            q,
            fmt,
            (
                hint,
                f"Po dodaniu otrzymasz 2x={2 * a}.",
                "Podstaw obliczone x do pierwszego równania.",
            ),
            f"2x={2 * a}, x={a}; y={a + b}−{a}={b}.",
            (str(a), str(b)),
            p,
        )
    elif skill == "function":
        q, hint, value = (
            f"Dla f(x)={a}x−{b} oblicz f({n}).",
            "Podstaw argument w miejsce x i zachowaj kolejność działań.",
            F(a * n - b),
        )
        work = f"f({n})={a}·{n}−{b}"
    elif skill == "vertex":
        q, hint = (
            f"Podaj wierzchołek paraboli y=(x−{a})²+{b}.",
            "W postaci y=(x−p)²+q wierzchołek ma współrzędne (p,q).",
        )
        return Exercise(
            skill,
            q,
            "Podaj p;q, np. 2;5.",
            (
                hint,
                "Zwróć uwagę na znak minus wewnątrz nawiasu.",
                "Druga współrzędna to wartość funkcji, gdy nawias jest zerem.",
            ),
            f"Wierzchołek: ({a},{b}).",
            (str(a), str(b)),
            p,
        )
    elif skill == "arithmetic":
        q, hint, value = (
            f"Ciąg arytmetyczny: a₁={a}, różnica r={b}. Oblicz a{n}.",
            "Użyj aₙ=a₁+(n−1)r.",
            F(a + (n - 1) * b),
        )
        work = f"{a}+({n}−1)·{b}"
    elif skill == "geometric":
        q, hint, value = (
            f"Ciąg geometryczny: a₁={a}, iloraz q={b}. Oblicz a{n}.",
            "Użyj aₙ=a₁·q^(n−1).",
            F(a * b ** (n - 1)),
        )
        work = f"{a}·{b}^({n}−1)"
    elif skill == "trig":
        q, hint, value = (
            f"Przyprostokątna naprzeciw kąta α ma długość {3 * a}, a przeciwprostokątna {5 * a}. Oblicz sin α.",
            "Sinus kąta ostrego to stosunek przeciwległej przyprostokątnej do przeciwprostokątnej.",
            F(3, 5),
        )
        work = f"sin α={3 * a}/{5 * a}"
    elif skill == "pythagoras":
        q, hint, value = (
            f"Przyprostokątne mają długości {3 * a} i {4 * a}. Oblicz przeciwprostokątną.",
            "Zastosuj c²=a²+b²; wybierz dodatnią długość.",
            F(5 * a),
        )
        work = f"c²={3 * a}²+{4 * a}²={25 * a * a}"
    elif skill == "triangle":
        q, hint, value = (
            f"Podstawa trójkąta ma długość {a}, a wysokość opuszczona na tę podstawę {b}. Oblicz pole.",
            "Pole trójkąta to połowa iloczynu podstawy i odpowiadającej jej wysokości.",
            F(a * b, 2),
        )
        work = f"P={a}·{b}/2"
    elif skill == "trapezoid":
        q, hint, value = (
            f"Podstawy trapezu mają długości {a} i {a + b}, wysokość {n}. Oblicz pole.",
            "Pomnóż połowę sumy podstaw przez wysokość.",
            F((2 * a + b) * n, 2),
        )
        work = f"P=({a}+{a + b})·{n}/2"
    elif skill == "circle":
        q, hint, value = (
            f"Koło ma promień {a}. Pole zapisz jako k·π. Podaj k.",
            "Pole koła wynosi πr². Zwróć uwagę, że podano promień.",
            F(a * a),
        )
        work = f"P=π·{a}²={a * a}π, k={a * a}"
    elif skill == "coordinate":
        q, hint, value = (
            f"Oblicz odległość punktów A=({b},{n}) i B=({b + 3 * a},{n + 4 * a}).",
            "Odległość to pierwiastek sumy kwadratów różnic współrzędnych.",
            F(5 * a),
        )
        work = f"d²=({3 * a})²+({4 * a})²={25 * a * a}"
    elif skill == "line":
        q, hint, value = (
            f"Prosta przechodzi przez A=(0,{b}), B=({a},{b + n}). Oblicz współczynnik kierunkowy.",
            "Podziel zmianę y przez zmianę x (punkty mają różne x).",
            F(n, a),
        )
        work = f"m=({b + n}−{b})/({a}−0)"
    elif skill == "sphere":
        q, hint, value = (
            f"Kula ma promień {a}. Objętość zapisz jako k·π. Podaj k.",
            "Objętość kuli to (4/3)πr³.",
            F(4 * a**3, 3),
        )
        work = f"k=4·{a}³/3"
    elif skill == "prism":
        q, hint, value = (
            f"Prostopadłościan ma krawędzie {a}, {b}, {n}. Oblicz objętość.",
            "Pomnóż pole prostokątnej podstawy przez wysokość.",
            F(a * b * n),
        )
        work = f"V={a}·{b}·{n}"
    elif skill == "cone":
        q, hint, value = (
            f"Stożek ma promień podstawy {a} i wysokość {b}. Objętość zapisz jako k·π. Podaj k.",
            "Objętość stożka to jedna trzecia iloczynu pola podstawy i wysokości.",
            F(a * a * b, 3),
        )
        work = f"k={a}²·{b}/3"
    elif skill == "combination":
        p["n"] = n = a + n
        q, hint, value = (
            f"Na ile sposobów wybierzesz 2 osoby z grupy {n} osób? Kolejność nie ma znaczenia.",
            "Policz uporządkowane pary różnych osób i podziel przez 2.",
            F(n * (n - 1), 2),
        )
        work = f"{n}·({n}−1)/2"
    elif skill == "probability":
        q, hint, value = (
            f"W urnie jest {a} kul czerwonych i {b} niebieskich. Losujemy jedną kulę; każda jest jednakowo prawdopodobna. Oblicz prawdopodobieństwo czerwonej.",
            "Podziel liczbę wyników sprzyjających przez liczbę wszystkich wyników.",
            F(a, a + b),
        )
        work = f"P={a}/({a}+{b})"
    elif skill == "mean":
        q, hint, value = (
            f"Oblicz średnią arytmetyczną liczb {a}, {b}, {n}.",
            "Dodaj wszystkie wartości i podziel przez ich liczbę.",
            F(a + b + n, 3),
        )
        work = f"({a}+{b}+{n})/3"
    elif skill == "median":
        values = [a, b, n, a + b, a + n]
        q, hint, value = (
            f"Oblicz medianę liczb: {', '.join(map(str, values))}.",
            "Uporządkuj pięć liczb rosnąco i wybierz środkową.",
            F(sorted(values)[2]),
        )
        work = f"Uporządkowany zbiór: {sorted(values)}"
    else:
        q, hint, value = (
            f"Prostokąt ma obwód {4 * a}. Jakie jest największe możliwe pole? Długości boków są dodatnimi liczbami rzeczywistymi.",
            "Wyraź pole jako funkcję jednego boku. Maksimum paraboli wyznacz w wierzchołku.",
            F(a * a),
        )
        work = f"P(x)=x({2 * a}−x)={a * a}−(x−{a})², 0<x<{2 * a}"
    expected = (str(value),)
    return Exercise(
        skill,
        q,
        fmt,
        (
            hint,
            "Zapisz dane z treści i podstaw do wskazanej zależności.",
            "Sprawdź znaki i rachunki; ułamek możesz zostawić bez zamiany na liczbę dziesiętną.",
        ),
        f"{work}. Wynik: {value}.",
        expected,
        p,
    )
