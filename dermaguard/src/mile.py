import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight

from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Dense, Dropout, GlobalAveragePooling2D, Input
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
import tensorflow as tf


# =========================
# 1. Ścieżki do danych
# =========================
metadata_path = "data/HAM10000_metadata.csv"
images_dir_1 = "data/HAM10000_images_part_1"
images_dir_2 = "data/HAM10000_images_part_2"

# =========================
# 2. Wczytanie metadanych
# =========================
df = pd.read_csv(metadata_path)

print("Liczba rekordów w metadanych:", len(df))
print(df.head())

# =========================
# 3. Mapowanie klas do zadania binarnego
# mel = 1
# reszta = 0
# =========================
df["target"] = df["dx"].apply(lambda x: 1 if x == "mel" else 0)

print("\nRozkład klas binarnych:")
print(df["target"].value_counts())

# =========================
# 4. Utworzenie ścieżek do obrazów
# =========================
def find_image_path(image_id):
    path1 = os.path.join(images_dir_1, image_id + ".jpg")
    path2 = os.path.join(images_dir_2, image_id + ".jpg")

    if os.path.exists(path1):
        return path1
    elif os.path.exists(path2):
        return path2
    else:
        return None

df["path"] = df["image_id"].apply(find_image_path)

missing_paths = df["path"].isna().sum()
missing_labels = df["target"].isna().sum()

print("\nBrakujące ścieżki do obrazów:", missing_paths)
print("Brakujące etykiety:", missing_labels)

df = df.dropna(subset=["path"]).copy()

print("Liczba rekordów po usunięciu braków:", len(df))

# Keras flow_from_dataframe dla class_mode="binary" wygodnie działa na stringach
df["target_str"] = df["target"].astype(str)

# =========================
# 5. Podział na train/val/test
# =========================
train_df, temp_df = train_test_split(
    df,
    test_size=0.30,
    random_state=42,
    stratify=df["target"]
)

val_df, test_df = train_test_split(
    temp_df,
    test_size=0.50,
    random_state=42,
    stratify=temp_df["target"]
)

print("\nLiczba próbek:")
print("Train:", len(train_df))
print("Validation:", len(val_df))
print("Test:", len(test_df))

print("\nRozkład klas:")
print("Train:")
print(train_df["target"].value_counts())
print("Validation:")
print(val_df["target"].value_counts())
print("Test:")
print(test_df["target"].value_counts())

# =========================
# 6. Generatory danych
# =========================
IMG_SIZE = (224, 224)
BATCH_SIZE = 32

train_datagen = ImageDataGenerator(
    preprocessing_function=preprocess_input,
    rotation_range=20,
    width_shift_range=0.1,
    height_shift_range=0.1,
    zoom_range=0.1,
    horizontal_flip=True,
    brightness_range=(0.9, 1.1),
    fill_mode="nearest"
)

test_val_datagen = ImageDataGenerator(
    preprocessing_function=preprocess_input
)

train_generator = train_datagen.flow_from_dataframe(
    dataframe=train_df,
    x_col="path",
    y_col="target_str",
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="binary",
    shuffle=True
)

val_generator = test_val_datagen.flow_from_dataframe(
    dataframe=val_df,
    x_col="path",
    y_col="target_str",
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="binary",
    shuffle=False
)

test_generator = test_val_datagen.flow_from_dataframe(
    dataframe=test_df,
    x_col="path",
    y_col="target_str",
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="binary",
    shuffle=False
)

print("Mapowanie klas:", train_generator.class_indices)

# =========================
# 7. Wizualizacja rozkładu klas
# =========================
class_counts = df["target"].value_counts().sort_index()

plt.figure(figsize=(6, 4))
plt.bar(["Brak czerniaka", "Czerniak"], class_counts)
plt.title("Rozkład klas w zbiorze HAM10000")
plt.ylabel("Liczba obrazów")
plt.show()

# =========================
# 8. Wagi klas
# =========================
classes = np.array([0, 1])
class_weights_array = compute_class_weight(
    class_weight="balanced",
    classes=classes,
    y=train_df["target"]
)
class_weights = {0: class_weights_array[0], 1: class_weights_array[1]}

print("\nWagi klas:", class_weights)

# =========================
# 9. Budowa modelu - transfer learning
# =========================
base_model = MobileNetV2(
    weights="imagenet",
    include_top=False,
    input_tensor=Input(shape=(224, 224, 3))
)

# Na początek zamrażamy warstwy bazowe
base_model.trainable = False

x = base_model.output
x = GlobalAveragePooling2D()(x)
x = Dropout(0.3)(x)
x = Dense(128, activation="relu")(x)
x = Dropout(0.2)(x)
output = Dense(1, activation="sigmoid")(x)

model = Model(inputs=base_model.input, outputs=output)

model.summary()

# =========================
# 10. Kompilacja modelu
# =========================
model.compile(
    optimizer=Adam(learning_rate=1e-3),
    loss="binary_crossentropy",
    metrics=[
        "accuracy",
        tf.keras.metrics.Precision(name="precision"),
        tf.keras.metrics.Recall(name="recall"),
        tf.keras.metrics.AUC(name="auc")
    ]
)

# =========================
# 11. Callbacki
# =========================
callbacks = [
    EarlyStopping(
        monitor="val_auc",
        mode="max",
        patience=3,
        restore_best_weights=True,
        verbose=1
    ),
    ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=2,
        verbose=1
    ),
    ModelCheckpoint(
        "best_mobilenetv2_melanoma.keras",
        monitor="val_auc",
        mode="max",
        save_best_only=True,
        verbose=1
    )
]

# =========================
# 12. Pierwsze trenowanie próbne
# =========================
EPOCHS = 5

history = model.fit(
    train_generator,
    validation_data=val_generator,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=callbacks
)

# =========================
# 13. Ocena na zbiorze testowym
# =========================
test_results = model.evaluate(test_generator, verbose=1)

print("\nWyniki na zbiorze testowym:")
for name, value in zip(model.metrics_names, test_results):
    print(f"{name}: {value:.4f}")

# =========================
# 14. Wykresy przebiegu uczenia
# =========================
plt.figure(figsize=(12, 5))

plt.subplot(1, 2, 1)
plt.plot(history.history["loss"], label="train_loss")
plt.plot(history.history["val_loss"], label="val_loss")
plt.title("Strata modelu")
plt.xlabel("Epoka")
plt.ylabel("Loss")
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(history.history["auc"], label="train_auc")
plt.plot(history.history["val_auc"], label="val_auc")
plt.title("AUC modelu")
plt.xlabel("Epoka")
plt.ylabel("AUC")
plt.legend()

plt.tight_layout()
plt.show()