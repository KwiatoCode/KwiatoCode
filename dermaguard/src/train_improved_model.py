import os
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import tensorflow as tf

from sklearn.model_selection import train_test_split, GroupShuffleSplit
from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    precision_score,
    recall_score,
    f1_score,
    accuracy_score,
    precision_recall_curve
)

from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from tensorflow.keras.layers import (
    Dense,
    Dropout,
    GlobalAveragePooling2D,
    BatchNormalization
)
from tensorflow.keras.models import Model
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import (
    ModelCheckpoint,
    EarlyStopping,
    ReduceLROnPlateau,
    CSVLogger
)
from tensorflow.keras.regularizers import l2



SEED = 42
IMG_SIZE = (224, 224)
BATCH_SIZE = 32

METADATA_PATH = "data/HAM10000_metadata.csv"
IMAGES_DIR_1 = "data/HAM10000_images_part_1"
IMAGES_DIR_2 = "data/HAM10000_images_part_2"

MODEL_PATH = "outputs/models/best_mobilenetv2_melanoma_improved.keras"
THRESHOLD_PATH = "outputs/models/best_threshold.json"
TRAINING_LOG_PATH = "outputs/reports/training_log_improved.csv"

os.makedirs("outputs/models", exist_ok=True)
os.makedirs("outputs/plots", exist_ok=True)
os.makedirs("outputs/reports", exist_ok=True)

np.random.seed(SEED)
tf.random.set_seed(SEED)




def find_image_path(image_id):
    """
    Szuka obrazu w dwóch folderach HAM10000.
    """
    path1 = os.path.join(IMAGES_DIR_1, image_id + ".jpg")
    path2 = os.path.join(IMAGES_DIR_2, image_id + ".jpg")

    if os.path.exists(path1):
        return path1

    if os.path.exists(path2):
        return path2

    return None


def split_data(df):
  
    if "lesion_id" in df.columns:
        print("\nWykryto kolumnę lesion_id — używam podziału grupowego.")

        groups = df["lesion_id"]

        gss = GroupShuffleSplit(
            n_splits=1,
            test_size=0.30,
            random_state=SEED
        )

        train_idx, temp_idx = next(
            gss.split(df, y=df["target"], groups=groups)
        )

        train_df = df.iloc[train_idx].copy()
        temp_df = df.iloc[temp_idx].copy()

        gss_val_test = GroupShuffleSplit(
            n_splits=1,
            test_size=0.50,
            random_state=SEED
        )

        val_idx, test_idx = next(
            gss_val_test.split(
                temp_df,
                y=temp_df["target"],
                groups=temp_df["lesion_id"]
            )
        )

        val_df = temp_df.iloc[val_idx].copy()
        test_df = temp_df.iloc[test_idx].copy()

    else:
        print("\nBrak kolumny lesion_id — używam zwykłego podziału stratified.")

        train_df, temp_df = train_test_split(
            df,
            test_size=0.30,
            random_state=SEED,
            stratify=df["target"]
        )

        val_df, test_df = train_test_split(
            temp_df,
            test_size=0.50,
            random_state=SEED,
            stratify=temp_df["target"]
        )

    return train_df, val_df, test_df


def print_dataset_info(train_df, val_df, test_df):
    """
    Wypisuje liczność i rozkład klas w zbiorach.
    """
    print("\nLiczba próbek:")
    print("Train:", len(train_df))
    print("Validation:", len(val_df))
    print("Test:", len(test_df))

    print("\nRozkład klas w train:")
    print(train_df["target"].value_counts())
    print(train_df["target"].value_counts(normalize=True))

    print("\nRozkład klas w validation:")
    print(val_df["target"].value_counts())
    print(val_df["target"].value_counts(normalize=True))

    print("\nRozkład klas w test:")
    print(test_df["target"].value_counts())
    print(test_df["target"].value_counts(normalize=True))


def calculate_f2_score(precision, recall, beta=2):
   
    return ((1 + beta ** 2) * precision * recall) / (
        (beta ** 2 * precision) + recall + 1e-8
    )


