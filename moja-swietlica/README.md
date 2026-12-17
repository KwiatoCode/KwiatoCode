# Moja świetlica

**Status — wdrożona i używana w świetlicy szkolnej.** Zaprojektowałem, stworzyłem i wdrożyłem aplikację webową PWA. Korzystam z niej jako wychowawca podczas dyżurów.

## Uruchomienie demonstracji

Pobierz [index.html](index.html) za pomocą przycisku **Download raw file** i otwórz lokalnie w przeglądarce. Demo jest osobną, uproszczoną implementacją najważniejszego przebiegu pracy w szkole. Nie wymaga serwera ani konta. Nie zawiera danych uczniów.

Po otwarciu widoczny jest uczeń B. Zarejestruj wejście C i wyjście B. Na liście obecnych powinien zostać tylko C. Pobierz CSV lub skorzystaj z drukowania do PDF. Zegar symuluje upływ pięciu minut na wpis. Odświeżenie karty przywraca stan początkowy. Pełny harmonogram i trwała historia są funkcjami szkolnej wersji aplikacji.

## Problem

W trakcie dyżuru uczniowie przychodzą po lekcjach, wychodzą na zajęcia i wracają o różnych porach. Potrzebuję szybko sprawdzić, kto jest w sali, a po zakończeniu dyżuru odtworzyć przebieg dnia.

## Jak korzystam z aplikacji

1. Wyszukuję ucznia na liście lub filtruję widok według klasy. Zmiana statusu zapisuje godzinę wejścia.
2. Podczas dyżuru sprawdzam listę obecnych, harmonogram zajęć i uwagi na dany dzień.
3. Przy wyjściu zmieniam status ucznia. Godzina trafia do historii, z której przygotowuję zestawienia obecności.

Aplikacja obsługuje pracę offline i eksport raportów do PDF oraz CSV. Zapis danych lokalnie pozwala korzystać z ewidencji podczas przerwy w dostępie do sieci.

## Przykład prezentacji na fikcyjnych danych

| Godzina | Zdarzenie | Co widzę na ekranie |
|---|---|---|
| 12:10 | Uczeń A przychodzi po lekcjach | Uczeń A jest na liście obecnych |
| 12:15 | Uczeń B dołącza do grupy | Na liście widzę A i B |
| 12:20 | Uczeń A wychodzi | Na liście zostaje B, a w historii A widzę czas wejścia i wyjścia |

Ten katalog dokumentuje wdrożenie. Kod wersji szkolnej, baza uczniów, kopie zapasowe i raporty z dyżurów pozostają poza repozytorium.

[Wróć do portfolio](../)
