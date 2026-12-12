import os
import csv
import numpy as np

from PIL import Image
from skimage.filters import threshold_multiotsu

# ------------------------------------------------
# Configuration
# ------------------------------------------------

INPUT_FILE = "muscle_dataset.npz"
OUTPUT_FILE = "muscle_dataset_3class.npz"

OUTPUT_FOLDER = "segmented_images"
REPORT_FILE = "intensity_percentages.csv"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ------------------------------------------------
# Load dataset
# ------------------------------------------------

data = np.load(INPUT_FILE)

X = data["X"]
y = data["y"]

print("Original dataset:", X.shape)
print("Labels:", y.shape)

# Remove grayscale channel if present
if X.ndim == 4 and X.shape[-1] == 1:
    X = X[..., 0]

# ------------------------------------------------
# Process images
# ------------------------------------------------

X_segmented = []
thresholds_list = []
percentages_list = []

with open(REPORT_FILE, "w", newline="") as csvfile:

    writer = csv.writer(csvfile)

    writer.writerow([
        "image",
        "label",
        "black_threshold",
        "white_threshold",
        "black_percentage",
        "grey_percentage",
        "white_percentage"
    ])

    for i, image in enumerate(X):

        # Ensure values are between 0 and 1
        image = np.clip(image.astype(np.float32), 0, 1)

        # Calculate two thresholds using Multi-Otsu
        try:
            thresholds = threshold_multiotsu(
                image,
                classes=3
            )

        except ValueError:
            # Fallback for images with insufficient intensity variation
            thresholds = np.quantile(image, [1/3, 2/3])

        t1, t2 = thresholds

        # Classify pixels:
        # 0 = black
        # 1 = grey
        # 2 = white

        segmented = np.digitize(image, bins=thresholds)

        # Calculate percentages
        total_pixels = segmented.size

        black_percentage = np.sum(segmented == 0) / total_pixels * 100
        grey_percentage = np.sum(segmented == 1) / total_pixels * 100
        white_percentage = np.sum(segmented == 2) / total_pixels * 100

        # Store segmented image
        X_segmented.append(segmented)

        thresholds_list.append(thresholds)

        percentages_list.append([
            black_percentage,
            grey_percentage,
            white_percentage
        ])

        # Save visual representation
        # Black = 0, Grey = 127, White = 255
        visual_image = (segmented * 127.5).astype(np.uint8)

        Image.fromarray(visual_image).save(
            os.path.join(
                OUTPUT_FOLDER,
                f"image_{i:04d}.png"
            )
        )

        # Write results
        writer.writerow([
            i,
            int(y[i]),
            float(t1),
            float(t2),
            float(black_percentage),
            float(grey_percentage),
            float(white_percentage)
        ])

        print(
            f"Image {i}: "
            f"Black={black_percentage:.2f}%, "
            f"Grey={grey_percentage:.2f}%, "
            f"White={white_percentage:.2f}%"
        )

# ------------------------------------------------
# Save transformed dataset
# ------------------------------------------------

X_segmented = np.array(X_segmented, dtype=np.uint8)
thresholds_list = np.array(thresholds_list)
percentages_list = np.array(percentages_list)

np.savez_compressed(
    OUTPUT_FILE,
    X_3class=X_segmented,
    y=y,
    thresholds=thresholds_list,
    percentages=percentages_list
)

print("\nSegmentation completed!")
print("Segmented dataset:", X_segmented.shape)
print("Saved:", OUTPUT_FILE)
print("Report:", REPORT_FILE)