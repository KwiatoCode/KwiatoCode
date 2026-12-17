# DermaGuard AI · klasyfikacja obrazów HAM10000

Edukacyjny eksperyment klasyfikacji binarnej. Nie służy do diagnozy. Model MobileNetV2 wykorzystuje ważenie klas i grupowanie po lesion_id, kiedy identyfikator jest dostępny. ROC AUC na 1494 obrazach wyniosło 0,854.

| Próg | TP | FN | FP | TN | Czułość | Precyzja | F2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0,5 | 155 | 32 | 380 | 927 | 82,9% | 29,0% | 0,604 |
| 0,4046 | 162 | 25 | 480 | 827 | 86,6% | 25,2% | 0,583 |

Próg wybrany na walidacji zwiększył czułość na teście, ale obniżył F2. To przykład różnicy między optymalizacją na walidacji a oceną na osobnym zbiorze. [Wyniki źródłowe](outputs/reports/test_metrics_improved.json)

## Uruchomienie lokalne

W osobnym środowisku wykonaj `pip install -r requirements.txt`. W katalogu data umieść HAM10000_metadata.csv oraz foldery HAM10000_images_part_1 i HAM10000_images_part_2. Uruchom `python src/train_improved_model.py`, następnie `python app/app.py`. Aplikacja potrzebuje wygenerowanego modelu i progu. Wersja demonstracyjna uruchamia Flask tylko na 127.0.0.1 z wyłączonym trybem debugowania. Używaj lokalnie na danych demonstracyjnych. Pominięto obrazy, przesłane pliki i wagi.


## Przebieg eksperymentu

1. [Trening](src/train_improved_model.py) przygotowuje podział, oblicza wagi klas i zapisuje najlepszy model do outputs/models/best_mobilenetv2_melanoma_improved.keras. Plik best_threshold.json zawiera próg wyznaczony na walidacji.
2. [Wykresy](src/generate_project_plots.py) korzystają z metadanych i zapisanych raportów. Po treningu uruchom `python src/generate_project_plots.py`. Plik src/mile.py przedstawia wcześniejszy wariant eksperymentu.
3. [Aplikacja Flask](app/app.py) przyjmuje pliki JPEG. Otwórz http://127.0.0.1:5000 po rozpoczęciu serwowania aplikacji. Pliki trafiają do app/static/uploads, dlatego używaj tylko obrazów demonstracyjnych.

Wyniki są zapisem wcześniejszego treningu. W przeprowadzonej kontroli sprawdzono składnię Pythona i plik z metrykami, bez powtarzania treningu. Podział grupowy po zmianie skórnej nie gwarantuje rozłączności pacjentów.
