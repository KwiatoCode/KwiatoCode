import os
import json
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")  # Ważne na Windowsie — zapisuje wykresy bez otwierania okna

import matplotlib.pyplot as plt

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False


# ============================================================
# KONFIGURACJA ŚCIEŻEK
# ============================================================

METADATA_PATH = "data/HAM10000_metadata.csv"

TRAINING_LOG_PATH = "outputs/reports/training_log_improved.csv"
METRICS_PATH = "outputs/reports/test_metrics_improved.json"

PLOTS_DIR = "outputs/plots_presentation"

os.makedirs(PLOTS_DIR, exist_ok=True)



def save_plot(filename):
    """
    Bezpieczny zapis wykresu bez tight_layout(),
    bo na Windowsie tight_layout() potrafi długo mielić fonty.
    """
    path = os.path.join(PLOTS_DIR, filename)

    try:
        plt.subplots_adjust(
            left=0.12,
            right=0.95,
            top=0.88,
            bottom=0.22
        )
    except Exception:
        pass

    plt.savefig(path, dpi=200)
    plt.close()
    print(f"Zapisano: {path}")


def add_bar_labels(values, offset=0.01, fmt="{:.2f}"):
    """
    Dodaje wartości nad słupkami.
    """
    max_value = max(values) if len(values) > 0 else 1

    for i, value in enumerate(values):
        plt.text(
            i,
            value + max_value * offset,
            fmt.format(value),
            ha="center",
            va="bottom",
            fontsize=9
        )


def plot_confusion_matrix(cm, title, filename):
    """
    Rysuje macierz pomyłek.
    """
    cm = np.array(cm)

    plt.figure(figsize=(6, 5))
    plt.imshow(cm)

    plt.title(title)
    plt.xlabel("Predykcja modelu")
    plt.ylabel("Rzeczywista klasa")

    plt.xticks([0, 1], ["nie-mel", "mel"])
    plt.yticks([0, 1], ["nie-mel", "mel"])

    for i in range(2):
        for j in range(2):
            plt.text(
                j,
                i,
                str(cm[i, j]),
                ha="center",
                va="center",
                fontsize=14,
                fontweight="bold"
            )

    plt.colorbar(label="Liczba przypadków")
    save_plot(filename)


def load_metrics():
    """
    Wczytuje metryki zapisane po treningu.
    """
    if not os.path.exists(METRICS_PATH):
        print(f"Brak pliku: {METRICS_PATH}")
        return None

    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)



def generate_class_distribution_plots():
    if not os.path.exists(METADATA_PATH):
        print(f"Brak pliku: {METADATA_PATH}")
        return

    df = pd.read_csv(METADATA_PATH)



    original_counts = df["dx"].value_counts()

    plt.figure(figsize=(10, 6))
    plt.bar(original_counts.index, original_counts.values)
    plt.title("Rozkład oryginalnych klas w zbiorze HAM10000")
    plt.xlabel("Klasa zmiany skórnej")
    plt.ylabel("Liczba obrazów")
    plt.grid(axis="y", alpha=0.3)

    for i, value in enumerate(original_counts.values):
        plt.text(
            i,
            value + max(original_counts.values) * 0.01,
            str(value),
            ha="center",
            va="bottom",
            fontsize=9
        )

    plt.xticks(rotation=25)
    save_plot("01_rozklad_klas_oryginalnych.png")



    df["target"] = df["dx"].apply(lambda x: 1 if x == "mel" else 0)
    binary_counts = df["target"].value_counts().sort_index()

    labels = ["Brak czerniaka", "Czerniak"]
    values = [
        int(binary_counts.get(0, 0)),
        int(binary_counts.get(1, 0))
    ]

    plt.figure(figsize=(7, 5))
    plt.bar(labels, values)
    plt.title("Rozkład klas po mapowaniu do problemu binarnego")
    plt.ylabel("Liczba obrazów")
    plt.grid(axis="y", alpha=0.3)

    total = sum(values)

    for i, value in enumerate(values):
        percentage = value / total * 100
        plt.text(
            i,
            value + max(values) * 0.01,
            f"{value}\n({percentage:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=10
        )

    save_plot("02_rozklad_klas_binarnych.png")


    percentages = [value / total * 100 for value in values]

    plt.figure(figsize=(7, 5))
    plt.bar(labels, percentages)
    plt.title("Procentowy udział klas w zbiorze")
    plt.ylabel("Udział procentowy [%]")
    plt.ylim(0, 100)
    plt.grid(axis="y", alpha=0.3)

    for i, value in enumerate(percentages):
        plt.text(
            i,
            value + 1,
            f"{value:.1f}%",
            ha="center",
            va="bottom",
            fontsize=11
        )

    save_plot("03_udzial_procentowy_klas.png")



