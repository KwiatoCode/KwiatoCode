# Athlete Progress 1.1.0

Aplikacja PWA do rejestrowania wyników sportowych, porównywania prób i przygotowywania raportów A4. Dane pozostają w IndexedDB w profilu przeglądarki. Opcjonalny mechanizm kopii wykorzystuje Supabase.

## Uruchomienie

Zainstaluj Node.js 22 z npm oraz Python 3. Z katalogu athlete-progress uruchom kolejno

```sh
npm ci
npm run build
npm test
npm start
```

Otwórz http://127.0.0.1:8000 w oddzielnym profilu testowym. Dodaj fikcyjnego zawodnika, zapisz dwie próby z różnymi datami i przejdź do raportu. Sprawdź podgląd wydruku A4. Przed usunięciem danych przeglądarki wykonaj eksport. Dane są przypisane do konkretnego pochodzenia strony.

## Kod

- [Logika](src/logic.ts) — interpretacja czasu, punktacja, historia i walidacja importu.
- [Magazyn](src/storage.ts) — zapis lokalny i odtwarzanie stanu.
- [Interfejs](src/app.tsx) i [raport](src/report.tsx) — React i TypeScript.
- [Budowanie wydania](scripts/release.cjs) — kompilacja korzysta z arkuszy CSS w dist. Skrypt przygotowuje biblioteki i wersję zasobów dla trybu offline.
- [Kopie](backend/supabase.sql) — opcjonalny schemat z izolacją rekordów użytkowników. Do uruchomienia lokalnego konto nie jest wymagane.

## Testy

W kopii roboczej z lokalnymi zależnościami kompilacja i 63 testy jednostkowe przeszły poprawnie. Pełny zestaw w [tests](tests/) obejmuje także testy przeglądarkowe. Dla tej ścieżki zainstaluj Python Playwright, wymagane przeglądarki i uruchom `npm run verify`. To osobny etap od testów jednostkowych.
