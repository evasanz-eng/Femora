import os
import csv
import numpy as np
import pydicom
import cv2

from PIL import Image
from skimage.filters import threshold_multiotsu


# ==================================================
# 1. CONFIGURATION
# ==================================================

DATASET_FOLDER = "Muscle Decode/casos"

OUTPUT_FOLDER = "segmented_images"
OUTPUT_DATASET = "muscle_dataset_3class.npz"
REPORT_FILE = "intensity_percentages.csv"

IMAGE_SIZE = (224, 224)

os.makedirs(OUTPUT_FOLDER, exist_ok=True)


# ==================================================
# 2. SELECTED EXAMINATION FOLDERS
# ==================================================

selected_folders = {

    "col6": [
        "MR t1_tse_ax 2 blocs-2",
        "MR t1_tse_ax 2 blocs-3",
        "MR t1_tse_ax 2 blocs-4"
    ],

    "dmd": [
        "MR AXIAL T1 TIRM CAMES",
        "MR AXIAL T1 TIRM PEUS"
    ],

    "lama2": [
        "MR TRAT1 TSE",
        "MR TRAT1 TSE-3"
    ],

    "lmna": [
        "MR t1_tse_TRA_448",
        "MR t1_tse_TRA_448-2",
        "MR t1_tse_TRA_448-4"
    ],

    "ryr1": [
        "MR t1_tse_TRA_448",
        "MR t1_tse_TRA_448-2"
    ],

    "sma": [
        "MR t1_tse_ax 2 blocs",
        "MR t1_tse_ax 2 blocs-2"
    ],

    "tk2": [
        "MR TRAT1 TSE muslo",
        "MR TRAT1 TSE tibia-2",
        "MR TRAT1 TSE tibia",
        "MR TRAT1 TSE toraxabd"
    ],

    "tpm3": [
        "MR t1_tse_TRA_448-2"
    ],

    "ttn": [
        "MR t1_tse_ax 2 blocs"
    ]
}


# ==================================================
# 3. DISEASE LABELS
# ==================================================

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


# ==================================================
# 4. LOAD DICOM
# ==================================================

def load_dicom(path):

    dicom = pydicom.dcmread(path)

    image = dicom.pixel_array.astype(np.float32)

    return image


# ==================================================
# 5. PREPROCESS IMAGE
# ==================================================

def preprocess_image(image, size=IMAGE_SIZE):

    image = image.astype(np.float32)

    min_val = np.min(image)
    max_val = np.max(image)

    image = (image - min_val) / (max_val - min_val + 1e-8)

    image = cv2.resize(image, size)

    image = np.clip(image, 0, 1)

    return image.astype(np.float32)


# ==================================================
# 6. MULTI-OTSU SEGMENTATION
# ==================================================

def segment_image(image):

    try:

        thresholds = threshold_multiotsu(
            image,
            classes=3
        )

    except ValueError:

        thresholds = np.quantile(
            image,
            [1/3, 2/3]
        )

    t1, t2 = thresholds

    segmented = np.digitize(
        image,
        bins=thresholds
    )

    total_pixels = segmented.size

    black_percentage = np.sum(segmented == 0) / total_pixels * 100
    grey_percentage = np.sum(segmented == 1) / total_pixels * 100
    white_percentage = np.sum(segmented == 2) / total_pixels * 100

    percentages = [
        black_percentage,
        grey_percentage,
        white_percentage
    ]

    return segmented, thresholds, percentages


# ==================================================
# 7. PROCESS SELECTED FOLDERS
# ==================================================

X_segmented = []
y = []

thresholds_list = []
percentages_list = []

image_counter = 0


with open(REPORT_FILE, "w", newline="") as csvfile:

    writer = csv.writer(csvfile)

    writer.writerow([
        "image",
        "disease",
        "examination",
        "original_path",
        "label",
        "black_threshold",
        "white_threshold",
        "black_percentage",
        "grey_percentage",
        "white_percentage"
    ])

    for disease, folders in selected_folders.items():

        label = disease_mapping[disease]

        print(f"\n========== {disease.upper()} ==========")

        disease_path = os.path.join(
            DATASET_FOLDER,
            disease
        )

        if not os.path.isdir(disease_path):

            print(f"Disease folder not found: {disease_path}")
            continue

        for examination in folders:

            examination_path = os.path.join(
                disease_path,
                examination
            )

            if not os.path.isdir(examination_path):

                print(f"Examination folder not found: {examination_path}")
                continue

            print(f"\nProcessing examination: {examination}")

            # Explore all nested folders
            for root, dirs, files in os.walk(examination_path):

                for filename in files:

                    if filename.startswith("."):
                        continue

                    if filename.lower().endswith(".lnk"):
                        continue

                    filepath = os.path.join(root, filename)

                    try:

                        # LOAD
                        image = load_dicom(filepath)

                        # PREPROCESS
                        processed_image = preprocess_image(image)

                        # SEGMENT
                        segmented, thresholds, percentages = segment_image(
                            processed_image
                        )

                        t1, t2 = thresholds

                        black, grey, white = percentages

                        # SAVE PNG
                        visual_image = (
                            segmented * 127.5
                        ).astype(np.uint8)

                        original_name = os.path.splitext(filename)[0]

                        output_name = original_name + "_preproc.png"

                        # Preserve folder structure
                        relative_path = os.path.relpath(
                            root,
                            DATASET_FOLDER
                        )

                        output_path = os.path.join(
                            OUTPUT_FOLDER,
                            relative_path,
                            output_name
                        )

                        os.makedirs(
                            os.path.dirname(output_path),
                            exist_ok=True
                        )

                        Image.fromarray(visual_image).save(output_path)

                        # STORE DATA
                        X_segmented.append(segmented)
                        y.append(label)

                        thresholds_list.append(thresholds)
                        percentages_list.append(percentages)

                        # CSV
                        writer.writerow([
                            filename,
                            disease,
                            examination,
                            filepath,
                            label,
                            float(t1),
                            float(t2),
                            float(black),
                            float(grey),
                            float(white)
                        ])

                        image_counter += 1

                        print(
                            f"Processed: {filename} | "
                            f"Black: {black:.2f}% | "
                            f"Grey: {grey:.2f}% | "
                            f"White: {white:.2f}%"
                        )

                    except Exception as e:

                        print(f"Could not process {filepath}: {e}")


# ==================================================
# 8. SAVE FINAL DATASET
# ==================================================

X_segmented = np.array(
    X_segmented,
    dtype=np.uint8
)

y = np.array(
    y,
    dtype=np.int32
)

thresholds_list = np.array(
    thresholds_list,
    dtype=np.float32
).reshape(-1, 2)

percentages_list = np.array(
    percentages_list,
    dtype=np.float32
).reshape(-1, 3)

np.savez_compressed(
    OUTPUT_DATASET,
    X_3class=X_segmented,
    y=y,
    thresholds=thresholds_list,
    percentages=percentages_list
)


# ==================================================
# 9. FINAL SUMMARY
# ==================================================

print("\n===================================")
print("PIPELINE COMPLETED!")
print("===================================")

print("Total images processed:", image_counter)

print("Dataset shape:", X_segmented.shape)
print("Labels shape:", y.shape)

print("\nNumber of images per disease:")

for disease, label in disease_mapping.items():

    count = np.sum(y == label)

    print(f"{disease}: {count}")

print("\nGenerated files:")
print("Dataset:", OUTPUT_DATASET)
print("CSV:", REPORT_FILE)
print("Images:", OUTPUT_FOLDER)
