import os
import uuid
import json
import numpy as np
import cv2

from PIL import Image
from flask import Flask, render_template, request
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input


# ============================================================
# KONFIGURACJA APLIKACJI
# ============================================================

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "outputs",
    "models",
    "best_mobilenetv2_melanoma_improved.keras"
)

THRESHOLD_PATH = os.path.join(
    BASE_DIR,
    "outputs",
    "models",
    "best_threshold.json"
)

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "app",
    "static",
    "uploads"
)

IMG_SIZE = (224, 224)

# Model był trenowany na obrazach JPG ze zbioru HAM10000,
# dlatego aplikacja przyjmuje wyłącznie JPG/JPEG.
ALLOWED_EXTENSIONS = {"jpg", "jpeg"}

MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ============================================================
# WCZYTANIE MODELU I PROGU DECYZYJNEGO
# ============================================================

model = load_model(MODEL_PATH)

if os.path.exists(THRESHOLD_PATH):
    with open(THRESHOLD_PATH, "r", encoding="utf-8") as f:
        threshold_data = json.load(f)
        BEST_THRESHOLD = float(threshold_data.get("threshold", 0.5))
else:
    BEST_THRESHOLD = 0.5


# ============================================================
# FUNKCJE POMOCNICZE
# ============================================================

def allowed_file(filename):
    """
    Sprawdza rozszerzenie pliku.

    Aplikacja akceptuje wyłącznie pliki JPG/JPEG, ponieważ model był trenowany
    na obrazach w formacie JPG ze zbioru HAM10000.
    """
    if "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[-1].lower()
    return extension in ALLOWED_EXTENSIONS


def validate_image_file(image_path):
    """
    Sprawdza, czy przesłany plik faktycznie jest obrazem JPEG.

    Samo rozszerzenie pliku nie wystarczy, ponieważ użytkownik mógłby zmienić
    nazwę pliku PNG/WEBP/HEIC na .jpg. Dlatego sprawdzamy realny format obrazu.
    """
    try:
        with Image.open(image_path) as image:
            image.verify()

        with Image.open(image_path) as image:
            image_format = image.format

        return image_format == "JPEG"

    except Exception:
        return False


def remove_exif_and_normalize(image_path):
    """
    Usuwa metadane EXIF i zapisuje obraz ponownie jako JPEG RGB.

    Dzięki temu aplikacja nie przechowuje np. lokalizacji GPS ze zdjęcia.
    """
    image = Image.open(image_path).convert("RGB")
    image.save(image_path, format="JPEG", quality=95)


