import pydicom
import numpy as np
import cv2
import matplotlib.pyplot as plt
import sys

def load_dicom(path):

    dicom = pydicom.dcmread(path)

    image = dicom.pixel_array.astype(np.float32)

    return image


def preprocess_image(image, size=(224, 224)):

    # 1. Convert to float32
    image = image.astype(np.float32)

    # 2. Normalize pixel intensities
    min_val = np.min(image)
    max_val = np.max(image)

    image = (image - min_val) / (max_val - min_val + 1e-8)

    # 3. Resize image
    image = cv2.resize(image, size)

    # 4. Add channel dimension (grayscale)
    image = np.expand_dims(image, axis=-1)

    # 5. Ensure float32
    image = image.astype(np.float32)

    return image

"""
# Load DICOM
path = sys.argv[1]

image = load_dicom(path)

# Preprocess
processed_image = preprocess_image(image)

print("Original shape:", image.shape)
print("Processed shape:", processed_image.shape)
print("Data type:", processed_image.dtype)
print("Minimum:", processed_image.min())
print("Maximum:", processed_image.max())

# Visualize
plt.imshow(processed_image.squeeze(), cmap="gray")
plt.axis("off")
plt.show()

"""