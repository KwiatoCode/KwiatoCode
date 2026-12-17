# Maciej Kwiatkowski

**Python · Machine learning · Aplikacje webowe**  
Bydgoszcz · Informatyka stosowana na Politechnice Bydgoskiej

Pracuję jako nauczyciel i trener kajakarstwa. Tworzę narzędzia, z których korzystam na dyżurach w świetlicy i podczas testów sportowych. W projektach AI sprawdzam, w jakich sytuacjach model się myli i które decyzje warto zostawić człowiekowi.

## Wdrożenie w szkole

**Moja świetlica** to aplikacja PWA, którą zaprojektowałem, wdrożyłem i z której korzystam podczas dyżurów. Gdy uczeń wychodzi na zajęcia, zmieniam jego status. Aplikacja zapisuje godzinę, aktualizuje listę osób w sali i pozwala później odtworzyć przebieg dnia. Działa offline i obsługuje raporty PDF oraz CSV.

## Rozpoznawanie liter ASL

Dwa warianty aplikacji na iOS i macOS przetwarzają obraz z kamery za pomocą Apple Vision. [Wariant bazowy](https://github.com/KwiatoCode/ASL) klasyfikuje piksele obrazu dłoni, a [wariant z CNN](https://github.com/KwiatoCode/ASSN-CNN-RandomForest) wykorzystuje cechy wyuczone przez sieć neuronową. Oba warianty klasyfikują pojedyncze klatki, co ogranicza rozpoznawanie ruchu w literach J i Z.