def check_image_quality(image_path):
    """
    Ocena jakości zdjęcia:
    - bardzo słabe zdjęcia są odrzucane,
    - zdjęcia lekko gorszej jakości dostają ostrzeżenie, ale mogą być analizowane,
    - dobre zdjęcia są analizowane normalnie.

    Uwaga:
    Metoda Laplaciana może zaniżać ostrość dla obrazów dermatoskopowych,
    dlatego próg blokujący nie powinien być zbyt wysoki.
    """
    image = cv2.imread(image_path)

    if image is None:
        return {
            "accepted": False,
            "warning": False,
            "reason": "Nie udało się odczytać obrazu.",
            "sharpness": 0.0,
            "brightness": 0.0,
            "contrast": 0.0
        }

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))

    reject_sharpness = 25.0
    warning_sharpness = 60.0

    min_brightness = 30.0
    max_brightness = 245.0
    min_contrast = 8.0

    if sharpness < reject_sharpness:
        return {
            "accepted": False,
            "warning": False,
            "reason": (
                "Zdjęcie jest bardzo rozmazane. Analiza mogłaby być niewiarygodna. "
                "System spróbuje automatycznie poprawić jakość obrazu."
            ),
            "sharpness": sharpness,
            "brightness": brightness,
            "contrast": contrast
        }

    if brightness < min_brightness:
        return {
            "accepted": False,
            "warning": False,
            "reason": (
                "Zdjęcie jest zbyt ciemne. Analiza mogłaby być niewiarygodna. "
                "System spróbuje automatycznie poprawić jakość obrazu."
            ),
            "sharpness": sharpness,
            "brightness": brightness,
            "contrast": contrast
        }

    if brightness > max_brightness:
        return {
            "accepted": False,
            "warning": False,
            "reason": (
                "Zdjęcie jest zbyt jasne lub prześwietlone. Analiza mogłaby być niewiarygodna. "
                "System spróbuje automatycznie poprawić jakość obrazu."
            ),
            "sharpness": sharpness,
            "brightness": brightness,
            "contrast": contrast
        }

    if contrast < min_contrast:
        return {
            "accepted": False,
            "warning": False,
            "reason": (
                "Zdjęcie ma zbyt niski kontrast. Zmiana skórna może być słabo widoczna. "
                "System spróbuje automatycznie poprawić jakość obrazu."
            ),
            "sharpness": sharpness,
            "brightness": brightness,
            "contrast": contrast
        }

    if sharpness < warning_sharpness:
        return {
            "accepted": True,
            "warning": True,
            "reason": (
                "Zdjęcie ma lekko obniżoną ostrość, ale zostanie przeanalizowane. "
                "Wynik należy interpretować ostrożnie."
            ),
            "sharpness": sharpness,
            "brightness": brightness,
            "contrast": contrast
        }

    return {
        "accepted": True,
        "warning": False,
        "reason": "Zdjęcie spełnia podstawowe wymagania jakościowe.",
        "sharpness": sharpness,
        "brightness": brightness,
        "contrast": contrast
    }


def enhance_image_quality(image_path):
    """
    Automatyczna poprawa technicznej jakości obrazu.

    Etapy:
    1. lekkie odszumianie,
    2. poprawa kontrastu lokalnego przez CLAHE,
    3. delikatne wyostrzenie metodą unsharp mask.

    Funkcja nie zastępuje dobrego zdjęcia.
    Jej zadaniem jest pomóc przy zdjęciach lekko gorszej jakości.
    """
    image = cv2.imread(image_path)

    if image is None:
        return image_path, False

    # 1. Lekkie odszumianie
    denoised = cv2.fastNlMeansDenoisingColored(
        image,
        None,
        h=5,
        hColor=5,
        templateWindowSize=7,
        searchWindowSize=21
    )

    # 2. Poprawa kontrastu w przestrzeni LAB
    lab = cv2.cvtColor(denoised, cv2.COLOR_BGR2LAB)
    l_channel, a_channel, b_channel = cv2.split(lab)

    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced_l = clahe.apply(l_channel)
    enhanced_lab = cv2.merge((enhanced_l, a_channel, b_channel))
    enhanced_bgr = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

    # 3. Delikatne wyostrzenie — unsharp mask
    blurred = cv2.GaussianBlur(enhanced_bgr, (0, 0), sigmaX=1.2)

    sharpened = cv2.addWeighted(
        enhanced_bgr,
        1.35,
        blurred,
        -0.35,
        0
    )

    sharpened = np.clip(sharpened, 0, 255).astype(np.uint8)

    base, _ = os.path.splitext(image_path)
    enhanced_path = f"{base}_enhanced.jpg"

    cv2.imwrite(enhanced_path, sharpened)

    return enhanced_path, True


def preprocess_image(image_path):
    """
    Preprocessing zgodny z MobileNetV2.

    MobileNetV2 z wagami ImageNet oczekuje preprocess_input,
    czyli skalowania zgodnego z architekturą modelu.
    """
    image = Image.open(image_path).convert("RGB")
    image = image.resize(IMG_SIZE)

    image_array = np.array(image, dtype=np.float32)
    image_array = preprocess_input(image_array)
    image_array = np.expand_dims(image_array, axis=0)

    return image_array


