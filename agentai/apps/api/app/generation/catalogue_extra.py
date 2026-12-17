"""Additional bounded material families and their independent mathematical invariants."""

from fractions import Fraction as F
from itertools import product
from math import prod
from random import Random

from app.tutoring.curriculum import Exercise

SKILLS = {
    "arithmetic_mix": ("I", "Działania wieloetapowe na ułamkach"),
    "divisibility_certificate": ("I", "Dowód podzielności — certyfikat algebraiczny"),
    "remainder_square": ("I", "Reszty z dzielenia i kwadraty liczb"),
    "root_odd": ("I", "Pierwiastek nieparzysty z liczby ujemnej"),
    "root_simplify": ("I", "Wyłączanie czynnika przed pierwiastek"),
    "rational_power": ("I", "Potęgi o wykładniku wymiernym"),
    "power_compare": ("I", "Porównywanie potęg i monotoniczność"),
    "interval_intersection": ("I", "Część wspólna przedziałów"),
    "absolute": ("I", "Równanie z wartością bezwzględną"),
    "compound_percent": ("I", "Procent składany"),
    "log_rules": ("I", "Logarytm iloczynu, ilorazu i potęgi"),
    "polynomial_sum": ("II", "Dodawanie i odejmowanie wielomianów"),
    "polynomial_product": ("II", "Mnożenie wielomianów"),
    "factor_common": ("II", "Wyłączanie wspólnego czynnika"),
    "difference_squares": ("II", "Różnica kwadratów"),
    "rational_expression": ("II", "Wyrażenia wymierne — skracanie i dziedzina"),
    "linear_degenerate": ("III", "Równanie sprzeczne lub tożsamościowe"),
    "quadratic_zero": ("III", "Równanie kwadratowe z pierwiastkiem podwójnym"),
    "quadratic_none": ("III", "Równanie kwadratowe bez pierwiastków rzeczywistych"),
    "quadratic_inequality": ("III", "Nierówność kwadratowa i przedziały rozwiązań"),
    "polynomial_roots": ("III", "Równanie wielomianowe w postaci iloczynowej"),
    "general_system": ("IV", "Układ liniowy z różnymi współczynnikami"),
    "system_classify": ("IV", "Układ oznaczony, nieoznaczony lub sprzeczny"),
    "system_word": ("IV", "Układ równań w zadaniu tekstowym"),
    "table_value": ("V", "Odczyt tabeli wartości funkcji"),
    "graph_read": ("V", "Wykres łamanej opisany punktami — maksimum"),
    "piecewise": ("V", "Funkcja określona różnymi wzorami"),
    "function_domain": ("V", "Dziedzina funkcji z pierwiastkiem i mianownikiem"),
    "linear_formula": ("V", "Wzór funkcji liniowej z dwóch punktów"),
    "quadratic_forms": ("V", "Postać ogólna i kanoniczna funkcji kwadratowej"),
    "quadratic_fit": ("V", "Wzór paraboli z miejsc zerowych i punktu"),
    "quadratic_extrema": ("V", "Ekstrema paraboli w przedziale domkniętym"),
    "function_translation": ("V", "Przesunięcie wykresu funkcji"),
    "inverse": ("V", "Proporcjonalność odwrotna"),
    "exponential": ("V", "Model wzrostu wykładniczego"),
    "logarithmic": ("V", "Model logarytmiczny — odczyt argumentu"),
    "sequence_formula": ("VI", "Ciąg określony wzorem ogólnym"),
    "sequence_recursive": ("VI", "Ciąg określony rekurencyjnie"),
    "sequence_monotonic": ("VI", "Monotoniczność ciągu"),
    "sequence_type": ("VI", "Rozpoznawanie ciągu arytmetycznego i geometrycznego"),
    "arithmetic_sum": ("VI", "Suma ciągu arytmetycznego"),
    "geometric_sum": ("VI", "Suma ciągu geometrycznego"),
    "sequence_context": ("VI", "Ciąg w zadaniu praktycznym"),
    "cosine": ("VII", "Cosinus kąta ostrego i rozwartego"),
    "tangent": ("VII", "Tangens i boki trójkąta prostokątnego"),
    "trig_special": ("VII", "Wartości funkcji dla kątów szczególnych"),
    "trig_identity": ("VII", "Tożsamość trygonometryczna i znak funkcji"),
    "cosine_rule": ("VII", "Twierdzenie cosinusów"),
    "sine_rule": ("VII", "Twierdzenie sinusów"),
    "trig_triangle_area": ("VII", "Pole trójkąta z kątem między bokami"),
    "chord": ("VIII", "Cięciwa i odległość od środka okręgu"),
    "tangent_segment": ("VIII", "Odcinek stycznej do okręgu"),
    "triangle_classify": ("VIII", "Rozpoznawanie trójkąta na podstawie boków"),
    "regular_polygon": ("VIII", "Kąty wielokąta foremnego"),
    "parallelogram": ("VIII", "Kąty równoległoboku"),
    "rhombus": ("VIII", "Pole rombu z przekątnych"),
    "inscribed_angle": ("VIII", "Kąt wpisany i środkowy"),
    "sector": ("VIII", "Pole wycinka koła"),
    "arc": ("VIII", "Długość łuku okręgu"),
    "thales": ("VIII", "Twierdzenie Talesa"),
    "similarity": ("VIII", "Skala podobieństwa, obwody i pola"),
    "triangle_centroid": ("VIII", "Środek ciężkości trójkąta"),
    "triangle_incircle": ("VIII", "Okrąg wpisany w trójkąt prostokątny"),
    "triangle_circumcircle": ("VIII", "Okrąg opisany na trójkącie prostokątnym"),
    "geometry_proof": ("VIII", "Dowód geometryczny — środkowa i pola"),
    "line_intersection": ("IX", "Punkt przecięcia dwóch prostych"),
    "line_general": ("IX", "Prosta równoległa — równanie ogólne"),
    "circle_equation": ("IX", "Równanie okręgu i jego środek"),
    "reflection": ("IX", "Symetria względem osi i początku układu"),
    "pyramid": ("X", "Objętość ostrosłupa"),
    "cylinder": ("X", "Objętość i pole powierzchni walca"),
    "prism_surface": ("X", "Pole powierzchni prostopadłościanu"),
    "cone_surface": ("X", "Pole powierzchni stożka"),
    "sphere_surface": ("X", "Pole powierzchni kuli"),
    "solid_angle": ("X", "Kąt przekątnej prostopadłościanu z podstawą"),
    "solid_similarity": ("X", "Objętości brył podobnych"),
    "space_lines": ("X", "Wzajemne położenie prostych w przestrzeni"),
    "product_rule": ("XI", "Reguła mnożenia"),
    "sum_rule": ("XI", "Reguła dodawania i mnożenia"),
    "digit_count": ("XI", "Zliczanie liczb z ograniczeniami cyfr"),
    "dice_probability": ("XII", "Prawdopodobieństwo sumy oczek dwóch kostek"),
    "without_replacement": ("XII", "Losowanie bez zwracania"),
    "weighted_mean": ("XII", "Średnia ważona"),
    "mode": ("XII", "Dominanta danych"),
    "optimize_revenue": ("XIII", "Optymalizacja przychodu i dziedzina modelu"),
}

PROOF_SKILLS = frozenset({"divisibility_certificate", "remainder_square", "geometry_proof"})