def generate_training_history_plots():
    if not os.path.exists(TRAINING_LOG_PATH):
        print(f"Brak pliku: {TRAINING_LOG_PATH}")
        return

    history = pd.read_csv(TRAINING_LOG_PATH)

    print("\nKolumny w logu treningu:")
    print(history.columns.tolist())

    epochs = np.arange(1, len(history) + 1)


    if "accuracy" in history.columns and "val_accuracy" in history.columns:
        plt.figure(figsize=(9, 5))
        plt.plot(epochs, history["accuracy"], marker="o", label="Train accuracy")
        plt.plot(epochs, history["val_accuracy"], marker="o", label="Validation accuracy")
        plt.title("Dokładność modelu w kolejnych epokach")
        plt.xlabel("Epoka")
        plt.ylabel("Accuracy")
        plt.legend()
        plt.grid(True, alpha=0.3)
        save_plot("04_trening_accuracy.png")



    if "loss" in history.columns and "val_loss" in history.columns:
        plt.figure(figsize=(9, 5))
        plt.plot(epochs, history["loss"], marker="o", label="Train loss")
        plt.plot(epochs, history["val_loss"], marker="o", label="Validation loss")
        plt.title("Funkcja straty w kolejnych epokach")
        plt.xlabel("Epoka")
        plt.ylabel("Loss")
        plt.legend()
        plt.grid(True, alpha=0.3)
        save_plot("05_trening_loss.png")



    if "auc" in history.columns and "val_auc" in history.columns:
        plt.figure(figsize=(9, 5))
        plt.plot(epochs, history["auc"], marker="o", label="Train AUC")
        plt.plot(epochs, history["val_auc"], marker="o", label="Validation AUC")
        plt.title("AUC modelu w kolejnych epokach")
        plt.xlabel("Epoka")
        plt.ylabel("AUC")
        plt.legend()
        plt.grid(True, alpha=0.3)
        save_plot("06_trening_auc.png")



    if "precision" in history.columns and "val_precision" in history.columns:
        plt.figure(figsize=(9, 5))
        plt.plot(epochs, history["precision"], marker="o", label="Train precision")
        plt.plot(epochs, history["val_precision"], marker="o", label="Validation precision")
        plt.title("Precision modelu w kolejnych epokach")
        plt.xlabel("Epoka")
        plt.ylabel("Precision")
        plt.legend()
        plt.grid(True, alpha=0.3)
        save_plot("07_trening_precision.png")


    if "recall" in history.columns and "val_recall" in history.columns:
        plt.figure(figsize=(9, 5))
        plt.plot(epochs, history["recall"], marker="o", label="Train recall")
        plt.plot(epochs, history["val_recall"], marker="o", label="Validation recall")
        plt.title("Recall modelu w kolejnych epokach")
        plt.xlabel("Epoka")
        plt.ylabel("Recall")
        plt.legend()
        plt.grid(True, alpha=0.3)
        save_plot("08_trening_recall.png")




