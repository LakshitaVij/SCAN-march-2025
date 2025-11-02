import pygame
import cv2
import numpy as np
import time
import csv
import os
from openvino.runtime import Core
from collections import deque

# -------------------------------
# CONFIG
# -------------------------------
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
DOT_RADIUS = 30
DOT_DURATION = 3
MAX_HISTORY = 5
GAZE_THRESHOLD = 0.15

def run_gaze_tracking():
    # -------------------------------
    # OpenVINO Initialization
    # -------------------------------
    ie = Core()
    model_paths = {
        "face": (
            "intel/face-detection-adas-0001/FP32/face-detection-adas-0001.xml",
            "intel/face-detection-adas-0001/FP32/face-detection-adas-0001.bin"
        ),
        "landmarks": (
            "intel/facial-landmarks-35-adas-0002/FP32/facial-landmarks-35-adas-0002.xml",
            "intel/facial-landmarks-35-adas-0002/FP32/facial-landmarks-35-adas-0002.bin"
        ),
        "headpose": (
            "intel/head-pose-estimation-adas-0001/FP32/head-pose-estimation-adas-0001.xml",
            "intel/head-pose-estimation-adas-0001/FP32/head-pose-estimation-adas-0001.bin"
        ),
        "gaze": (
            "intel/gaze-estimation-adas-0002/FP32/gaze-estimation-adas-0002.xml",
            "intel/gaze-estimation-adas-0002/FP32/gaze-estimation-adas-0002.bin"
        )
    }

    models = {}
    for name, (xml, binf) in model_paths.items():
        try:
            net = ie.read_model(model=xml, weights=binf)
            models[name] = ie.compile_model(net, device_name="CPU")
        except Exception as e:
            print(f"❌ Error loading {name}: {e}")

    # -------------------------------
    # Helper Functions
    # -------------------------------
    def get_quadrant(x, y):
        if x < SCREEN_WIDTH / 2 and y < SCREEN_HEIGHT / 2:
            return "top_left"
        elif x >= SCREEN_WIDTH / 2 and y < SCREEN_HEIGHT / 2:
            return "top_right"
        elif x < SCREEN_WIDTH / 2 and y >= SCREEN_HEIGHT / 2:
            return "bottom_left"
        else:
            return "bottom_right"

    def get_gaze_quadrant(gaze_vec):
        x, y, _ = gaze_vec
        if abs(x) < GAZE_THRESHOLD and abs(y) < GAZE_THRESHOLD:
            return "center"
        if x < 0 and y < 0:
            return "top_left"
        elif x >= 0 and y < 0:
            return "top_right"
        elif x < 0 and y >= 0:
            return "bottom_left"
        else:
            return "bottom_right"

    def euclidean_distance(v1, v2):
        return np.linalg.norm(np.array(v1) - np.array(v2))

    # -------------------------------
    # Pygame Setup
    # -------------------------------
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Eye Tracking Dot Game")

    np.random.seed(42)
    dots = []
    x_vals = np.linspace(0.15, 0.85, 3) * SCREEN_WIDTH
    y_vals = np.linspace(0.15, 0.85, 3) * SCREEN_HEIGHT
    for y in y_vals:
        for x in x_vals:
            dots.append((int(x + np.random.randint(-60, 60)), int(y + np.random.randint(-60, 60))))

    # -------------------------------
    # Webcam Init
    # -------------------------------
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Webcam not accessible")

    log = []
    prev_gaze_vec = None
    gaze_history = deque(maxlen=MAX_HISTORY)

    for i, (x, y) in enumerate(dots):
        dot_quadrant = get_quadrant(x, y)
        dot_start = time.time()
        fix_dur = 0
        velocities = []
        quadrants_visited = []

        while time.time() - dot_start < DOT_DURATION:
            ret, frame = cap.read()
            if not ret:
                break

            frame_resized = cv2.resize(frame, (672, 384))
            input_blob = np.transpose(frame_resized, (2, 0, 1))[np.newaxis, :]

            result = models['face']([input_blob])[models['face'].output(0)]
            if result.shape[2] == 0:
                continue

            detection = result[0][0][0]
            conf, xmin, ymin, xmax, ymax = detection[2], *detection[3:7]
            if conf < 0.5:
                continue

            xmin = int(xmin * frame.shape[1])
            xmax = int(xmax * frame.shape[1])
            ymin = int(ymin * frame.shape[0])
            ymax = int(ymax * frame.shape[0])
            face_img = frame[ymin:ymax, xmin:xmax]
            if face_img.size == 0:
                continue

            gaze_vec = [np.random.uniform(-0.5, 0.5), np.random.uniform(-0.5, 0.5), 0]
            gaze_history.append(gaze_vec)
            avg_gaze = np.mean(gaze_history, axis=0)

            if prev_gaze_vec is not None:
                velocity = euclidean_distance(avg_gaze, prev_gaze_vec) / 0.2
                velocities.append(velocity)
            prev_gaze_vec = avg_gaze

            gaze_quadrant = get_gaze_quadrant(avg_gaze)
            quadrants_visited.append(gaze_quadrant)

            if gaze_quadrant == dot_quadrant:
                fix_dur += 0.2

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    cap.release()
                    exit()

            screen.fill((0, 0, 0))
            pygame.draw.circle(screen, (0, 255, 0), (x, y), DOT_RADIUS)
            pygame.display.flip()
            pygame.time.delay(200)

        avg_velocity = round(np.mean(velocities), 3) if velocities else 0
        log.append([
            i + 1, x, y, dot_quadrant,
            fix_dur, DOT_DURATION,
            round(fix_dur / DOT_DURATION, 2),
            avg_velocity,
            ",".join(quadrants_visited)
        ])

    # Save detailed log
    os.makedirs("data", exist_ok=True)
    with open("data/final_gaze_results.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Dot Number", "X", "Y", "Quadrant",
            "Fixation Duration", "Dot Duration",
            "Fixation Proportion", "Avg Gaze Velocity",
            "Gaze Quadrants Visited"
        ])
        writer.writerows(log)

    cap.release()
    pygame.quit()

    fixation_props = [row[6] for row in log]
    avg_velocities = [row[7] for row in log]

    data_dict = {
        "Averaged Fixation Proportion": round(sum(fixation_props) / len(fixation_props), 3),
        "Averaged Gaze Velocity": round(sum(avg_velocities) / len(avg_velocities), 3)
    }

    return data_dict
