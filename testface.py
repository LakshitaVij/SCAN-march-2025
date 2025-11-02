import cv2
import csv
import numpy as np
import mediapipe as mp
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import os
from datetime import datetime
from tensorflow.keras.models import load_model
import pandas as pd

# Initialize MediaPipe
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(static_image_mode=False, max_num_faces=1)

# Load Mask Detection Model
model = load_model("/Users/lakshitavij/Documents/mask_model.keras")

# Load Haar Cascade for face detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# Landmark indices
LEFT_CORNER_LIP = 61
RIGHT_CORNER_LIP = 291
L_LEFT_CORNER_EYEBROW = 18
L_RIGHT_CORNER_EYEBROW = 22
R_LEFT_CORNER_EYEBROW = 23
R_RIGHT_CORNER_EYEBROW = 27

# Webcam Setup
cap = cv2.VideoCapture(0)

# CSV files
csv_file = open("lip_eyebrow_data.csv", mode="w", newline="")
csv_writer = csv.writer(csv_file)
csv_writer.writerow(["Frame", "Left Lip X", "Right Lip X", "Left Eyebrow X", "Right Eyebrow X", "Mask Status"])

# Data storage
frame_count, left_x, right_x, l_eyebrow_x, r_eyebrow_x, mask_status = [], [], [], [], [], []

# Matplotlib setup
plt.style.use('ggplot')
fig, axes = plt.subplots(4, 1)
lines = []

for ax in axes:
    line, = ax.plot([], [])
    lines.append(line)

axes[0].set_title('Lip Corner Movement Over Time')
axes[0].set_ylabel('X Position (pixels)')
axes[1].set_title('Left Eyebrow Movement Over Time')
axes[1].set_ylabel('X Position (pixels)')
axes[2].set_title('Right Eyebrow Movement Over Time')
axes[2].set_ylabel('X Position (pixels)')
axes[3].set_title('Mask Detection Over Time')
axes[3].set_ylabel('Mask Status (0/1)')
plt.tight_layout()

# Update plot
def update_plot(frame):
    ret, image = cap.read()
    if not ret:
        return lines

    image = cv2.flip(image, 1)
    rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    h, w, _ = image.shape
    results = face_mesh.process(rgb)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    lx, rx, lebx, rebx, current_mask_status = -1, -1, -1, -1, -1

    if results.multi_face_landmarks:
        landmarks = results.multi_face_landmarks[0].landmark
        lx = int(landmarks[LEFT_CORNER_LIP].x * w)
        rx = int(landmarks[RIGHT_CORNER_LIP].x * w)
        lebx = int((landmarks[L_LEFT_CORNER_EYEBROW].x + landmarks[L_RIGHT_CORNER_EYEBROW].x) / 2 * w)
        rebx = int((landmarks[R_LEFT_CORNER_EYEBROW].x + landmarks[R_RIGHT_CORNER_EYEBROW].x) / 2 * w)

    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
    for (x, y, w, h) in faces:
        face = gray[y:y+h, x:x+w]
        face = cv2.resize(face, (48, 48))
        face = np.expand_dims(face, axis=-1)
        face = face / 255.0
        face = np.expand_dims(face, axis=0)
        try:
            pred = model.predict(face)[0][0]
            current_mask_status = 1 if pred > 0.7 else 0
        except Exception as e:
            print(f"Prediction error: {e}")

    left_x.append(lx)
    right_x.append(rx)
    l_eyebrow_x.append(lebx)
    r_eyebrow_x.append(rebx)
    mask_status.append(current_mask_status)
    frame_count.append(len(frame_count))
    csv_writer.writerow([len(frame_count), lx, rx, lebx, rebx, current_mask_status])

    # Filter out invalid data
    valid_frames = [i for i, x in enumerate(left_x) if x != -1]
    if valid_frames:
        lines[0].set_data([frame_count[i] for i in valid_frames], [left_x[i] for i in valid_frames])
        lines[1].set_data([frame_count[i] for i in valid_frames], [l_eyebrow_x[i] for i in valid_frames])
        lines[2].set_data([frame_count[i] for i in valid_frames], [r_eyebrow_x[i] for i in valid_frames])
        lines[3].set_data([frame_count[i] for i in valid_frames], [mask_status[i] for i in valid_frames])

        for ax in axes:
            ax.relim()
            ax.autoscale_view()

    cv2.imshow("Combined Camera Feed", image)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        cap.release()
        cv2.destroyAllWindows()
        plt.close()
        csv_file.close()
        return lines

    return lines

ani = FuncAnimation(fig, update_plot, interval=50, cache_frame_data=False)
plt.show()