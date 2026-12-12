import numpy as np
import tensorflow as tf

from tensorflow import keras
from tensorflow.keras import layers

# 1. Load dataset
data = np.load("muscle_dataset.npz")

X = data["X"]
y = data["y"]

print("X shape:", X.shape)
print("y shape:", y.shape)

# 2. Define number of classes
num_classes = len(np.unique(y))

# 3. Create CNN model
model = keras.Sequential([

    layers.Input(shape=(224, 224, 1)),

    # First convolutional block
    layers.Conv2D(16, (3, 3), activation="relu"),
    layers.MaxPooling2D((2, 2)),

    # Second convolutional block
    layers.Conv2D(32, (3, 3), activation="relu"),
    layers.MaxPooling2D((2, 2)),

    # Third convolutional block
    layers.Conv2D(64, (3, 3), activation="relu"),
    layers.MaxPooling2D((2, 2)),

    # Classification layers
    layers.Flatten(),
    layers.Dense(64, activation="relu"),
    layers.Dense(num_classes, activation="softmax")

])

# 4. Configure model
model.compile(
    optimizer="adam",
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)

# 5. Display model architecture
model.summary()

# 6. Train model
history = model.fit(
    X,
    y,
    epochs=10,
    batch_size=1
)

# 7. Save trained model
model.save("muscle_model.keras")

print("Model saved successfully!")