# Maciej Kwiatkowski

**Python · Uczenie maszynowe · Aplikacje webowe**  
Bydgoszcz · Informatyka stosowana na Politechnice Bydgoskiej

Pracuję jako nauczyciel i trener kajakarstwa. Tworzę oprogramowanie do pracy w szkole i na treningach. W projektach AI sprawdzam, w jakich sytuacjach modele się mylą i co te błędy oznaczają dla użytkownika.

## Dwa projekty z analizy obrazu

### ASL · Rozpoznawanie liter z kamery

Jak zmienia się klasyfikacja, gdy zamiast pikseli użyję cech wyuczonych przez sieć neuronową? Zbudowałem dwa warianty aplikacji na iOS i macOS. W obu Apple Vision wykrywa punkty dłoni, a Random Forest wybiera literę. Praca na pojedynczych klatkach ogranicza rozpoznawanie ruchu w literach J i Z.

[Wariant bazowy · piksele 50 × 50](https://github.com/KwiatoCode/ASL)  ·  [Wariant z CNN · trening i wyniki](https://github.com/KwiatoCode/ASSN-CNN-RandomForest)

### [DermaGuard AI](https://github.com/KwiatoCode/KwiatoCode/tree/main/dermaguard) · Co kosztuje wyższa czułość?

Na 1 494 obrazach testowych model MobileNetV2 osiągnął ROC AUC 0,854. Obniżenie progu zwiększyło liczbę prawidłowo wykrytych przypadków o **7**, ale też liczbę fałszywych alarmów o **100**. W projekcie edukacyjnym pokazuję trening, porównanie progów i aplikację Flask.

## Aplikacje w praktyce

| Projekt | Zastosowanie | Co można sprawdzić |
|---|---|---|
| [Moja świetlica](https://github.com/KwiatoCode/KwiatoCode/tree/main/moja-swietlica) | Wdrożona ewidencja obecności, z której korzystają wychowawcy świetlicy w mojej szkole | Uproszczone demo offline na fikcyjnych danych |
| [AgentAI Korepetycje](https://github.com/KwiatoCode/KwiatoCode/tree/main/agentai) | Przygotowanie zadań na korepetycje z matematyki i weryfikacja odpowiedzi | Next.js, FastAPI, PostgreSQL, testy |
| [Athlete Progress](https://github.com/KwiatoCode/KwiatoCode/tree/main/athlete-progress) | Analiza wyników prób sportowych i raporty dla zawodników | React, TypeScript, IndexedDB, 63 testy jednostkowe |
| FluentAI | Osobisty plan nauki angielskiego i powtórki słownictwa | Prywatna aplikacja PWA z algorytmem FSRS |

## Praca inżynierska

[HoneypotML](https://github.com/KwiatoCode/KwiatoCode/tree/main/honeypotml) — przetwarzanie żądań HTTP do klasyfikacji. Publiczny moduł analityczny pozwala sprawdzić maskowanie wybranych pól i działanie klasyfikatora na syntetycznych przykładach.

Kod rozwijam z pomocą narzędzi AI. W katalogach opisuję zakres testów i ograniczenia poszczególnych wersji.