def generate_metrics_plots():
    metrics_data = load_metrics()

    if metrics_data is None:
        return

    default_metrics = metrics_data["default_threshold_0_5"]
    optimized_metrics = metrics_data["optimized_threshold"]
    best_threshold = metrics_data.get("best_threshold", 0.5)
    validation_f2 = metrics_data.get("validation_f2", 0.0)

    metric_names = ["accuracy", "auc", "precision", "recall", "f1", "f2"]

    default_values = [default_metrics[name] for name in metric_names]
    optimized_values = [optimized_metrics[name] for name in metric_names]

    labels = ["Accuracy", "AUC", "Precision", "Recall", "F1", "F2"]

    x = np.arange(len(metric_names))
    width = 0.35



    plt.figure(figsize=(11, 6))
    plt.bar(x - width / 2, default_values, width, label="Próg 0.5")
    plt.bar(
        x + width / 2,
        optimized_values,
        width,
        label=f"Próg zoptymalizowany {best_threshold:.4f}"
    )

    plt.title("Porównanie metryk dla dwóch progów decyzyjnych")
    plt.xlabel("Metryka")
    plt.ylabel("Wartość")
    plt.xticks(x, labels)
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(axis="y", alpha=0.3)

    save_plot("09_porownanie_metryk_prog_05_vs_optymalny.png")


    pr_labels = ["Precision", "Recall"]
    default_pr = [default_metrics["precision"], default_metrics["recall"]]
    optimized_pr = [optimized_metrics["precision"], optimized_metrics["recall"]]

    x = np.arange(len(pr_labels))

    plt.figure(figsize=(8, 5))
    plt.bar(x - width / 2, default_pr, width, label="Próg 0.5")
    plt.bar(x + width / 2, optimized_pr, width, label=f"Próg {best_threshold:.4f}")

    plt.title("Precision vs Recall — wpływ zmiany progu")
    plt.ylabel("Wartość")
    plt.xticks(x, pr_labels)
    plt.ylim(0, 1)
    plt.legend()
    plt.grid(axis="y", alpha=0.3)

    save_plot("10_precision_vs_recall.png")


    plot_confusion_matrix(
        default_metrics["confusion_matrix"],
        "Macierz pomyłek — próg 0.5",
        "11_confusion_matrix_prog_05.png"
    )

    plot_confusion_matrix(
        optimized_metrics["confusion_matrix"],
        f"Macierz pomyłek — próg {best_threshold:.4f}",
        "12_confusion_matrix_prog_optymalny.png"
    )



    cm_default = np.array(default_metrics["confusion_matrix"])
    cm_optimized = np.array(optimized_metrics["confusion_matrix"])

    tn_default, fp_default, fn_default, tp_default = cm_default.ravel()
    tn_optimized, fp_optimized, fn_optimized, tp_optimized = cm_optimized.ravel()

    categories = ["False Positive", "False Negative"]

    default_errors = [fp_default, fn_default]
    optimized_errors = [fp_optimized, fn_optimized]

    x = np.arange(len(categories))

    plt.figure(figsize=(8, 5))
    plt.bar(x - width / 2, default_errors, width, label="Próg 0.5")
    plt.bar(x + width / 2, optimized_errors, width, label=f"Próg {best_threshold:.4f}")

    plt.title("Porównanie najważniejszych błędów modelu")
    plt.ylabel("Liczba przypadków")
    plt.xticks(x, categories)
    plt.legend()
    plt.grid(axis="y", alpha=0.3)

    for i, value in enumerate(default_errors):
        plt.text(i - width / 2, value + 5, str(value), ha="center", va="bottom")

    for i, value in enumerate(optimized_errors):
        plt.text(i + width / 2, value + 5, str(value), ha="center", va="bottom")

    save_plot("13_false_positive_false_negative.png")



    categories = ["TN", "FP", "FN", "TP"]

    default_cm_values = [
        tn_default,
        fp_default,
        fn_default,
        tp_default
    ]

    optimized_cm_values = [
        tn_optimized,
        fp_optimized,
        fn_optimized,
        tp_optimized
    ]

    x = np.arange(len(categories))

    plt.figure(figsize=(9, 5))
    plt.bar(x - width / 2, default_cm_values, width, label="Próg 0.5")
    plt.bar(x + width / 2, optimized_cm_values, width, label=f"Próg {best_threshold:.4f}")

    plt.title("Skład macierzy pomyłek")
    plt.ylabel("Liczba przypadków")
    plt.xticks(x, categories)
    plt.legend()
    plt.grid(axis="y", alpha=0.3)

    save_plot("14_sklad_macierzy_pomylek.png")


    summary_text = (
        f"Najważniejsze wyniki modelu\n\n"
        f"AUC na zbiorze testowym: {optimized_metrics['auc']:.4f}\n"
        f"Próg domyślny: 0.5000\n"
        f"Próg zoptymalizowany: {best_threshold:.4f}\n"
        f"F2-score na walidacji: {validation_f2:.4f}\n\n"
        f"Próg 0.5:\n"
        f"Accuracy: {default_metrics['accuracy']:.4f}\n"
        f"Precision: {default_metrics['precision']:.4f}\n"
        f"Recall: {default_metrics['recall']:.4f}\n"
        f"F1-score: {default_metrics['f1']:.4f}\n"
        f"F2-score: {default_metrics['f2']:.4f}\n"
        f"False negatives: {fn_default}\n\n"
        f"Próg zoptymalizowany:\n"
        f"Accuracy: {optimized_metrics['accuracy']:.4f}\n"
        f"Precision: {optimized_metrics['precision']:.4f}\n"
        f"Recall: {optimized_metrics['recall']:.4f}\n"
        f"F1-score: {optimized_metrics['f1']:.4f}\n"
        f"F2-score: {optimized_metrics['f2']:.4f}\n"
        f"False negatives: {fn_optimized}\n\n"
        f"Interpretacja:\n"
        f"Obniżenie progu zwiększa recall i zmniejsza liczbę false negative,\n"
        f"ale powoduje większą liczbę false positive."
    )

    plt.figure(figsize=(9, 7))
    plt.axis("off")
    plt.text(
        0.02,
        0.98,
        summary_text,
        va="top",
        ha="left",
        fontsize=12,
        family="monospace"
    )

    save_plot("15_podsumowanie_wynikow_modelu.png")