def generate(skill: str, p: dict[str, int]) -> Exercise:
    a, b, n, c, s = (p[k] for k in ("a", "b", "n", "c", "s"))
    leg, opposite, hyp = (a + b) ** 2 - b * b, 2 * b * (a + b), (a + b) ** 2 + b * b
    fmt = "Podaj liczbę lub ułamek zwykły (np. 3/4); w zapisie dziesiętnym możesz użyć przecinka."
    values: tuple[F | int, ...]
    if skill == "arithmetic_mix":
        q = f"Oblicz ({a}/{b} − {n}/{b}) : ({c}/{b})."
        hint, work, values = (
            "Dzielenie przez ułamek zastąp mnożeniem przez jego odwrotność.",
            f"(({a}−{n})/{b})·({b}/{c}) = ({a}−{n})/{c}",
            (F(a - n, c),),
        )
    elif skill == "divisibility_certificate":
        q = f"Wykaż, że dla każdej liczby całkowitej k liczba (2k+{a})²−{a * a} jest podzielna przez 4. Uzupełnij certyfikat: (2k+{a})²−{a * a}=4(Ak²+Bk). Podaj A;B. Pełny dowód ocenia nauczyciel."
        hint, work, values = (
            "Rozwiń kwadrat sumy i wyłącz 4.",
            f"(2k+{a})²−{a * a}=4k²+{4 * a}k=4(k²+{a}k). Dla całkowitego k wyrażenie w nawiasie jest całkowite, więc podzielność zachodzi.",
            (1, a),
        )
    elif skill == "remainder_square":
        r = c % 2 + 1
        q = f"Dla każdej liczby całkowitej k niech m={3 * a}k+{r}. Wykaż, że m²−1 jest podzielne przez 3. Uzupełnij certyfikat m²−1=3(Ak²+Bk+C). Podaj A;B;C. Pełny dowód ocenia nauczyciel."
        hint, work, values = (
            "Rozwiń kwadrat i podziel współczynniki przez 3.",
            f"({3 * a}k+{r})²−1={9 * a * a}k²+{6 * a * r}k+{r * r - 1}=3({3 * a * a}k²+{2 * a * r}k+{(r * r - 1) // 3}). Nawias jest całkowity dla całkowitego k.",
            (3 * a * a, 2 * a * r, (r * r - 1) // 3),
        )
    elif skill == "root_odd":
        q = f"Oblicz pierwiastek trzeciego stopnia z liczby {-(a**3)}."
        hint, work, values = (
            "Pierwiastek nieparzysty zachowuje znak liczby pod pierwiastkiem.",
            f"({-a})³={-(a**3)}",
            (-a,),
        )
    elif skill == "root_simplify":
        q = f"Zapisz √{2 * a * a} w postaci k√2, gdzie k jest dodatnie. Podaj k."
        hint, work, values = (
            "Wyodrębnij największy kwadrat będący czynnikiem liczby pod pierwiastkiem.",
            f"√({a * a}·2)={a}√2",
            (a,),
        )
    elif skill == "rational_power":
        q = f"Oblicz ({a**n})^(-1/{n})."
        hint, work, values = (
            "Wykładnik 1/n oznacza pierwiastek n-tego stopnia, a minus — odwrotność.",
            f"({a}^{n})^(-1/{n})={a}^(-1)",
            (F(1, a),),
        )
    elif skill == "power_compare":
        base = str(a) if s > 0 else f"1/{a}"
        q = f"Porównaj ({base})^{n} oraz ({base})^{n + b}. Wstaw znak <, > lub = między wyrażeniami w tej kolejności."
        fmt = "Podaj jeden znak: <, > lub =."
        hint, work, values = (
            "Sprawdź, czy dodatnia podstawa jest większa od 1, czy mniejsza od 1.",
            f"Iloraz drugiej potęgi przez pierwszą to ({base})^{b}; jest {'większy' if s > 0 else 'mniejszy'} od 1.",
            (-s,),
        )
    elif skill == "interval_intersection":
        q = f"Wyznacz część wspólną przedziałów [{a};{a + b + n}] i [{a + b};{a + b + 2 * n}]."
        fmt = "Podaj przedział [p;q], np. [2;5]."
        hint, work, values = (
            "W części wspólnej wybierz większy lewy i mniejszy prawy koniec.",
            f"Lewy koniec: max({a},{a + b})={a + b}; prawy: min({a + b + n},{a + b + 2 * n})={a + b + n}.",
            (a + b, a + b + n),
        )
    elif skill == "absolute":
        q = f"Rozwiąż równanie |x−{a}|={b}."
        hint, work, values = (
            "Odległość x od wskazanej liczby może być osiągnięta po dwóch stronach osi.",
            f"x−{a}={b} lub x−{a}=−{b}, stąd x={a + b} lub x={a - b}.",
            (a - b, a + b),
        )
    elif skill == "compound_percent":
        rate, years = b * 5, c % 3 + 1
        q = f"Kapitał {100 * a} zł zwiększa się co rok o {rate}% przez {years} pełne lata. Oblicz końcową kwotę. Pomijamy podatki i opłaty; nie zaokrąglaj wyniku."
        hint, work, values = (
            "Każdy rok oznacza pomnożenie aktualnego kapitału przez ten sam czynnik.",
            f"K={100 * a}·(1+{rate}/100)^{years}",
            (100 * a * F(100 + rate, 100) ** years,),
        )
    elif skill == "log_rules":
        q = f"Oblicz log_{a}({a**b}·{a**c}) − log_{a}({a**n})."
        hint, work, values = (
            "Logarytm iloczynu jest sumą logarytmów; rozpoznaj potęgi podstawy.",
            f"{b}+{c}−{n}",
            (b + c - n,),
        )
    elif skill == "polynomial_sum":
        q = f"Uprość ({a}x²+{b}x+{n}) − ({c}x²−{a}x+{b}). Podaj współczynniki przy x², x oraz wyraz wolny."
        hint, work, values = (
            "Odejmując nawias, zmień znaki wszystkich jego wyrazów.",
            f"({a}−{c})x²+({b}+{a})x+({n}−{b})",
            (a - c, b + a, n - b),
        )
    elif skill == "polynomial_product":
        q = f"Rozwiń ({a}x+{b})({c}x−{n}). Podaj współczynniki przy x², x oraz wyraz wolny."
        hint, work, values = (
            "Pomnóż każdy wyraz pierwszego nawiasu przez każdy wyraz drugiego.",
            f"{a * c}x²+({b * c}−{a * n})x−{b * n}",
            (a * c, b * c - a * n, -b * n),
        )
    elif skill == "factor_common":
        q = f"Uzupełnij tożsamość {a * b}x³+{a * n}x² = {a}x²(Ax+B). Podaj A;B."
        hint, work, values = (
            "Podziel oba składniki przez czynnik stojący przed nawiasem.",
            f"{a}x²({b}x+{n})",
            (b, n),
        )
    elif skill == "difference_squares":
        q = f"Uzupełnij rozkład {a * a}x²−{b * b}=({a}x−{b})(Ax+B). Podaj A;B."
        hint, work, values = "Użyj wzoru u²−v²=(u−v)(u+v).", f"({a}x−{b})({a}x+{b})", (a, b)
    elif skill == "rational_expression":
        q = f"Uprość (x²−{a * a})/(x−{a}), zachowując dziedzinę. Podaj A;B dla wyniku x+A i wykluczenia x≠B."
        hint, work, values = (
            "Skracanie czynnika nie usuwa wykluczenia z pierwotnego mianownika.",
            f"(x−{a})(x+{a})/(x−{a})=x+{a}, x≠{a}.",
            (a, a),
        )
    elif skill == "linear_degenerate":
        delta = 0 if s > 0 else b
        q = f"Określ liczbę rozwiązań równania {a}(x+{b})={a}x+{a * b + delta}. Podaj 0, jeśli jest sprzeczne, albo 2, jeśli jest tożsamościowe (nieskończenie wiele rozwiązań)."
        hint, work, values = (
            "Rozwiń lewą stronę i odejmij wyrazy z x.",
            f"Po redukcji: {a * b}={a * b + delta}. {'Równość zawsze prawdziwa.' if delta == 0 else 'Równość fałszywa.'}",
            (2 if delta == 0 else 0,),
        )
    elif skill == "quadratic_zero":
        q = f"Rozwiąż równanie x²−{2 * a}x+{a * a}=0."
        hint, work, values = (
            "Rozpoznaj kwadrat różnicy.",
            f"(x−{a})²=0, więc x={a} (pierwiastek podwójny).",
            (a,),
        )
    elif skill == "quadratic_none":
        q = f"Ile rozwiązań rzeczywistych ma równanie (x−{a})²+{b}=0? Uzasadnij i podaj liczbę rozwiązań."
        hint, work, values = (
            "Kwadrat liczby rzeczywistej jest nieujemny.",
            f"(x−{a})²+{b}≥{b}>0. Brak rozwiązań rzeczywistych.",
            (0,),
        )
    elif skill == "quadratic_inequality":
        sign = "≤" if s > 0 else "≥"
        q = f"Rozwiąż nierówność (x−{a})(x−{a + b}) {sign} 0."
        fmt = "Podaj [p;q] albo (-∞;p]∪[q;+∞), zależnie od zbioru rozwiązań."
        hint, work, values = (
            "Zaznacz miejsca zerowe i zbadaj znaki obu czynników na trzech przedziałach.",
            f"Miejsca zerowe: {a}, {a + b}. Iloczyn jest ujemny między nimi i dodatni poza nimi. Końce włączamy.",
            (a, a + b, 0 if s > 0 else 1),
        )
    elif skill == "polynomial_roots":
        q = f"Rozwiąż (x+{a})(x−{b})(x−{b + n})=0. Podaj wszystkie pierwiastki."
        hint, work, values = (
            "Iloczyn jest zerem, gdy przynajmniej jeden czynnik jest zerem.",
            f"x=−{a}, x={b} lub x={b + n}.",
            (-a, b, b + n),
        )
    elif skill == "general_system":
        q = f"Rozwiąż układ: {c}x+y={c * a + b}, x−{n}y={a - n * b}. Podaj x;y."
        hint, work, values = (
            "Wyznacz y z pierwszego równania i podstaw do drugiego.",
            f"y={c * a + b}−{c}x; ({1 + n * c})x={a * (1 + n * c)}. Stąd x={a}, y={b}.",
            (a, b),
        )
    elif skill == "system_classify":
        delta = c % 3
        coeff = 2 if delta < 2 else 3
        rhs = 2 * (a + b) + (b if delta == 1 else 0)
        q = f"Określ rodzaj układu x+y={a + b}, 2x+{coeff}y={rhs}. Podaj 0: sprzeczny, 1: oznaczony, 2: nieoznaczony."
        hint, work, values = (
            "Porównaj równania po pomnożeniu pierwszego przez 2.",
            f"Różnica drugiego równania i podwojonego pierwszego: {coeff - 2}y={rhs - 2 * (a + b)}. Wynika z niej {'tożsamość' if delta == 0 else 'sprzeczność' if delta == 1 else 'jedno y, a następnie jedno x'}.",
            (2 if delta == 0 else 0 if delta == 1 else 1,),
        )
    elif skill == "system_word":
        q = f"Kupiono razem {a + b} biletów: normalne po {2 * n} zł i ulgowe po {n} zł. Zapłacono {2 * n * a + n * b} zł. Ile kupiono biletów normalnych i ulgowych? Podaj w tej kolejności."
        hint, work, values = (
            "Jedno równanie opisuje liczbę biletów, drugie — sumę cen.",
            f"x+y={a + b}; {2 * n}x+{n}y={2 * n * a + n * b}. Po odjęciu {n} razy pierwszego równania: {n}x={n * a}; x={a}, y={b}.",
            (a, b),
        )
    elif skill == "table_value":
        q = f"Tabela funkcji: x: −1 | 0 | 1 | 2; f(x): {a} | {b} | {n} | {c}. Oblicz f(−1)+f(2)."
        hint, work, values = (
            "Odczytaj wartości z kolumn odpowiednich argumentów, a potem je dodaj.",
            f"f(−1)+f(2)={a}+{c}",
            (a + c,),
        )
    elif skill == "graph_read":
        q = f"Wykres funkcji jest łamaną łączącą kolejno punkty A=(−{a},0), B=(0,{b}), C=({n},−{c}), razem z końcami. Podaj argument maksimum i maksymalną wartość funkcji."
        hint, work, values = (
            "Na odcinku funkcja liniowa osiąga maksimum na jednym z końców.",
            f"Porównujemy wysokości wierzchołków: 0, {b}, −{c}. Najwyższy jest B=(0,{b}).",
            (0, b),
        )
    elif skill == "piecewise":
        arg = -c if s < 0 else c
        q = f"f(x)={a}x+{b} dla x<0 oraz f(x)=x²−{n} dla x≥0. Oblicz f({arg})."
        hint, work, values = (
            "Najpierw wybierz wzór zgodnie z argumentem.",
            f"Dla x={arg} używamy {'pierwszego' if arg < 0 else 'drugiego'} wzoru.",
            (a * arg + b if arg < 0 else arg * arg - n,),
        )
    elif skill == "function_domain":
        q = f"Wyznacz dziedzinę f(x)=√(x+{b})/(x−{a}). Zapisz ją jako [p;q)∪(q;+∞). Podaj p;q."
        hint, work, values = (
            "Pod pierwiastkiem musi być nieujemna liczba, a mianownik musi być różny od zera.",
            f"x≥−{b} i x≠{a}, więc dziedzina to [−{b};{a})∪({a};+∞).",
            (-b, a),
        )
    elif skill == "linear_formula":
        q = f"Wykres f(x)=mx+k przechodzi przez (0,{b}) i ({c},{a * c + b}). Podaj m;k."
        hint, work, values = (
            "Podstaw współrzędne obu punktów do wzoru funkcji.",
            f"k={b}; {c}m+{b}={a * c + b}, więc m={a}.",
            (a, b),
        )
    elif skill == "quadratic_forms":
        q = f"Zapisz f(x)={c}(x−{a})²+{b} jako Ax²+Bx+C. Podaj A;B;C."
        hint, work, values = (
            "Rozwiń kwadrat i pomnóż wszystkie jego składniki przez współczynnik.",
            f"f(x)={c}x²−{2 * c * a}x+{c * a * a + b}.",
            (c, -2 * c * a, c * a * a + b),
        )
    elif skill == "quadratic_fit":
        q = f"Parabola ma miejsca zerowe {a} i {-b} oraz przechodzi przez (0,{-c * a * b}). Zapisz f(x)=A(x−{a})(x+{b}). Podaj A."
        hint, work, values = (
            "Podstaw współrzędne dodatkowego punktu do postaci iloczynowej.",
            f"−{c * a * b}=A·(−{a})·{b}, więc A={c}.",
            (c,),
        )
    elif skill == "quadratic_extrema":
        q = f"Wyznacz najmniejszą i największą wartość f(x)=(x−{a})²+{b} w przedziale [{a - c};{a + n}]. Podaj min;max."
        hint, work, values = (
            "Uwzględnij wierzchołek należący do przedziału oraz oba końce.",
            f"Wierzchołek daje {b}; końce dają {c * c + b} i {n * n + b}. Minimum to {b}, maksimum to {max(c * c, n * n) + b}.",
            (b, max(c * c, n * n) + b),
        )
    elif skill == "function_translation":
        q = f"Wykres f ma punkt ({a},{b}). Wykres g(x)=f(x−{c})+{n} powstał przez przesunięcie. Podaj współrzędne obrazu tego punktu."
        hint, work, values = (
            "Zastąpienie x przez x−c przesuwa wykres w prawo o c.",
            f"({a},{b}) → ({a + c},{b + n}).",
            (a + c, b + n),
        )
    elif skill == "inverse":
        q = f"Wielkości x i y są odwrotnie proporcjonalne. Gdy x={a}, y={b * n}. Oblicz y dla x={a * b}."
        hint, work, values = (
            "Iloczyn wielkości odwrotnie proporcjonalnych jest stały.",
            f"xy={a * b * n}; y={a * b * n}/{a * b}.",
            (n,),
        )
    elif skill == "exponential":
        q = f"Populacja w modelu rośnie {c + 1}-krotnie w każdym okresie. Początkowo liczy {a * b}. Ile wyniesie po {n} okresach?"
        hint, work, values = (
            "Zapisz wielokrotne mnożenie jako potęgę.",
            f"N={a * b}·{c + 1}^{n}",
            (a * b * (c + 1) ** n,),
        )
    elif skill == "logarithmic":
        q = f"Wskaźnik L jest opisany wzorem L=log_{a}(A/{b}), A>0. Wyznacz A, gdy L={c}."
        hint, work, values = (
            "Zapis logarytmiczny zamień na równoważny zapis potęgowy.",
            f"A/{b}={a}^{c}, zatem A={b}·{a}^{c}.",
            (b * a**c,),
        )
    elif skill == "sequence_formula":
        q = f"Ciąg określono wzorem a_k=({a}k+{b})/(k+{c}). Oblicz a_{n}."
        hint, work, values = (
            "Indeks podstaw zarówno w liczniku, jak i w mianowniku.",
            f"a_{n}=({a}·{n}+{b})/({n}+{c})",
            (F(a * n + b, n + c),),
        )
    elif skill == "sequence_recursive":
        q = f"a₁={a}, a_(k+1)=2a_k+{b}. Oblicz a_{c + 2}."
        terms = [a]
        for _ in range(c + 1):
            terms.append(2 * terms[-1] + b)
        hint, work, values = (
            "Obliczaj kolejne wyrazy, zaczynając od podanego pierwszego.",
            "Kolejne wyrazy: " + ", ".join(map(str, terms)),
            (terms[-1],),
        )
    elif skill == "sequence_monotonic":
        q = f"Dla k≥1 ciąg ma wzór a_k={s * a}k+{b}. Określ, czy jest rosnący, czy malejący."
        fmt = "Podaj: rosnący lub malejący."
        hint, work, values = (
            "Zbadaj znak różnicy dwóch kolejnych wyrazów.",
            f"a_(k+1)−a_k={s * a}, więc ciąg jest {'rosnący' if s > 0 else 'malejący'}.",
            (s,),
        )
    elif skill == "sequence_type":
        terms = [a + i * b for i in range(4)] if s > 0 else [a * b**i for i in range(4)]
        q = f"Ciąg jest arytmetyczny albo geometryczny i zaczyna się od {', '.join(map(str, terms))}. Rozpoznaj jego rodzaj."
        fmt = "Podaj: arytmetyczny lub geometryczny."
        hint, work, values = (
            "Porównaj kolejne różnice i ilorazy. Dane wyrazy są dodatnie.",
            f"Stały {'przyrost' if s > 0 else 'iloraz'} wynosi {b}.",
            (s,),
        )
    elif skill == "arithmetic_sum":
        q = f"Ciąg arytmetyczny: a₁={a}, r={s * b}. Oblicz sumę {n} początkowych wyrazów."
        hint, work, values = (
            "Znajdź ostatni wyraz sumy i zastosuj wzór na średnią pierwszego i ostatniego.",
            f"S={n}·(2·{a}+({n}−1)·({s * b}))/2",
            (F(n * (2 * a + (n - 1) * s * b), 2),),
        )
    elif skill == "geometric_sum":
        q = f"Ciąg geometryczny: a₁={a}, q={b}. Oblicz sumę {n} początkowych wyrazów."
        hint, work, values = (
            "Iloraz nie jest równy 1, więc użyj wzoru na sumę geometryczną.",
            f"S={a}·({b}^{n}−1)/({b}−1)",
            (F(a * (b**n - 1), b - 1),),
        )
    elif skill == "sequence_context":
        q = f"W pierwszym rzędzie sali jest {a * b} miejsc, w każdym następnym o {c} więcej. Sala ma {n} rzędów. Ile miejsc jest łącznie?"
        hint, work, values = (
            "Liczby miejsc tworzą ciąg arytmetyczny; potrzebna jest suma, nie ostatni wyraz.",
            f"S={n}·(2·{a * b}+({n}−1)·{c})/2",
            (F(n * (2 * a * b + (n - 1) * c), 2),),
        )
    elif skill == "cosine":
        q = f"Kąt α jest {'ostry' if s > 0 else 'rozwarty'} i sin α={opposite}/{hyp}. Oblicz cos α."
        hint, work, values = (
            "Użyj sin²α+cos²α=1 i ustal znak cosinusa z rodzaju kąta.",
            f"cos²α=1−({opposite}/{hyp})²=({leg}/{hyp})², zatem cos α={F(s * leg, hyp)}.",
            (F(s * leg, hyp),),
        )
    elif skill == "tangent":
        q = f"W trójkącie prostokątnym przyprostokątna naprzeciw α ma długość {a}, a przy α długość {b}. Oblicz tg α."
        hint, work, values = (
            "Tangens to stosunek przyprostokątnej przeciwległej do przyległej.",
            f"tg α={a}/{b}",
            (F(a, b),),
        )
    elif skill == "trig_special":
        angle = [30, 45, 60, 90][(c - 1) % 4]
        val = [F(1, 4), F(1, 2), F(3, 4), F(1)][(c - 1) % 4]
        q = f"Oblicz {a}·sin²({angle}°)."
        hint, work, values = (
            "Skorzystaj z dokładnych wartości sinusa kątów szczególnych.",
            f"sin²({angle}°)={val}; mnożymy przez {a}.",
            (a * val,),
        )
    elif skill == "trig_identity":
        q = f"Kąt α jest ostry, cos α={leg}/{hyp}. Oblicz tg α."
        hint, work, values = (
            "Najpierw wyznacz dodatni sinus, następnie podziel go przez cosinus.",
            f"sin α=√(1−({leg}/{hyp})²)={opposite}/{hyp}; tg α={opposite}/{leg}.",
            (F(opposite, leg),),
        )
    elif skill == "cosine_rule":
        q = f"Boki trójkąta przyległe do kąta α mają długości {a} i {b}, a cos α=1/2. Oblicz kwadrat długości przeciwległego boku."
        hint, work, values = (
            "Zastosuj twierdzenie cosinusów.",
            f"d²={a}²+{b}²−2·{a}·{b}·(1/2)",
            (a * a + b * b - a * b,),
        )
    elif skill == "sine_rule":
        q = f"W trójkącie bok a={3 * a} leży naprzeciw kąta α, bok b naprzeciw β, sin α=3/5 i sin β=4/5. Oblicz b."
        hint, work, values = (
            "Zastosuj równość ilorazów boku i sinusa kąta naprzeciw niego.",
            f"b={3 * a}·(4/5)/(3/5)={4 * a}",
            (4 * a,),
        )
    elif skill == "trig_triangle_area":
        q = f"Dwa boki trójkąta mają długości {a} i {b}, a kąt między nimi wynosi 30°. Oblicz pole."
        hint, work, values = (
            "Pole wynosi połowę iloczynu boków i sinusa kąta między nimi.",
            f"P=(1/2)·{a}·{b}·(1/2)",
            (F(a * b, 4),),
        )
    elif skill == "chord":
        q = f"Okrąg ma promień {5 * a}. Odległość środka od cięciwy wynosi {3 * a}. Oblicz długość cięciwy."
        hint, work, values = (
            "Prostopadła ze środka dzieli cięciwę na połowy; użyj twierdzenia Pitagorasa.",
            f"Połowa cięciwy: √({5 * a}²−{3 * a}²)={4 * a}; cała cięciwa: {8 * a}.",
            (8 * a,),
        )
    elif skill == "tangent_segment":
        q = f"Punkt P leży w odległości {5 * a} od środka okręgu o promieniu {3 * a}. Oblicz długość odcinka stycznej od P do punktu styczności."
        hint, work, values = (
            "Promień w punkcie styczności jest prostopadły do stycznej.",
            f"d=√({5 * a}²−{3 * a}²)={4 * a}.",
            (4 * a,),
        )
    elif skill == "triangle_classify":
        kind = c % 3 - 1
        side = 5 * a + kind
        comparison = {-1: "<", 0: "=", 1: ">"}[kind]
        name = {-1: "ostrokątny", 0: "prostokątny", 1: "rozwartokątny"}[kind]
        q = f"Trójkąt ma boki {3 * a}, {4 * a}, {side}. Określ, czy jest ostrokątny, prostokątny czy rozwartokątny."
        fmt = "Podaj: ostrokątny, prostokątny lub rozwartokątny."
        hint, work, values = (
            "Porównaj kwadrat najdłuższego boku z sumą kwadratów dwóch pozostałych.",
            f"({side})² {comparison} ({3 * a})²+({4 * a})², więc trójkąt jest {name}.",
            (kind,),
        )
    elif skill == "regular_polygon":
        q = f"Oblicz miarę kąta wewnętrznego wielokąta foremnego o {a + 1} bokach (w stopniach)."
        hint, work, values = (
            "Suma kątów wewnętrznych wynosi (n−2)·180°, a kąty są równe.",
            f"α=({a + 1}−2)·180°/{a + 1}",
            (F((a - 1) * 180, a + 1),),
        )
    elif skill == "parallelogram":
        angle = a
        q = f"Jeden kąt równoległoboku ma {angle}°. Oblicz miarę kąta sąsiedniego."
        hint, work, values = (
            "Sąsiednie kąty równoległoboku sumują się do kąta półpełnego.",
            f"180°−{angle}°",
            (180 - angle,),
        )
    elif skill == "rhombus":
        q = f"Przekątne rombu mają długości {2 * a} i {2 * b}. Oblicz pole."
        hint, work, values = (
            "Pole rombu jest połową iloczynu prostopadłych przekątnych.",
            f"P={2 * a}·{2 * b}/2",
            (2 * a * b,),
        )
    elif skill == "inscribed_angle":
        q = f"Kąt środkowy ma miarę {a}°. Kąt wpisany oparto na tym samym łuku. Oblicz jego miarę."
        hint, work, values = (
            "Kąt wpisany ma połowę miary kąta środkowego opartego na tym samym łuku.",
            f"α={a}°/2",
            (F(a, 2),),
        )
    elif skill == "sector":
        q = f"Wycinek koła o promieniu {a} ma kąt środkowy {30 * c}°. Zapisz jego pole jako kπ. Podaj k."
        hint, work, values = (
            "Pole wycinka to odpowiednia część pola całego koła.",
            f"k=({30 * c}/360)·{a}²",
            (F(c * a * a, 12),),
        )
    elif skill == "arc":
        q = f"Łuk okręgu o promieniu {a} odpowiada kątowi środkowemu {30 * c}°. Zapisz długość łuku jako kπ. Podaj k."
        hint, work, values = (
            "Długość łuku to odpowiednia część obwodu okręgu.",
            f"k=({30 * c}/360)·2·{a}",
            (F(c * a, 6),),
        )
    elif skill == "thales":
        q = f"W trójkącie ABC punkt D leży na odcinku AB, punkt E na odcinku AC, DE∥BC. AD={a}, DB={b}, AE={a * c}. Oblicz EC."
        hint, work, values = (
            "Równoległe proste odcinają na ramionach kąta proporcjonalne odcinki.",
            f"AD/DB=AE/EC; {a}/{b}={a * c}/EC, więc EC={b * c}.",
            (b * c,),
        )
    elif skill == "similarity":
        q = f"Dwa prostokąty są podobne w skali {c + 1} (od mniejszego do większego). Mniejszy ma boki {a} i {b}. Podaj obwód i pole większego."
        hint, work, values = (
            "Obwód skaluje się liniowo, a pole z kwadratem skali.",
            f"O=2({a}+{b})·{c + 1}; P={a}·{b}·({c + 1})².",
            (2 * (a + b) * (c + 1), a * b * (c + 1) ** 2),
        )
    elif skill == "triangle_centroid":
        q = f"Środkowa trójkąta ma długość {3 * a}. Oblicz odległość środka ciężkości od wierzchołka leżącego na tej środkowej."
        hint, work, values = (
            "Środek ciężkości dzieli środkową w stosunku 2:1, licząc od wierzchołka.",
            f"d=(2/3)·{3 * a}",
            (2 * a,),
        )
    elif skill == "triangle_incircle":
        q = f"Trójkąt prostokątny ma boki {3 * a}, {4 * a}, {5 * a}. Oblicz promień okręgu wpisanego."
        hint, work, values = (
            "Skorzystaj z P=r·p, gdzie p jest połową obwodu.",
            f"P={6 * a * a}; p={6 * a}; r=P/p={a}.",
            (a,),
        )
    elif skill == "triangle_circumcircle":
        q = f"Trójkąt prostokątny ma przyprostokątne {3 * a}, {4 * a}. Oblicz promień okręgu opisanego."
        hint, work, values = (
            "Przeciwprostokątna jest średnicą okręgu opisanego.",
            f"c={5 * a}; R=c/2={F(5 * a, 2)}.",
            (F(5 * a, 2),),
        )
    elif skill == "geometry_proof":
        q = f"A=(0,0), B=({2 * a},0), C=({2 * b},{2 * n}); M jest środkiem AB. Wykaż, że CM dzieli trójkąt ABC na dwa trójkąty o równych polach. Podaj certyfikat: pole AMC;pole BMC. Pełne uzasadnienie ocenia nauczyciel."
        hint, work, values = (
            "Porównaj podstawy AM i MB oraz wspólną wysokość z C.",
            f"AM=MB={a}; oba trójkąty mają tę samą wysokość {2 * n}. Ich pola wynoszą (1/2)·{a}·{2 * n}={a * n}. Równe podstawy i wspólna wysokość dowodzą równości pól.",
            (a * n, a * n),
        )
    elif skill == "line_intersection":
        q = f"Wyznacz punkt przecięcia prostych y={a}x+{b} oraz y=−x+{(a + 1) * c + b}. Podaj x;y."
        hint, work, values = (
            "Przyrównaj prawe strony, a potem podstaw obliczone x do dowolnego równania.",
            f"({a}+1)x={(a + 1) * c}, x={c}; y={a * c + b}.",
            (c, a * c + b),
        )
    elif skill == "line_general":
        q = f"Prosta ma równanie {a}x+{b}y+C=0, jest równoległa do {a}x+{b}y+1=0 i przechodzi przez ({c},{n}). Oblicz C."
        hint, work, values = (
            "Podstaw współrzędne punktu do równania poszukiwanej prostej.",
            f"C=−{a}·{c}−{b}·{n}",
            (-a * c - b * n,),
        )
    elif skill == "circle_equation":
        q = f"Okrąg ma środek ({a},{-b}) i promień {n}. Zapisz równanie jako x²+y²+Dx+Ey+F=0. Podaj D;E;F."
        hint, work, values = (
            "Zapisz (x−p)²+(y−q)²=r² i rozwiń oba kwadraty.",
            f"(x−{a})²+(y+{b})²={n * n}; D={-2 * a}, E={2 * b}, F={a * a + b * b - n * n}.",
            (-2 * a, 2 * b, a * a + b * b - n * n),
        )
    elif skill == "reflection":
        kind = c % 3
        name = ["osi Ox", "osi Oy", "początku układu"][kind]
        values = ((a, -b), (-a, b), (-a, -b))[kind]
        q = f"Wyznacz obraz punktu ({a},{b}) w symetrii względem {name}. Podaj współrzędne."
        hint, work = (
            "Ustal, które współrzędne zmieniają znak.",
            f"Obraz: ({values[0]},{values[1]}).",
        )
    elif skill == "pyramid":
        q = f"Ostrosłup ma prostokątną podstawę o bokach {a}, {b} i wysokość {n}. Oblicz objętość."
        hint, work, values = (
            "Objętość jest jedną trzecią iloczynu pola podstawy i wysokości.",
            f"V={a}·{b}·{n}/3",
            (F(a * b * n, 3),),
        )
    elif skill == "cylinder":
        q = f"Walec ma promień {a} i wysokość {b}. Zapisz objętość jako vπ, a pole całkowite jako pπ. Podaj v;p."
        hint, work, values = (
            "Uwzględnij dwie podstawy i powierzchnię boczną.",
            f"V={a * a * b}π; P=2π·{a}²+2π·{a}·{b}={2 * a * (a + b)}π.",
            (a * a * b, 2 * a * (a + b)),
        )
    elif skill == "prism_surface":
        q = f"Prostopadłościan ma krawędzie {a}, {b}, {n}. Oblicz pole powierzchni całkowitej."
        hint, work, values = (
            "Są trzy pary jednakowych prostokątnych ścian.",
            f"P=2({a}·{b}+{a}·{n}+{b}·{n})",
            (2 * (a * b + a * n + b * n),),
        )
    elif skill == "cone_surface":
        q = f"Stożek ma promień podstawy {3 * a} i wysokość {4 * a}. Pole całkowite zapisz jako kπ. Podaj k."
        hint, work, values = (
            "Najpierw oblicz tworzącą, potem dodaj pole koła i powierzchni bocznej.",
            f"l={5 * a}; k=({3 * a})²+{3 * a}·{5 * a}={24 * a * a}.",
            (24 * a * a,),
        )
    elif skill == "sphere_surface":
        q = f"Kula ma promień {a}. Pole powierzchni zapisz jako kπ. Podaj k."
        hint, work, values = "Pole sfery wynosi 4πr².", f"k=4·{a}²", (4 * a * a,)
    elif skill == "solid_angle":
        q = f"Prostopadłościan ma podstawę o bokach {3 * a}, {4 * a} i wysokość {b}. Oblicz tangens kąta między przekątną bryły a płaszczyzną podstawy."
        hint, work, values = (
            "Rzut przekątnej bryły na podstawę jest przekątną podstawy.",
            f"Przekątna podstawy ma długość {5 * a}; tg α={b}/{5 * a}.",
            (F(b, 5 * a),),
        )
    elif skill == "solid_similarity":
        q = f"Bryły są podobne w skali {c + 1} (od mniejszej do większej). Objętość mniejszej wynosi {a * b}. Oblicz objętość większej."
        hint, work, values = (
            "Objętości skalują się z sześcianem skali długości.",
            f"V={a * b}·({c + 1})³",
            (a * b * (c + 1) ** 3,),
        )
    elif skill == "space_lines":
        kind = c % 3
        edge = ["CD", "BC", "CG"][kind]
        label = ["równoległe", "przecinające się", "skośne"][kind]
        q = f"W sześcianie ABCDEFGH wierzchołki ABCD są kolejno na dolnej ścianie, EFGH leżą odpowiednio nad nimi. Określ wzajemne położenie prostych AB i {edge}."
        fmt = "Podaj: równoległe, przecinające się lub skośne."
        hint, work, values = (
            "Sprawdź wspólny punkt i kierunek prostych; rozważ proste, nie tylko odcinki.",
            f"AB i {edge} są {label}.",
            (kind,),
        )
    elif skill == "product_rule":
        q = f"Zestaw składa się z jednej koszulki wybranej z {a}, jednych spodni z {b} i jednej pary butów z {n}. Ile zestawów można utworzyć?"
        hint, work, values = (
            "Każdy wybór można łączyć z każdym wyborem w pozostałych grupach.",
            f"{a}·{b}·{n}",
            (a * b * n,),
        )
    elif skill == "sum_rule":
        q = f"Wybierasz albo zestaw z jednej z {a} zup i jednego z {b} dań, albo jedną z {n} różnych pizz. Ile różnych zamówień jest możliwych?"
        hint, work, values = (
            "Pomnóż wybory wewnątrz zestawu i dodaj liczbę rozłącznych możliwości z drugiej kategorii.",
            f"{a}·{b}+{n}",
            (a * b + n,),
        )
    elif skill == "digit_count":
        digits = [0] + sorted(Random(p["seed"]).sample(range(1, 10), 4))
        even = sum(d % 2 == 0 for d in digits[1:])
        q = f"Ile trzycyfrowych liczb parzystych o różnych cyfrach można utworzyć z cyfr {', '.join(map(str, digits))}? Cyfra setek nie może być zerem."
        hint, work, values = (
            "Rozpatrz osobno cyfrę jedności równą 0 i jedności równą niezerowej cyfrze parzystej.",
            f"Jedności 0: 4·3=12. Pozostałe {even} możliwe cyfry jedności: {even}·3·3={9 * even}. Razem {12 + 9 * even}.",
            (12 + 9 * even,),
        )
    elif skill == "dice_probability":
        target = n + 2
        q = f"Rzucamy dwiema uczciwymi sześciennymi kostkami. Oblicz prawdopodobieństwo, że suma oczek wynosi {target}."
        count = 6 - abs(7 - target)
        hint, work, values = (
            "Wyniki dwóch kostek są uporządkowanymi parami; wszystkich jest 36.",
            f"Par o sumie {target} jest {count}, więc P={count}/36.",
            (F(count, 36),),
        )
    elif skill == "without_replacement":
        q = f"W urnie jest {a} kul czerwonych i {b} niebieskich. Losujemy dwie bez zwracania. Oblicz prawdopodobieństwo, że obie będą czerwone."
        hint, work, values = (
            "Po pierwszej czerwonej kuli zmniejsza się zarówno liczba czerwonych, jak i wszystkich kul.",
            f"P=({a}/{a + b})·({a - 1}/{a + b - 1})",
            (F(a * (a - 1), (a + b) * (a + b - 1)),),
        )
    elif skill == "weighted_mean":
        q = f"Wartość {a} ma wagę {c}, a wartość {b} wagę {n}. Oblicz średnią ważoną."
        hint, work, values = (
            "Podziel sumę wartości pomnożonych przez wagi przez sumę wag.",
            f"({a}·{c}+{b}·{n})/({c}+{n})",
            (F(a * c + b * n, c + n),),
        )
    elif skill == "mode":
        data = [a, a + b, a, a + n, a]
        q = f"Znajdź dominantę danych: {', '.join(map(str, data))}."
        hint, work, values = (
            "Dominanta to wartość występująca najczęściej.",
            f"Wartość {a} występuje trzy razy, pozostałe najwyżej dwa.",
            (a,),
        )
    elif skill == "optimize_revenue":
        q = f"Cena jednostkowa wynosi x zł, a liczba sprzedanych sztuk w modelu wynosi {2 * a * b}−{b}x, gdzie 0≤x≤{2 * a}. Wyznacz cenę dającą maksymalny przychód i ten przychód. Podaj cena;przychód."
        hint, work, values = (
            "Przychód to cena razy liczba sztuk; znajdź wierzchołek paraboli i sprawdź dziedzinę.",
            f"R(x)=−{b}x²+{2 * a * b}x={b * a * a}−{b}(x−{a})². Maksimum w x={a}, należącym do dziedziny, wynosi {b * a * a}.",
            (a, b * a * a),
        )
    else:
        raise ValueError("Unknown additional family")
    if len(values) > 1 and fmt.startswith("Podaj liczbę"):
        fmt = "Podaj wartości w kolejności wskazanej w zadaniu, rozdzielone średnikami. Dla zbioru pierwiastków kolejność jest dowolna."
    expected = tuple(str(F(value)) for value in values)
    solution = work
    return Exercise(
        skill,
        q,
        fmt,
        (
            hint,
            "Zapisz zależności i wykonaj działania bez przedwczesnego zaokrąglania.",
            "Sprawdź warunki zadania, dziedzinę oraz jednostki wyniku.",
        ),
        solution,
        expected,
        p,
    )


def verifies(skill: str, p: dict[str, int], v: list[F]) -> bool:
    """Validate equations, identities or exhaustive finite models; never stored answers."""
    a, b, n, c, s = (p[k] for k in ("a", "b", "n", "c", "s"))
    leg, opposite, hyp = (a + b) ** 2 - b * b, 2 * b * (a + b), (a + b) ** 2 + b * b
    lengths = {
        "divisibility_certificate": 2,
        "remainder_square": 3,
        "interval_intersection": 2,
        "absolute": 2,
        "polynomial_sum": 3,
        "polynomial_product": 3,
        "factor_common": 2,
        "difference_squares": 2,
        "rational_expression": 2,
        "quadratic_inequality": 3,
        "polynomial_roots": 3,
        "general_system": 2,
        "system_word": 2,
        "graph_read": 2,
        "function_domain": 2,
        "linear_formula": 2,
        "quadratic_forms": 3,
        "quadratic_extrema": 2,
        "function_translation": 2,
        "similarity": 2,
        "geometry_proof": 2,
        "line_intersection": 2,
        "circle_equation": 3,
        "reflection": 2,
        "cylinder": 2,
        "optimize_revenue": 2,
    }
    if len(v) != lengths.get(skill, 1):
        return False
    x = v[0]
    if skill == "arithmetic_mix":
        return x * c + n == a
    if skill == "divisibility_certificate":
        return 4 * x == 4 and 4 * v[1] == 2 * 2 * a
    if skill == "remainder_square":
        r = c % 2 + 1
        return 3 * x == 9 * a * a and 3 * v[1] == 6 * a * r and 3 * v[2] + 1 == r * r
    if skill == "root_odd":
        return x**3 == -(a**3)
    if skill == "root_simplify":
        return x > 0 and 2 * x * x == 2 * a * a
    if skill == "rational_power":
        return x > 0 and x**n * a**n == 1
    if skill == "power_compare":
        left, right = (F(a) if s > 0 else F(1, a)) ** n, (F(a) if s > 0 else F(1, a)) ** (n + b)
        return x == ((left > right) - (left < right))
    if skill == "interval_intersection":
        return x == max(a, a + b) and v[1] == min(a + b + n, a + b + 2 * n)
    if skill == "absolute":
        return len(set(v)) == 2 and all(abs(t - a) == b for t in v)
    if skill == "compound_percent":
        balance = F(100 * a)
        for _ in range(c % 3 + 1):
            balance += balance * F(b, 20)
        return x == balance
    if skill == "log_rules":
        return x.denominator == 1 and abs(x) <= 20 and F(a) ** int(x) * a**n == a**b * a**c
    if skill == "polynomial_sum":
        return all(
            x * t * t + v[1] * t + v[2] == (a * t * t + b * t + n) - (c * t * t - a * t + b)
            for t in (-1, 0, 1)
        )
    if skill == "polynomial_product":
        return all(x * t * t + v[1] * t + v[2] == (a * t + b) * (c * t - n) for t in (-1, 0, 1))
    if skill == "factor_common":
        return a * x == a * b and a * v[1] == a * n
    if skill == "difference_squares":
        return a * x == a * a and a * v[1] - b * x == 0 and -b * v[1] == -b * b
    if skill == "rational_expression":
        return v[1] == a and all((t + x) * (t - a) == t * t - a * a for t in (0, 1, -1))
    if skill == "linear_degenerate":
        return x == (2 if a * b == a * b + (0 if s > 0 else b) else 0)
    if skill == "quadratic_zero":
        return x * x - 2 * a * x + a * a == 0
    if skill == "quadratic_none":
        return x == 0 and (-2 * a) ** 2 - 4 * (a * a + b) < 0
    if skill == "quadratic_inequality":
        return (
            x < v[1]
            and all((t - a) * (t - a - b) == 0 for t in v[:2])
            and v[2] == (0 if s > 0 else 1)
        )
    if skill == "polynomial_roots":
        return len(set(v)) == 3 and all((t + a) * (t - b) * (t - b - n) == 0 for t in v)
    if skill == "general_system":
        return c * x + v[1] == c * a + b and x - n * v[1] == a - n * b
    if skill == "system_classify":
        delta = c % 3
        determinant = (2 if delta < 2 else 3) - 2
        consistent = 2 * (a + b) + (b if delta == 1 else 0) == 2 * (a + b)
        return x == (1 if determinant else 2 if consistent else 0)
    if skill == "system_word":
        return (
            x + v[1] == a + b and 2 * n * x + n * v[1] == 2 * n * a + n * b and x >= 0 and v[1] >= 0
        )
    if skill == "table_value":
        return (
            x
            == dict(zip((-1, 0, 1, 2), (a, b, n, c)))[-1]
            + dict(zip((-1, 0, 1, 2), (a, b, n, c)))[2]
        )
    if skill == "graph_read":
        peak = max(((-a, 0), (0, b), (n, -c)), key=lambda point: point[1])
        return x == peak[0] and v[1] == peak[1]
    if skill == "piecewise":
        arg = -c if s < 0 else c
        return x == (a * arg + b if arg < 0 else arg * arg - n)
    if skill == "function_domain":
        return x + b == 0 and v[1] - a == 0
    if skill == "linear_formula":
        return v[1] == b and x * c + v[1] == a * c + b
    if skill == "quadratic_forms":
        return all(x * t * t + v[1] * t + v[2] == c * (t - a) ** 2 + b for t in (-1, 0, 1))
    if skill == "quadratic_fit":
        return x * (-a) * b == -c * a * b
    if skill == "quadratic_extrema":
        vals = [(F(t) - a) ** 2 + b for t in (a - c, a, a + n)]
        return x == min(vals) and v[1] == max(vals)
    if skill == "function_translation":
        return x - c == a and v[1] - n == b
    if skill == "inverse":
        return a * b * x == a * b * n
    if skill == "exponential":
        total = a * b
        for _ in range(n):
            total *= c + 1
        return x == total
    if skill == "logarithmic":
        return x / b == a**c and x > 0
    if skill == "sequence_formula":
        return x * (n + c) == a * n + b
    if skill == "sequence_recursive":
        return bool(x + b == (a + b) * 2 ** (c + 1))
    if skill == "sequence_monotonic":
        return x == ((s * a > 0) - (s * a < 0))
    if skill == "sequence_type":
        data = [a + i * b for i in range(4)] if s > 0 else [a * b**i for i in range(4)]
        arithmetic = len({data[i + 1] - data[i] for i in range(3)}) == 1
        geometric = len({F(data[i + 1], data[i]) for i in range(3)}) == 1
        return x == (
            1 if arithmetic and not geometric else -1 if geometric and not arithmetic else 0
        )
    if skill == "arithmetic_sum":
        return x == sum(a + i * s * b for i in range(n))
    if skill == "geometric_sum":
        return bool(x == sum(a * b**i for i in range(n)))
    if skill == "sequence_context":
        return x == sum(a * b + i * c for i in range(n))
    if skill == "cosine":
        return x * x + F(opposite * opposite, hyp * hyp) == 1 and x * s > 0
    if skill == "tangent":
        return x * b == a
    if skill == "trig_special":
        return x * 4 == a * (((c - 1) % 4) + 1)
    if skill == "trig_identity":
        return x > 0 and leg * leg * (1 + x * x) == hyp * hyp
    if skill == "cosine_rule":
        return x + 2 * a * b * F(1, 2) == a * a + b * b and x > 0
    if skill == "sine_rule":
        return x * F(3, 5) == 3 * a * F(4, 5)
    if skill == "trig_triangle_area":
        return 2 * x == a * b * F(1, 2)
    if skill == "chord":
        return x > 0 and (x / 2) ** 2 + (3 * a) ** 2 == (5 * a) ** 2
    if skill == "tangent_segment":
        return x > 0 and x * x + (3 * a) ** 2 == (5 * a) ** 2
    if skill == "triangle_classify":
        difference = (5 * a + (c % 3 - 1)) ** 2 - (3 * a) ** 2 - (4 * a) ** 2
        return x == ((difference > 0) - (difference < 0))
    if skill == "regular_polygon":
        return (a + 1) * (180 - x) == 360
    if skill == "parallelogram":
        return x + a == 180
    if skill == "rhombus":
        return x == 4 * F(a * b, 2)
    if skill == "inscribed_angle":
        return 2 * x == a
    if skill == "sector":
        return x * 360 == 30 * c * a * a
    if skill == "arc":
        return x * 360 == 30 * c * 2 * a
    if skill == "thales":
        return x > 0 and a * x == b * a * c
    if skill == "similarity":
        large_a, large_b = a * (c + 1), b * (c + 1)
        return x == large_a + large_b + large_a + large_b and v[1] == large_a * large_b
    if skill == "triangle_centroid":
        return x == 2 * (3 * a - x) and 0 < x < 3 * a
    if skill == "triangle_incircle":
        return x > 0 and x * (3 * a + 4 * a + 5 * a) == 3 * a * 4 * a
    if skill == "triangle_circumcircle":
        return x > 0 and (2 * x) ** 2 == (3 * a) ** 2 + (4 * a) ** 2
    if skill == "geometry_proof":
        return 2 * x == abs(a * 2 * n) and 2 * v[1] == abs((2 * a - a) * 2 * n)
    if skill == "line_intersection":
        return v[1] == a * x + b and v[1] == -x + (a + 1) * c + b
    if skill == "line_general":
        return a * c + b * n + x == 0
    if skill == "circle_equation":
        return -x / 2 == a and -v[1] / 2 == -b and (x * x + v[1] * v[1]) / 4 - v[2] == n * n
    if skill == "reflection":
        kind = c % 3
        return x == (a if kind == 0 else -a) and v[1] == (b if kind == 1 else -b)
    if skill == "pyramid":
        return 3 * x == a * b * n
    if skill == "cylinder":
        return x == a * a * b and v[1] - 2 * a * a == 2 * a * b
    if skill == "prism_surface":
        return x == sum((a * b, a * b, a * n, a * n, b * n, b * n))
    if skill == "cone_surface":
        slant = (x - 9 * a * a) / (3 * a)
        return slant > 0 and slant * slant == (3 * a) ** 2 + (4 * a) ** 2
    if skill == "sphere_surface":
        return x == 4 * a * a
    if skill == "solid_angle":
        return x > 0 and x * x * ((3 * a) ** 2 + (4 * a) ** 2) == b * b
    if skill == "solid_similarity":
        return x / (a * b) == prod([c + 1] * 3)
    if skill == "space_lines":
        # Coordinates of the actual cube edges; classify against AB, the x axis.
        start, end = [((1, 1, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((1, 1, 0), (1, 1, 1))][c % 3]
        direction = tuple(end[j] - start[j] for j in range(3))
        parallel = direction[1] == 0 and direction[2] == 0
        impossible = any(direction[j] == 0 and start[j] != 0 for j in (1, 2))
        ratios = {F(-start[j], direction[j]) for j in (1, 2) if direction[j] != 0}
        intersects = not impossible and len(ratios) <= 1
        return x == (0 if parallel else 1 if intersects else 2)
    if skill == "product_rule":
        return x == sum(1 for _ in product(range(a), range(b), range(n)))
    if skill == "sum_rule":
        return x == len(list(product(range(a), range(b)))) + len(range(n))
    if skill == "digit_count":
        allowed = [0] + Random(p["seed"]).sample(range(1, 10), 4)
        return x == sum(
            1
            for digits in product(allowed, repeat=3)
            if digits[0] != 0 and digits[2] % 2 == 0 and len(set(digits)) == 3
        )
    if skill == "dice_probability":
        return x * 36 == sum(1 for u, w in product(range(1, 7), repeat=2) if u + w == n + 2)
    if skill == "without_replacement":
        return x * (a + b) * (a + b - 1) == len(
            [(u, w) for u in range(a) for w in range(a) if u != w]
        )
    if skill == "weighted_mean":
        return x * (c + n) == sum([a] * c + [b] * n)
    if skill == "mode":
        data = [a, a + b, a, a + n, a]
        return x in data and all(data.count(x) > data.count(t) for t in set(data) if t != x)
    if skill == "optimize_revenue":
        return 0 <= x <= 2 * a and 2 * b * x == 2 * a * b and v[1] == x * (2 * a * b - b * x)
    raise ValueError("Unknown verification family")