def print_metrics(name, y_true, y_pred, y_prob):
   
    acc = accuracy_score(y_true, y_pred)
    auc = roc_auc_score(y_true, y_prob)
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    beta = 2
    f2 = ((1 + beta ** 2) * precision * recall) / (
        (beta ** 2 * precision) + recall + 1e-8
    )

    cm = confusion_matrix(y_true, y_pred)

    print(f"\n=== {name} ===")
    print(f"Accuracy : {acc:.4f}")
    print(f"AUC      : {auc:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall   : {recall:.4f}")
    print(f"F1-score : {f1:.4f}")
    print(f"F2-score : {f2:.4f}")
    print("Confusion matrix:")
    print(cm)

    print("\nClassification report:")
    print(
        classification_report(
            y_true,
            y_pred,
            target_names=["nie-mel", "mel"],
            zero_division=0
        )
    )

    return {
        "accuracy": float(acc),
        "auc": float(auc),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "f2": float(f2),
        "confusion_matrix": cm.tolist()
    }


def combine_history(history_1, history_2):
    
    result = {}

    all_keys = set(history_1.history.keys()) | set(history_2.history.keys())

    for key in all_keys:
        result[key] = history_1.history.get(key, []) + history_2.history.get(key, [])

    return result


def save_training_plots(history):
   
    if "accuracy" in history and "val_accuracy" in history:
        plt.figure(figsize=(10, 6))
        plt.plot(history["accuracy"], label="train accuracy")
        plt.plot(history["val_accuracy"], label="val accuracy")
        plt.title("Dokładność modelu")
        plt.xlabel("Epoka")
        plt.ylabel("Accuracy")
        plt.legend()
        plt.grid(True)
        plt.savefig("outputs/plots/accuracy_improved.png", dpi=300)
        plt.close()

    if "auc" in history and "val_auc" in history:
        plt.figure(figsize=(10, 6))
        plt.plot(history["auc"], label="train AUC")
        plt.plot(history["val_auc"], label="val AUC")
        plt.title("AUC modelu")
        plt.xlabel("Epoka")
        plt.ylabel("AUC")
        plt.legend()
        plt.grid(True)
        plt.savefig("outputs/plots/auc_improved.png", dpi=300)
        plt.close()

    if "loss" in history and "val_loss" in history:
        plt.figure(figsize=(10, 6))
        plt.plot(history["loss"], label="train loss")
        plt.plot(history["val_loss"], label="val loss")
        plt.title("Funkcja straty")
        plt.xlabel("Epoka")
        plt.ylabel("Loss")
        plt.legend()
        plt.grid(True)
        plt.savefig("outputs/plots/loss_improved.png", dpi=300)
        plt.close()


def save_confusion_matrix_plot(cm):
   
    plt.figure(figsize=(6, 5))
    plt.imshow(cm)
    plt.title("Macierz pomyłek - próg zoptymalizowany")
    plt.xlabel("Predykcja")
    plt.ylabel("Rzeczywista klasa")
    plt.xticks([0, 1], ["nie-mel", "mel"])
    plt.yticks([0, 1], ["nie-mel", "mel"])

    for i in range(2):
        for j in range(2):
            plt.text(j, i, cm[i, j], ha="center", va="center")

    plt.colorbar()
    plt.tight_layout()
    plt.savefig("outputs/plots/confusion_matrix_improved.png", dpi=300)
    plt.close()


def save_precision_recall_curve(y_true, y_prob):
   
    precisions, recalls, thresholds = precision_recall_curve(y_true, y_prob)

    plt.figure(figsize=(8, 6))
    plt.plot(recalls, precisions)
    plt.title("Precision-Recall Curve")
    plt.xlabel("Recall")
    plt.ylabel("Precision")
    plt.grid(True)
    plt.savefig("outputs/plots/precision_recall_curve.png", dpi=300)
    plt.close()




df = pd.read_csv(METADATA_PATH)

print("Liczba rekordów w metadanych:", len(df))
print(df.head())


df["target"] = df["dx"].apply(lambda x: 1 if x == "mel" else 0)

df["path"] = df["image_id"].apply(find_image_path)

