# HoneypotML · analiza HTTP offline

Publiczny fragment pracy inżynierskiej. Zawiera przygotowanie cech, warianty klasyfikatorów i analizę lokalnych rekordów. Nie zawiera infrastruktury serwera, symulatorów, zebranych logów ani wytrenowanych artefaktów.

## Uruchomienie

W osobnym środowisku Python wykonaj z katalogu honeypotml

```sh
python -m pip install numpy "scikit-learn>=1.3" joblib
python demo.py
```

[Demo](demo.py) sprawdza zamaskowanie syntetycznego tokena, dopasowuje regresję logistyczną na czterech przykładowych ścieżkach i klasyfikuje dwa rekordy. Test zakończył się wynikiem `[0, 1]`. To test działania kodu. Nie mierzy skuteczności wykrywania ataków.

## Moduły

- [Adapter](honeypotml/mlbridge/http_adapter.py) sprawdza format zdarzenia. [Parser CSIC](honeypotml/httpmodel/csic.py) sprowadza dane do wspólnego formatu.
- [Przetwarzanie](honeypotml/httpmodel/preprocessing.py) ogranicza rozmiary pól i maskuje wybrane parametry. Nie gwarantuje anonimizacji dowolnego tekstu.
- [Modelowanie](honeypotml/httpmodel/modeling.py) obejmuje haszowanie n-gramów znakowych, TF-IDF, regresję logistyczną, liniowy SVM, Extra Trees i klasyfikator większościowy.
- [Wnioskowanie](honeypotml/httpmodel/inference.py) wymaga własnego zaufanego modelu zgodnego z wersją kodu. Opcje można sprawdzić przez `python -m honeypotml.httpmodel.inference --help`. Nie wczytuj obcych plików joblib.
