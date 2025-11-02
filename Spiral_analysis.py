import tkinter as tk
from tkinter import filedialog, messagebox
import numpy as np
import cv2  # Used for discontinuity analysis
from keras.applications import VGG16
from keras.applications.vgg16 import preprocess_input
from keras.preprocessing import image as keras_image
from sklearn.metrics.pairwise import cosine_similarity
import csv
import os

# Load the VGG16 model (without the top classification layers) once for efficiency
model = VGG16(weights='imagenet', include_top=False)

# Global variables to store file paths
std_img_path = None
user_img_path = None

def extract_features(img_path, model):
    """Load an image, preprocess it, and extract flattened features using VGG16."""
    img = keras_image.load_img(img_path, target_size=(224, 224))
    img_array = keras_image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = preprocess_input(img_array)
    features = model.predict(img_array)
    return features.flatten()

def count_discontinuities(img_path, area_threshold=100):
    """
    Count discontinuities in the user image by finding contours.
    
    The image is converted to grayscale and thresholded to binary. 
    Valid contours (with area > area_threshold) are assumed to be continuous segments.
    The number of discontinuities is defined as the number of valid contours minus one.
    """
    img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError("Could not open image for discontinuity analysis.")
    
    # Invert threshold: assumes dark strokes on light background
    _, binary = cv2.threshold(img, 127, 255, cv2.THRESH_BINARY_INV)
    
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    valid_contours = [cnt for cnt in contours if cv2.contourArea(cnt) > area_threshold]
    
    # If only one continuous contour, then discontinuity count is zero.
    num_disc = max(0, len(valid_contours) - 1)
    return num_disc

def upload_standard():
    """Upload the standard (reference) spiral image."""
    global std_img_path
    std_img_path = filedialog.askopenfilename(
        title="Select Standard (Clockwise) Spiral Image", 
        filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")]
    )
    if std_img_path:
        std_label.config(text="Standard Image Uploaded")
    else:
        std_label.config(text="No Standard Image")

def upload_user():
    """Upload the replicated (user drawn) spiral image."""
    global user_img_path
    user_img_path = filedialog.askopenfilename(
        title="Select Replicated Spiral Image", 
        filetypes=[("Image Files", "*.png;*.jpg;*.jpeg")]
    )
    if user_img_path:
        user_label.config(text="User Image Uploaded")
    else:
        user_label.config(text="No User Image")

def compare_images():
    """Compute the cosine similarity and discontinuity count, then show results."""
    if not std_img_path or not user_img_path:
        messagebox.showerror("Error", "Please upload both images before comparing.")
        return

    try:
        # Extract deep features from both images using VGG16
        features_std = extract_features(std_img_path, model)
        features_user = extract_features(user_img_path, model)
    except Exception as e:
        messagebox.showerror("Error", f"Failed to process images: {e}")
        return

    # Compute cosine similarity between the two feature vectors
    sim = cosine_similarity([features_std], [features_user])[0][0]
    
    # Classify based on similarity threshold (adjust as needed)
    threshold = 0.70  # Example threshold; adjust based on your data
    if sim >= threshold:
        classification = "Non-Parkinson's (High similarity)"
    else:
        classification = "Parkinson's (Low similarity)"
    
    try:
        # Compute the number of discontinuities in the user image
        disc_count = count_discontinuities(user_img_path)
    except Exception as e:
        messagebox.showerror("Error", f"Failed to compute discontinuity index: {e}")
        return

    result_text = (f"Cosine Similarity: {sim:.3f}\n"
                   f"Classification: {classification}\n\n"
                   f"Number of Discontinuities (User Image): {disc_count}")
    messagebox.showinfo("Comparison Result", result_text)

    # Save results to CSV file
    csv_path = "data/Spiral_Test.csv"
    file_exists = os.path.isfile(csv_path)
    with open(csv_path, mode="a", newline="") as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(["Standard Image", "User Image", "Cosine Similarity", "Classification", "Discontinuities"])
        writer.writerow([std_img_path, user_img_path, sim, classification, disc_count])

# Create the main Tkinter window
root = tk.Tk()
root.title("Spiral Similarity & Discontinuity Analysis")
root.geometry("450x300")

# Frame for standard image upload
std_frame = tk.Frame(root)
std_frame.pack(pady=10)
std_button = tk.Button(std_frame, text="Upload Standard Image", command=upload_standard, font=('Helvetica', 12))
std_button.pack(side=tk.LEFT, padx=5)
std_label = tk.Label(std_frame, text="No Standard Image", font=('Helvetica', 10))
std_label.pack(side=tk.LEFT, padx=5)

# Frame for user image upload
user_frame = tk.Frame(root)
user_frame.pack(pady=10)
user_button = tk.Button(user_frame, text="Upload User Image", command=upload_user, font=('Helvetica', 12))
user_button.pack(side=tk.LEFT, padx=5)
user_label = tk.Label(user_frame, text="No User Image", font=('Helvetica', 10))
user_label.pack(side=tk.LEFT, padx=5)

# Compare button
compare_button = tk.Button(root, text="Compare Images", command=compare_images, font=('Helvetica', 14))
compare_button.pack(pady=20)

root.mainloop()