print("\nBrakujące ścieżki:", df["path"].isna().sum())

df = df.dropna(subset=["path"]).copy()
df["target_str"] = df["target"].astype(str)

print("\nRozkład klas w całym zbiorze:")
print(df["target"].value_counts())
print(df["target"].value_counts(normalize=True))



train_df, val_df, test_df = split_data(df)
print_dataset_info(train_df, val_df, test_df)




classes = np.array([0, 1])

class_weights_values = compute_class_weight(
    class_weight="balanced",
    classes=classes,
    y=train_df["target"].values
)

class_weights = {
    0: float(class_weights_values[0]),
    1: float(class_weights_values[1])
}

print("\nWagi klas:")
print(class_weights)

with open("outputs/reports/class_weights.json", "w", encoding="utf-8") as f:
    json.dump(class_weights, f, indent=4, ensure_ascii=False)



train_datagen = ImageDataGenerator(
    preprocessing_function=preprocess_input,
    rotation_range=25,
    width_shift_range=0.08,
    height_shift_range=0.08,
    zoom_range=0.12,
    shear_range=0.03,
    horizontal_flip=True,
    vertical_flip=True,
    brightness_range=(0.90, 1.10),
    fill_mode="nearest"
)

val_test_datagen = ImageDataGenerator(
    preprocessing_function=preprocess_input
)

train_generator = train_datagen.flow_from_dataframe(
    dataframe=train_df,
    x_col="path",
    y_col="target_str",
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="binary",
    shuffle=True,
    seed=SEED
)

val_generator = val_test_datagen.flow_from_dataframe(
    dataframe=val_df,
    x_col="path",
    y_col="target_str",
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="binary",
    shuffle=False
)

test_generator = val_test_datagen.flow_from_dataframe(
    dataframe=test_df,
    x_col="path",
    y_col="target_str",
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="binary",
    shuffle=False
)

print("\nMapowanie klas generatora:")
print(train_generator.class_indices)



base_model = MobileNetV2(
    input_shape=(224, 224, 3),
    include_top=False,
    weights="imagenet"
)


base_model.trainable = False

x = base_model.output
x = GlobalAveragePooling2D()(x)
x = BatchNormalization()(x)
x = Dropout(0.40)(x)

x = Dense(
    256,
    activation="relu",
    kernel_regularizer=l2(0.001)
)(x)

x = BatchNormalization()(x)
x = Dropout(0.30)(x)

output = Dense(1, activation="sigmoid")(x)

model = Model(inputs=base_model.input, outputs=output)

metrics = [
    "accuracy",
    tf.keras.metrics.AUC(name="auc"),
    tf.keras.metrics.Precision(name="precision"),
    tf.keras.metrics.Recall(name="recall")
]

model.compile(
    optimizer=Adam(learning_rate=1e-4),
    loss="binary_crossentropy",
    metrics=metrics
)

model.summary()



checkpoint = ModelCheckpoint(
    MODEL_PATH,
    monitor="val_auc",
    mode="max",
    save_best_only=True,
    verbose=1
)

early_stop_stage_1 = EarlyStopping(
    monitor="val_auc",
    mode="max",
    patience=5,
    restore_best_weights=True,
    verbose=1
)

reduce_lr_stage_1 = ReduceLROnPlateau(
    monitor="val_loss",
    factor=0.3,
    patience=2,
    min_lr=1e-7,
    verbose=1
)

csv_logger_1 = CSVLogger(TRAINING_LOG_PATH, append=False)




print("\n=== ETAP 1: Trening głowy klasyfikacyjnej ===")

history_1 = model.fit(
    train_generator,
    validation_data=val_generator,
    epochs=10,
    class_weight=class_weights,
    callbacks=[
        checkpoint,
        early_stop_stage_1,
        reduce_lr_stage_1,
        csv_logger_1
    ]
)




print("\n=== ETAP 2: Fine-tuning ostatnich warstw MobileNetV2 ===")

base_model.trainable = True


for layer in base_model.layers[:-40]:
    layer.trainable = False


for layer in base_model.layers:
    if isinstance(layer, BatchNormalization):
        layer.trainable = False

