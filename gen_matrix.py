import os
import numpy as np
from preproc import load_dicom, preprocess_image

# Folder containing your DICOM files
DATASET_FOLDER = "Muscle Decode/casos"

# Automatically assign numerical labels
disease_mapping = {
    "col6": 0,
    "dmd": 1,
    "lama2": 2,
    "lmna": 3,
    "ryr1": 4,
    "sma": 5,
    "tk2": 6,
    "tpm3": 7,
    "ttn": 8
}

X = []
y = []

# Explore each disease folder
for disease, label in disease_mapping.items():

    disease_path = os.path.join(DATASET_FOLDER, disease)

    if not os.path.isdir(disease_path):
        print(f"Folder not found: {disease}")
        continue

    print(f"\nProcessing disease: {disease}")

    # Explore examination folders
    for root, dirs, files in os.walk(disease_path):

        for filename in files:

            # Skip non-DICOM files
            if filename.lower().endswith(".lnk"):
                continue

            filepath = os.path.join(root, filename)

            try:
                # Load DICOM
                image = load_dicom(filepath)

                # Preprocess image
                processed_image = preprocess_image(image)

                # Store image and label
                X.append(processed_image)
                y.append(label)

                print(f"Processed: {filepath}")

            except Exception as e:
                print(f"Could not process {filepath}: {e}")

X = np.array(X, dtype=np.float32)
y = np.array(y, dtype=np.int32)

# Save dataset
np.savez("muscle_dataset.npz", X=X, y=y)

print("\nDataset created successfully!")
print("X shape:", X.shape)
print("y shape:", y.shape)

print("\nDisease mapping:")
for disease, label in disease_mapping.items():
    print(f"{disease}: {label}")

print("\nNumber of images per class:")
for disease, label in disease_mapping.items():
    print(f"{disease}: {np.sum(y == label)}")