def generate_threshold_explanation_plot():
    metrics_data = load_metrics()

    if metrics_data is None:
        return

    best_threshold = metrics_data.get("best_threshold", 0.5)

    labels = ["Próg domyślny", "Próg zoptymalizowany"]
    values = [0.5, best_threshold]

    plt.figure(figsize=(7, 5))
    plt.bar(labels, values)
    plt.title("Porównanie progów decyzyjnych")
    plt.ylabel("Wartość progu")
    plt.ylim(0, 1)
    plt.grid(axis="y", alpha=0.3)

    for i, value in enumerate(values):
        plt.text(
            i,
            value + 0.02,
            f"{value:.4f}",
            ha="center",
            va="bottom",
            fontsize=11
        )

    save_plot("16_porownanie_progow_decyzyjnych.png")




def generate_risk_level_plot():
    """
    Wykres pokazujący, jak aplikacja może interpretować wynik modelu.
    """
    labels = [
        "Niski poziom\nryzyka",
        "Podwyższony poziom\nryzyka",
        "Wysoki poziom\nryzyka"
    ]

    ranges = [30, 30, 40]

    plt.figure(figsize=(8, 5))
    plt.bar(labels, ranges)
    plt.title("Przykładowa interpretacja wyniku modelu w aplikacji")
    plt.ylabel("Zakres wyniku modelu [%]")
    plt.ylim(0, 50)
    plt.grid(axis="y", alpha=0.3)

    descriptions = [
        "0–30%",
        "30–60%",
        "60–100%"
    ]

    for i, value in enumerate(ranges):
        plt.text(
            i,
            value + 1,
            descriptions[i],
            ha="center",
            va="bottom",
            fontsize=11
        )

    save_plot("17_poziomy_ryzyka_w_aplikacji.png")




def main():
    print("=== Generowanie wykresów do prezentacji ===")

    generate_class_distribution_plots()
    generate_training_history_plots()
    generate_metrics_plots()
    generate_threshold_explanation_plot()
    generate_risk_level_plot()

    print("\n=== GOTOWE ===")
    print(f"Wszystkie wykresy zapisano w folderze: {PLOTS_DIR}")


if __name__ == "__main__":
    main()