model.compile(
    optimizer=Adam(learning_rate=1e-5),
    loss="binary_crossentropy",
    metrics=metrics
)

early_stop_stage_2 = EarlyStopping(
    monitor="val_auc",
    mode="max",
    patience=6,
    restore_best_weights=True,
    verbose=1
)

reduce_lr_stage_2 = ReduceLROnPlateau(
    monitor="val_loss",
    factor=0.3,
    patience=2,
    min_lr=1e-8,
    verbose=1
)

csv_logger_2 = CSVLogger(TRAINING_LOG_PATH, append=True)

history_2 = model.fit(
    train_generator,
    validation_data=val_generator,
    epochs=20,
    class_weight=class_weights,
    callbacks=[
        checkpoint,
        early_stop_stage_2,
        reduce_lr_stage_2,
        csv_logger_2
    ]
)



print("\n=== Wczytywanie najlepszego modelu ===")
best_model = tf.keras.models.load_model(MODEL_PATH)


print("\n=== Dobór najlepszego progu decyzyjnego ===")

val_generator.reset()
val_probs = best_model.predict(val_generator, verbose=1).ravel()
val_true = val_generator.classes

precisions, recalls, thresholds = precision_recall_curve(val_true, val_probs)

if len(thresholds) > 0:
  
    precisions_for_thresholds = precisions[:-1]
    recalls_for_thresholds = recalls[:-1]

    f2_scores = calculate_f2_score(
        precisions_for_thresholds,
        recalls_for_thresholds,
        beta=2
    )

    best_index = int(np.nanargmax(f2_scores))
    best_threshold = float(thresholds[best_index])
    best_f2 = float(f2_scores[best_index])
else:
    best_threshold = 0.5
    best_f2 = 0.0

print("Najlepszy próg decyzyjny:", best_threshold)
print("Najlepszy F2-score na walidacji:", best_f2)

with open(THRESHOLD_PATH, "w", encoding="utf-8") as f:
    json.dump(
        {
            "threshold": best_threshold,
            "validation_f2": best_f2,
            "description": "Próg dobrany na zbiorze walidacyjnym przez maksymalizację F2-score."
        },
        f,
        indent=4,
        ensure_ascii=False
    )

print("\n=== Ewaluacja na zbiorze testowym ===")

test_generator.reset()
test_probs = best_model.predict(test_generator, verbose=1).ravel()
test_true = test_generator.classes

test_pred_default = (test_probs >= 0.5).astype(int)
test_pred_optimized = (test_probs >= best_threshold).astype(int)

metrics_default = print_metrics(
    "Wyniki przy progu 0.5",
    test_true,
    test_pred_default,
    test_probs
)

metrics_optimized = print_metrics(
    f"Wyniki przy progu zoptymalizowanym {best_threshold:.4f}",
    test_true,
    test_pred_optimized,
    test_probs
)

with open("outputs/reports/test_metrics_improved.json", "w", encoding="utf-8") as f:
    json.dump(
        {
            "default_threshold_0_5": metrics_default,
            "optimized_threshold": metrics_optimized,
            "best_threshold": best_threshold,
            "validation_f2": best_f2,
            "important_note": (
                "W problemie wspomagania wykrywania czerniaka szczególnie ważny jest recall "
                "dla klasy mel, ponieważ false negative jest bardziej niebezpieczny niż false positive."
            )
        },
        f,
        indent=4,
        ensure_ascii=False
    )



history = combine_history(history_1, history_2)
save_training_plots(history)

cm = confusion_matrix(test_true, test_pred_optimized)
save_confusion_matrix_plot(cm)

save_precision_recall_curve(test_true, test_probs)


print("\n=== GOTOWE ===")
print("Zapisano najlepszy model:", MODEL_PATH)
print("Zapisano najlepszy próg:", THRESHOLD_PATH)
print("Zapisano metryki:", "outputs/reports/test_metrics_improved.json")
print("Zapisano log treningu:", TRAINING_LOG_PATH)
print("Zapisano wykresy w folderze:", "outputs/plots")