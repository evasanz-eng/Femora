import numpy as np
from tensorflow import keras
from preproc import load_dicom, preprocess_image

# Load trained model
model = keras.models.load_model("muscle_model.keras")

# Path to a DICOM image
image_path = "Muscle Decode/casos/col6/MR t1_tse_ax 2 blocs-3/MR000010.dcm"

# Load and preprocess image
image = load_dicom(image_path)
image = preprocess_image(image)

# Add batch dimension
X = np.expand_dims(image, axis=0)

# Make prediction
prediction = model.predict(X)

# Get predicted class
predicted_class = np.argmax(prediction)

# Display results
print("Predicted class:", predicted_class)
print("Probabilities:", prediction[0])