def predict_with_tta(model, image_array):
    """
    Test-Time Augmentation.
    Model wykonuje predykcję dla kilku wariantów obrazu,
    a wynik jest uśredniany.
    """
    predictions = []

    # Obraz oryginalny
    predictions.append(float(model.predict(image_array, verbose=0)[0][0]))

    # Odbicie poziome
    flipped_lr = image_array[:, :, ::-1, :]
    predictions.append(float(model.predict(flipped_lr, verbose=0)[0][0]))

    # Odbicie pionowe
    flipped_ud = image_array[:, ::-1, :, :]
    predictions.append(float(model.predict(flipped_ud, verbose=0)[0][0]))

    return float(np.mean(predictions))


def interpret_prediction(probability):
    """
    Bezpieczna interpretacja wyniku.

    probability = surowy wynik modelu dla klasy czerniaka.
    BEST_THRESHOLD = próg decyzyjny dobrany na walidacji.

    Nie komunikujemy diagnozy, tylko poziom ryzyka.
    """

    exceeds_threshold = probability >= BEST_THRESHOLD

    if probability < 0.30:
        label = "Niski poziom ryzyka"
        risk_class = "low"
        description = (
            "Model wskazuje niski poziom ryzyka na podstawie przesłanego zdjęcia. "
            "Nie oznacza to jednak całkowitego wykluczenia choroby. Obserwuj zmianę "
            "i skonsultuj się z dermatologiem, jeżeli zauważysz zmianę koloru, kształtu, "
            "wielkości, krwawienie, swędzenie albo ból."
        )
        recommendation = (
            "Zalecenie: obserwuj zmianę i wykonaj zdjęcie kontrolne za kilka tygodni. "
            "Jeżeli zmiana się powiększa lub wygląda inaczej niż pozostałe znamiona, "
            "umów konsultację dermatologiczną."
        )

    elif probability < 0.60:
        label = "Podwyższony poziom ryzyka"
        risk_class = "medium"

        if exceeds_threshold:
            description = (
                "Model wskazuje podwyższony poziom ryzyka. Wynik przekracza próg ostrzegawczy "
                "dobrany podczas walidacji modelu. To nie jest diagnoza, ale zmiana powinna "
                "zostać skonsultowana z dermatologiem."
            )
        else:
            description = (
                "Model wskazuje umiarkowany poziom ryzyka, ale wynik nie przekracza progu "
                "ostrzegawczego. Warto obserwować zmianę i wykonać ponowną kontrolę."
            )

        recommendation = (
            "Zalecenie: skonsultuj zmianę z dermatologiem, szczególnie jeżeli jest nowa, "
            "powiększa się, zmienia kolor, ma nieregularny kształt albo różni się od innych znamion."
        )

    else:
        label = "Wysoki poziom ryzyka"
        risk_class = "high"
        description = (
            "Model wskazuje wysoki poziom ryzyka. To nie oznacza automatycznie rozpoznania "
            "czerniaka, ale wymaga pilnej konsultacji dermatologicznej."
        )
        recommendation = (
            "Zalecenie: umów pilną konsultację dermatologiczną. Nie odkładaj wizyty, "
            "zwłaszcza jeżeli zmiana szybko rośnie, krwawi, boli, swędzi albo zmienia kolor."
        )

    return label, risk_class, description, recommendation


