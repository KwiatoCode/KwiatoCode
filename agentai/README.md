# AgentAI Korepetycje

Przygotowuję materiały do korepetycji z matematyki. Generator składa zestawy zadań z 13 działów. Walidator sprawdza poprawność matematyczną, a nauczyciel decyduje o zatwierdzeniu materiału. Opcjonalny moduł AI w sesji ucznia wybiera podpowiedzi ze sprawdzonych wskazówek. Wersja lokalna domyślnie wyłącza płatne wywołania.

## Pierwsze uruchomienie na pustej bazie

Wymagane są Python 3, Docker z Compose v2 i dostęp do rejestrów pakietów. Przejdź do katalogu agentai. Skrypt inicjalizacji tworzy dwa losowe sekrety lokalne i kopiuje przykładowe ustawienia. Nie nadpisuje istniejących plików.

```sh
python init_local.py
docker compose build
docker compose up -d --wait postgres
docker compose run --rm --no-deps api python -m tools.migrate
docker compose up -d --wait
docker compose ps
```

Otwórz http://127.0.0.1:3000/generator i wybierz temat. Wygeneruj zestaw, sprawdź rozwiązanie i zatwierdź materiał przed użyciem. Aplikacja działa w trybie jednego lokalnego nauczyciela. Nie wystawiaj portów na zewnątrz. Do prób użyj fikcyjnych profili.

- Panel korzysta z portu 3000, API z 8000. Baza PostgreSQL 17 działa w sieci Compose. Do trwałego zapisu służy nazwany wolumen. Przed aktualizacją sprawdź kopię bazy.
- Diagnostyka przez `docker compose logs --tail 60 api web`. Jeśli API nie widzi schematu, sprawdź wynik kroku migracji. Przy zajętym porcie zatrzymaj poprzednią instancję.
- Zatrzymaj poleceniem `docker compose down`. Zachowaj katalog .agentai i wolumen bazy. Nie dodawaj ich do Git.

## Architektura

| Warstwa | Kod | Rola |
|---|---|---|
| Interfejs | [Next.js i TypeScript](apps/web/src/app/) | Generator, materiały, plan pracy, sesje i raporty |
| Backend | [FastAPI](apps/api/app/) | Reguły, dostęp, zapis i ocena |
| Matematyka | [Generowanie](apps/api/app/generation/) · [Walidacja](apps/api/app/validation/) | Budowa zadań i niezależne sprawdzenie |
| AI | [Polityka i transport](apps/api/app/ai_live/) · [Szablony](config/) | Kontrola konfiguracji i limitów |
| Dane | [Migracje](apps/api/migrations/) · [Modele](apps/api/app/db/) | Alembic, SQLAlchemy, PostgreSQL |
| PDF | [Renderer](apps/web/pdf/) | Oddzielne materiały ucznia i nauczyciela |

Repozytorium zawiera kod aplikacji, migracje, przykładowe ustawienia oraz testy. Osobne wdrożenia, prywatne dane, archiwalne dokumenty z zajęć i zewnętrzne arkusze egzaminacyjne nie są dołączone. Funkcje korzystające z tych arkuszy wymagają osobnego importu danych.

## Testy i ograniczenia

- Frontend w apps/web wymaga Node 22. Uruchom `npm ci`, `npm install --prefix pdf` i `node --test --test-concurrency=1 tests/*.test.mjs`. W sprawdzonej kopii z lokalnymi zależnościami przeszło 568 testów.
- API w apps/api wymaga Pythona 3.13. W świeżym środowisku wykonaj `python -m pip install -r requirements-dev.txt` i `python -m pytest`. W lokalnym środowisku kontrolnym brakowało Alembic, dlatego nie potwierdzono testów API ani pełnego startu Compose.
- Kontener uruchamia testy w trakcie budowania. Pierwsze pobranie zależności i przeglądarki dla PDF może zająć kilka minut. Działanie integracji AI wymaga odrębnej konfiguracji. Nie umieszczaj kluczy w kodzie.
