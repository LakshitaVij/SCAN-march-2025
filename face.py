import cv2
import csv
import numpy as np
import mediapipe as mp
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import os
import sys
import glob
from tensorflow.keras.models import load_model
import pandas as pd
import time
import builtins  # To keep the animation object in scope

# MediaPipe Face Mesh
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(static_image_mode=False, max_num_faces=1)

# Haar Cascade for mask detection
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

# Landmark indices
LEFT_CORNER_LIP = 61
RIGHT_CORNER_LIP = 291
L_LEFT_CORNER_EYEBROW = 18
L_RIGHT_CORNER_EYEBROW = 22
R_LEFT_CORNER_EYEBROW = 23
R_RIGHT_CORNER_EYEBROW = 27

def run_facial_tracking(duration_seconds=60):  # 15 minutes
    model_path = "mask_modell.keras"
    model = load_model(model_path)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Camera not detected at index 0. Try changing it.")
        sys.exit(1)

    csv_file = open("lip_eyebrow_data.csv", mode="w", newline="")
    csv_writer = csv.writer(csv_file)
    csv_writer.writerow(["Frame", "Left Lip X", "Right Lip X", "Left Eyebrow X", "Right Eyebrow X", "Mask Status"])

    frame_count, left_x, right_x, l_eyebrow_x, r_eyebrow_x, mask_status = [], [], [], [], [], []

    fig, axes = plt.subplots(4, 1)
    lines = [ax.plot([], [])[0] for ax in axes]
    titles = [
        'Lip Corner Movement Over Time',
        'Left Eyebrow Movement Over Time',
        'Right Eyebrow Movement Over Time',
        'Mask Detection Over Time'
    ]
    ylabels = ['X Position (px)', 'X Position (px)', 'X Position (px)', 'Mask (0/1)']
    for ax, title, ylabel in zip(axes, titles, ylabels):
        ax.set_title(title)
        ax.set_ylabel(ylabel)
    plt.tight_layout()

    start_time = time.time()

    def update_plot(frame_idx):
        if time.time() - start_time > duration_seconds:
            cap.release()
            cv2.destroyAllWindows()
            csv_file.close()
            plt.close()
            return lines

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
            lm = results.multi_face_landmarks[0].landmark
            lx = int(lm[LEFT_CORNER_LIP].x * w)
            rx = int(lm[RIGHT_CORNER_LIP].x * w)
            lebx = int((lm[L_LEFT_CORNER_EYEBROW].x + lm[L_RIGHT_CORNER_EYEBROW].x) / 2 * w)
            rebx = int((lm[R_LEFT_CORNER_EYEBROW].x + lm[R_RIGHT_CORNER_EYEBROW].x) / 2 * w)

        faces = face_cascade.detectMultiScale(gray, 1.1, 5)
        for (x, y, fw, fh) in faces:
            face = gray[y:y+fh, x:x+fw]
            try:
                face = cv2.resize(face, (48, 48)) / 255.0
                face = np.expand_dims(np.expand_dims(face, axis=-1), axis=0)
                pred = model.predict(face, verbose=0)[0][0]
                current_mask_status = 1 if pred > 0.7 else 0
            except Exception as e:
                print(f"Prediction error: {e}")

        frame_id = len(frame_count)
        frame_count.append(frame_id)
        left_x.append(lx)
        right_x.append(rx)
        l_eyebrow_x.append(lebx)
        r_eyebrow_x.append(rebx)
        mask_status.append(current_mask_status)
        csv_writer.writerow([frame_id, lx, rx, lebx, rebx, current_mask_status])

        valid = [i for i in range(len(left_x)) if left_x[i] != -1]
        if valid:
            lines[0].set_data([frame_count[i] for i in valid], [left_x[i] for i in valid])
            lines[1].set_data([frame_count[i] for i in valid], [l_eyebrow_x[i] for i in valid])
            lines[2].set_data([frame_count[i] for i in valid], [r_eyebrow_x[i] for i in valid])
            lines[3].set_data([frame_count[i] for i in valid], [mask_status[i] for i in valid])

            for ax in axes:
                ax.relim()
                ax.autoscale_view()

        elapsed = int(time.time() - start_time)
        remaining = max(0, duration_seconds - elapsed)
        cv2.putText(image, f"Time left: {remaining//60}:{remaining%60:02d}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)

        cv2.imshow("Camera Feed", image)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            cap.release()
            cv2.destroyAllWindows()
            csv_file.close()
            plt.close()
            return lines

        return lines


        # Save static plot
    valid = [i for i in range(len(left_x)) if left_x[i] != -1]
    if valid:
        fig, axes = plt.subplots(4, 1, figsize=(10, 8))
        axes[0].plot([frame_count[i] for i in valid], [left_x[i] for i in valid])
        axes[1].plot([frame_count[i] for i in valid], [l_eyebrow_x[i] for i in valid])
        axes[2].plot([frame_count[i] for i in valid], [r_eyebrow_x[i] for i in valid])
        axes[3].plot([frame_count[i] for i in valid], [mask_status[i] for i in valid])
        titles = ['Lip Corner Movement', 'Left Eyebrow Movement', 'Right Eyebrow Movement', 'Mask Detection']
        ylabels = ['X Position (px)', 'X Position (px)', 'X Position (px)', 'Mask (0/1)']
        for ax, title, ylabel in zip(axes, titles, ylabels):
            ax.set_title(title)
            ax.set_ylabel(ylabel)
        plt.tight_layout()
        plt.savefig("facial_tracking_summary.png")
        plt.close()


    cap.release()
    cv2.destroyAllWindows()
    csv_file.close()

    def safe_avg(lst):
        valid = [x for x in lst if x != -1]
        return sum(valid) / len(valid) if valid else 0

    valid_indices = [i for i in range(len(left_x)) if left_x[i] != -1 and right_x[i] != -1]
    lip_distance = safe_avg([abs(left_x[i] - right_x[i]) for i in valid_indices])
    avg_leb = safe_avg([l_eyebrow_x[i] for i in valid_indices])
    avg_reb = safe_avg([r_eyebrow_x[i] for i in valid_indices])
    avg_mask = safe_avg([mask_status[i] for i in valid_indices])

    return {
        "Facial - Avg mask probability": avg_mask,
        "Facial - Avg lip distance": lip_distance,
        "Facial - Avg left eyebrow X": avg_leb,
        "Facial - Avg right eyebrow X": avg_reb
    }

if __name__ == "__main__":
    csv_files = sorted(glob.glob("data/master_results_*.csv"), key=os.path.getmtime, reverse=True)
    if not csv_files:
        print("❌ No master CSV found in 'data/' folder.")
        sys.exit(1)

    master_csv_path = csv_files[0]
    print(f"✅ Detected latest master CSV: {master_csv_path}")

    data_dict = run_facial_tracking(60)

    df = pd.read_csv(master_csv_path)

if df.empty:
    print("⚠️ Master CSV exists but has no data rows. Skipping update.")
else:
    last_index = df.index[-1]
    for key, value in data_dict.items():
        if key in df.columns:
            df.at[last_index, key] = value
        else:
            print(f"⚠️ Column '{key}' not found in master CSV.")
    df.to_csv(master_csv_path, index=False)
    print("✅ Facial tracking results appended to master CSV.")


    for key, value in data_dict.items():
        if key in df.columns:
            df.at[last_index, key] = value
        else:
            print(f"⚠️ Column '{key}' not found in master CSV.")

    df.to_csv(master_csv_path, index=False)
    print("✅ Facial tracking results appended to master CSV.")