# ============================================================
# ROUTING
# ============================================================

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    image_url = None
    enhanced_image_url = None
    quality = None
    original_quality = None
    enhancement_used = False

    if request.method == "POST":
        file = request.files.get("image")

        if not file or not file.filename:
            result = {
                "error": "Nie wybrano pliku ze zdjęciem."
            }
            return render_template(
                "index.html",
                result=result,
                image_url=image_url,
                enhanced_image_url=enhanced_image_url,
                quality=quality,
                original_quality=original_quality,
                threshold=BEST_THRESHOLD
            )

        if not allowed_file(file.filename):
            result = {
                "error": (
                    "Dozwolone są wyłącznie pliki JPG/JPEG. "
                    "Model był trenowany na obrazach w formacie JPG, dlatego inne formaty "
                    "takie jak PNG, WEBP, HEIC lub BMP nie są przyjmowane."
                )
            }
            return render_template(
                "index.html",
                result=result,
                image_url=image_url,
                enhanced_image_url=enhanced_image_url,
                quality=quality,
                original_quality=original_quality,
                threshold=BEST_THRESHOLD
            )

        extension = file.filename.rsplit(".", 1)[-1].lower()
        filename = f"{uuid.uuid4()}.{extension}"
        image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

        file.save(image_path)

        if not validate_image_file(image_path):
            if os.path.exists(image_path):
                os.remove(image_path)

            result = {
                "error": (
                    "Przesłany plik nie jest prawidłowym obrazem JPEG. "
                    "Upewnij się, że zdjęcie jest zapisane jako .jpg lub .jpeg. "
                    "Sama zmiana nazwy pliku nie wystarczy — aplikacja sprawdza rzeczywisty format obrazu."
                )
            }
            return render_template(
                "index.html",
                result=result,
                image_url=image_url,
                enhanced_image_url=enhanced_image_url,
                quality=quality,
                original_quality=original_quality,
                threshold=BEST_THRESHOLD
            )

        remove_exif_and_normalize(image_path)

        image_url = f"/static/uploads/{filename}"

        quality = check_image_quality(image_path)
        original_quality = quality

        image_for_model_path = image_path

        # Jeżeli zdjęcie jest odrzucone, próbujemy poprawić techniczną jakość obrazu.
        if not quality["accepted"]:
            enhanced_path, enhanced_ok = enhance_image_quality(image_path)

            if enhanced_ok:
                enhanced_quality = check_image_quality(enhanced_path)

                if enhanced_quality["accepted"]:
                    image_for_model_path = enhanced_path
                    quality = enhanced_quality
                    enhancement_used = True

                    enhanced_filename = os.path.basename(enhanced_path)
                    enhanced_image_url = f"/static/uploads/{enhanced_filename}"

                else:
                    result = {
                        "error": (
                            original_quality["reason"] +
                            " Próbowano automatycznie poprawić jakość zdjęcia, "
                            "ale obraz nadal nie spełnia minimalnych wymagań."
                        )
                    }
                    return render_template(
                        "index.html",
                        result=result,
                        image_url=image_url,
                        enhanced_image_url=enhanced_image_url,
                        quality=quality,
                        original_quality=original_quality,
                        threshold=BEST_THRESHOLD
                    )
            else:
                result = {
                    "error": quality["reason"]
                }
                return render_template(
                    "index.html",
                    result=result,
                    image_url=image_url,
                    enhanced_image_url=enhanced_image_url,
                    quality=quality,
                    original_quality=original_quality,
                    threshold=BEST_THRESHOLD
                )

        # Jeżeli zdjęcie jest zaakceptowane, ale ma ostrzeżenie jakościowe,
        # również można zastosować poprawę techniczną.
        elif quality.get("warning", False):
            enhanced_path, enhanced_ok = enhance_image_quality(image_path)

            if enhanced_ok:
                enhanced_quality = check_image_quality(enhanced_path)

                # Używamy poprawionego obrazu tylko wtedy, gdy poprawa realnie zwiększa ostrość.
                if enhanced_quality["sharpness"] > quality["sharpness"]:
                    image_for_model_path = enhanced_path
                    quality = enhanced_quality
                    enhancement_used = True

                    enhanced_filename = os.path.basename(enhanced_path)
                    enhanced_image_url = f"/static/uploads/{enhanced_filename}"

        image_array = preprocess_image(image_for_model_path)

        probability = predict_with_tta(model, image_array)

        label, risk_class, description, recommendation = interpret_prediction(probability)

        result = {
            "probability": round(probability * 100, 2),
            "label": label,
            "risk_class": risk_class,
            "description": description,
            "recommendation": recommendation,
            "enhancement_used": enhancement_used
        }

    return render_template(
        "index.html",
        result=result,
        image_url=image_url,
        enhanced_image_url=enhanced_image_url,
        quality=quality,
        original_quality=original_quality,
        threshold=BEST_THRESHOLD
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", debug=False)