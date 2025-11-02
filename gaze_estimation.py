import cv2
import numpy as np
import time
import csv
import pygame
import matplotlib.pyplot as plt
import random
import os
import pandas as pd
import json
from openvino.runtime import Core

# -------------------------------
# Configuration & Setup
# -------------------------------
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
MARGIN = 100               # margin for random targets
TOLERANCE_RADIUS = 250     # pixels: target zone radius
FIXATION_PERIOD = 3.0      # seconds for fixation measurement in saccadic task
CALIBRATION_FILE = "calibration.json"

# -------------------------------
# Load Calibration Data
# -------------------------------
def load_calibration(filename=CALIBRATION_FILE):
    if os.path.exists(filename):
        with open(filename, "r") as f:
            calib = json.load(f)
        print(f"Calibration data loaded from {filename}")
        return calib
    else:
        print("Calibration file not found. Using default values.")
        return {"min_x": -1, "min_y": -1, "max_x": 1, "max_y": 1}

global_calib = load_calibration()
min_x = global_calib.get("min_x", -1)
min_y = global_calib.get("min_y", -1)
max_x = global_calib.get("max_x", 1)
max_y = global_calib.get("max_y", 1)

# -------------------------------
# OpenVINO Model Setup
# -------------------------------
ie = Core()

# Face detection model
face_detection_model_xml = "intel/face-detection-adas-0001/FP32/face-detection-adas-0001.xml"
face_detection_model_bin = "intel/face-detection-adas-0001/FP32/face-detection-adas-0001.bin"
face_detection_model = ie.read_model(model=face_detection_model_xml, weights=face_detection_model_bin)
face_detection_compiled = ie.compile_model(face_detection_model, device_name="CPU")

# Facial landmarks model
landmarks_model_xml = "intel/facial-landmarks-35-adas-0002/FP32/facial-landmarks-35-adas-0002.xml"
landmarks_model_bin = "intel/facial-landmarks-35-adas-0002/FP32/facial-landmarks-35-adas-0002.bin"
landmarks_model = ie.read_model(model=landmarks_model_xml, weights=landmarks_model_bin)
landmarks_compiled = ie.compile_model(landmarks_model, device_name="CPU")

# Head pose estimation model
headpose_model_xml = "intel/head-pose-estimation-adas-0001/FP32/head-pose-estimation-adas-0001.xml"
headpose_model_bin = "intel/head-pose-estimation-adas-0001/FP32/head-pose-estimation-adas-0001.bin"
headpose_model = ie.read_model(model=headpose_model_xml, weights=headpose_model_bin)
headpose_compiled = ie.compile_model(headpose_model, device_name="CPU")

# Gaze estimation model
gaze_model_xml = "intel/gaze-estimation-adas-0002/FP32/gaze-estimation-adas-0002.xml"
gaze_model_bin = "intel/gaze-estimation-adas-0002/FP32/gaze-estimation-adas-0002.bin"
gaze_model = ie.read_model(model=gaze_model_xml, weights=gaze_model_bin)
gaze_compiled = ie.compile_model(gaze_model, device_name="CPU")

# -------------------------------
# Helper Functions for Preprocessing & Inference
# -------------------------------
def preprocess_input(image, height, width):
    img = cv2.resize(image, (width, height))
    img = img.transpose((2, 0, 1))  # from HWC to CHW
    return np.expand_dims(img, axis=0)

def face_detection_infer(frame):
    input_blob = preprocess_input(frame, 384, 672)
    outputs = face_detection_compiled([input_blob])
    detections = outputs[next(iter(outputs))]
    h, w = frame.shape[:2]
    boxes = []
    for detection in detections[0][0]:
        if detection[2] > 0.5:
            x_min = int(detection[3] * w)
            y_min = int(detection[4] * h)
            x_max = int(detection[5] * w)
            y_max = int(detection[6] * h)
            boxes.append((x_min, y_min, x_max, y_max))
    return boxes

def get_eye_crops(face_frame, landmarks):
    left_eye_x = int(landmarks[0][0] * face_frame.shape[1])
    left_eye_y = int(landmarks[0][1] * face_frame.shape[0])
    right_eye_x = int(landmarks[1][0] * face_frame.shape[1])
    right_eye_y = int(landmarks[1][1] * face_frame.shape[0])
    size = 60  # eye patch size
    lx1, ly1 = left_eye_x - size // 2, left_eye_y - size // 2
    rx1, ry1 = right_eye_x - size // 2, right_eye_y - size // 2
    left_eye_img = face_frame[max(ly1, 0):ly1 + size, max(lx1, 0):lx1 + size]
    right_eye_img = face_frame[max(ry1, 0):ry1 + size, max(rx1, 0):rx1 + size]
    return left_eye_img, right_eye_img

def map_gaze_to_screen_calibrated(gaze_vector):
    gx, gy = gaze_vector[0], gaze_vector[1]
    gx = max(min(gx, max_x), min_x)
    gy = max(min(gy, max_y), min_y)
    x_norm = (gx - min_x) / (max_x - min_x) if max_x != min_x else 0.5
    y_norm = (gy - min_y) / (max_y - min_y) if max_y != min_y else 0.5
    def compress_edges(norm_val, k=2.0):
        return 0.5 + np.tanh((norm_val - 0.5) * k) / (2 * np.tanh(0.5 * k))
    x_comp = compress_edges(x_norm, k=2.0)
    y_comp = compress_edges(y_norm, k=2.0)
    screen_x = int(x_comp * SCREEN_WIDTH)
    screen_y = int((1 - y_comp) * SCREEN_HEIGHT)  # invert y-axis
    return np.array([screen_x, screen_y])

# -------------------------------
# Smoothing Functions
# -------------------------------
ema_gaze = None
def update_ema(new_val, smoothing_factor=0.1):
    global ema_gaze
    if ema_gaze is None:
        ema_gaze = new_val
    else:
        ema_gaze = smoothing_factor * new_val + (1 - smoothing_factor) * ema_gaze
    return ema_gaze

class KalmanFilter:
    def __init__(self, dt=0.033):
        self.dt = dt
        self.F = np.array([[1, 0, dt, 0],
                           [0, 1, 0, dt],
                           [0, 0, 1,  0],
                           [0, 0, 0,  1]], dtype=np.float32)
        self.H = np.array([[1, 0, 0, 0],
                           [0, 1, 0, 0]], dtype=np.float32)
        self.P = np.eye(4, dtype=np.float32) * 1000
        self.Q = np.eye(4, dtype=np.float32) * 0.1
        self.R = np.eye(2, dtype=np.float32) * 20
        self.x = np.zeros((4, 1), dtype=np.float32)
    def predict(self):
        self.x = self.F @ self.x
        self.P = self.F @ self.P @ self.F.T + self.Q
        return self.x
    def update(self, z):
        z = z.reshape(2, 1)
        y = z - self.H @ self.x
        S = self.H @ self.P @ self.H.T + self.R
        K = self.P @ self.H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        I = np.eye(self.F.shape[0])
        self.P = (I - K @ self.H) @ self.P
        return self.x

kalman_filter = KalmanFilter(dt=0.033)
median_window = []
MEDIAN_WINDOW_SIZE = 5
def update_median(new_val):
    median_window.append(new_val)
    if len(median_window) > MEDIAN_WINDOW_SIZE:
        del median_window[0]
    return np.median(np.array(median_window), axis=0)

# -------------------------------
# Pygame Setup and Instruction Functions
# -------------------------------
pygame.init()
window = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Gaze Experiment")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 45)

def show_instructions(text_lines):
    """Display instructions at the center of the screen with neat, legible text."""
    window.fill((0, 0, 0))
    # Render each line and calculate total height for vertical centering.
    rendered_lines = []
    total_height = 0
    for line in text_lines:
        text_surface = font.render(line, True, (255, 255, 255))
        rendered_lines.append(text_surface)
        total_height += text_surface.get_height() + 10
    start_y = (SCREEN_HEIGHT - total_height) // 2
    for text_surface in rendered_lines:
        x = (SCREEN_WIDTH - text_surface.get_width()) // 2
        window.blit(text_surface, (x, start_y))
        start_y += text_surface.get_height() + 10
    pygame.display.update()
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
                waiting = False
            elif event.type == pygame.QUIT:
                pygame.quit()
                exit()
        clock.tick(30)

def draw_background(surface):
    surface.fill((0, 0, 0))

def draw_target(surface, pos, color=(255, 0, 0), radius=20):
    pygame.draw.circle(surface, color, pos, radius)

# -------------------------------
# Saccadic Task
# -------------------------------
def run_saccadic_task(cap):
    # Updated instructions for Saccadic Task:
    saccadic_instructions = [
        "Saccadic Task:",
        "Move your head and eyes wherever the red dot moves,",
        "and please look at the red dot carefully.",
        "Press space bar to begin."
    ]
    show_instructions(saccadic_instructions)
    saccadic_targets = []
    for _ in range(5):
        x = random.randint(MARGIN, SCREEN_WIDTH - MARGIN)
        y = random.randint(MARGIN, SCREEN_HEIGHT - MARGIN)
        saccadic_targets.append((x, y))
    saccadic_data = []
    print("Starting Saccadic Task. Press ESC to exit.")
    trial = 0
    prev_gaze = np.array([SCREEN_WIDTH//2, SCREEN_HEIGHT//2])
    while trial < len(saccadic_targets):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                trial = len(saccadic_targets)
                break
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                trial = len(saccadic_targets)
                break
        current_target = saccadic_targets[trial]
        preview_start = time.time()
        while time.time() - preview_start < 1:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    trial = len(saccadic_targets)
                    break
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    trial = len(saccadic_targets)
                    break
            draw_background(window)
            draw_target(window, current_target, color=(255, 0, 0))
            pygame.display.update()
            clock.tick(30)
        target_onset_time = time.time()
        fixation_acquired = False
        while True:
            if time.time() - target_onset_time >= 15:
                print("Timeout: target not identified within 15 seconds, moving to next target.")
                saccadic_data.append({
                    "trial": trial + 1,
                    "target_x": current_target[0],
                    "target_y": current_target[1],
                    "target_onset": target_onset_time,
                    "fixation_start": None,
                    "latency": 15,
                    "fixation_x": None,
                    "fixation_y": None,
                    "accuracy": None
                })
                trial += 1
                break
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    fixation_acquired = True
                    break
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    fixation_acquired = True
                    break
            ret, frame = cap.read()
            if not ret:
                continue
            frame = cv2.flip(frame, 1)
            boxes = face_detection_infer(frame)
            current_gaze_screen = np.array([SCREEN_WIDTH//2, SCREEN_HEIGHT//2])
            if boxes:
                x_min, y_min, x_max, y_max = boxes[0]
                face_crop = frame[y_min:y_max, x_min:x_max]
                lmk_input = preprocess_input(face_crop, 60, 60)
                lmk_output = landmarks_compiled([lmk_input])
                lmk_result = lmk_output[next(iter(lmk_output))].reshape(-1, 2)
                hp_input = preprocess_input(face_crop, 60, 60)
                hp_output = headpose_compiled([hp_input])
                yaw   = hp_output["angle_y_fc"][0][0]
                pitch = hp_output["angle_p_fc"][0][0]
                roll  = hp_output["angle_r_fc"][0][0]
                left_eye_img, right_eye_img = get_eye_crops(face_crop, lmk_result)
                if left_eye_img.size and right_eye_img.size:
                    left_eye_input  = preprocess_input(left_eye_img, 60, 60)
                    right_eye_input = preprocess_input(right_eye_img, 60, 60)
                    head_pose_array = np.array([[yaw, pitch, roll]], dtype=np.float32)
                    gaze_output = gaze_compiled({
                        "left_eye_image": left_eye_input,
                        "right_eye_image": right_eye_input,
                        "head_pose_angles": head_pose_array
                    })
                    gaze_vector = gaze_output["gaze_vector"][0]
                    raw_gaze_screen = map_gaze_to_screen_calibrated(gaze_vector)
                    ema_output = update_ema(raw_gaze_screen, smoothing_factor=0.1)
                    curr_time = time.time()
                    dt = curr_time - target_onset_time if curr_time - target_onset_time > 0 else 0.033
                    kalman_filter.F[0, 2] = dt
                    kalman_filter.F[1, 3] = dt
                    kalman_filter.predict()
                    kalman_state = kalman_filter.update(raw_gaze_screen)
                    kalman_output = np.array([kalman_state[0, 0], kalman_state[1, 0]])
                    hybrid_output = (ema_output + kalman_output) / 2.0
                    median_output = update_median(hybrid_output)
                    current_gaze_screen = median_output
                    current_gaze_screen = np.clip(current_gaze_screen, [0, 0], [SCREEN_WIDTH, SCREEN_HEIGHT])
            draw_background(window)
            draw_target(window, current_target, color=(255, 0, 0))
            # CHANGE: Gaze dot color changed from blue (0, 0, 255) to black (0, 0, 0)
            pygame.draw.circle(window, (0, 0, 0), (int(current_gaze_screen[0]), int(current_gaze_screen[1])), 10)
            pygame.display.update()
            clock.tick(30)
            distance = np.linalg.norm(current_gaze_screen - np.array(current_target))
            if (not fixation_acquired) and (distance <= TOLERANCE_RADIUS):
                fixation_acquired = True
                fixation_start_time = time.time()
                saccadic_latency = fixation_start_time - target_onset_time
                min_distance = distance
                fixation_end = fixation_start_time + FIXATION_PERIOD
                while time.time() < fixation_end:
                    for event in pygame.event.get():
                        if event.type == pygame.QUIT:
                            fixation_end = time.time()
                            break
                        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                            fixation_end = time.time()
                            break
                    ret, frame = cap.read()
                    if not ret:
                        continue
                    frame = cv2.flip(frame, 1)
                    boxes = face_detection_infer(frame)
                    if boxes:
                        x_min, y_min, x_max, y_max = boxes[0]
                        face_crop = frame[y_min:y_max, x_min:x_max]
                        lmk_input = preprocess_input(face_crop, 60, 60)
                        lmk_output = landmarks_compiled([lmk_input])
                        lmk_result = lmk_output[next(iter(lmk_output))].reshape(-1, 2)
                        hp_input = preprocess_input(face_crop, 60, 60)
                        hp_output = headpose_compiled([hp_input])
                        yaw   = hp_output["angle_y_fc"][0][0]
                        pitch = hp_output["angle_p_fc"][0][0]
                        roll  = hp_output["angle_r_fc"][0][0]
                        left_eye_img, right_eye_img = get_eye_crops(face_crop, lmk_result)
                        if left_eye_img.size and right_eye_img.size:
                            left_eye_input  = preprocess_input(left_eye_img, 60, 60)
                            right_eye_input = preprocess_input(right_eye_img, 60, 60)
                            head_pose_array = np.array([[yaw, pitch, roll]], dtype=np.float32)
                            gaze_output = gaze_compiled({
                                "left_eye_image": left_eye_input,
                                "right_eye_image": right_eye_input,
                                "head_pose_angles": head_pose_array
                            })
                            gaze_vector = gaze_output["gaze_vector"][0]
                            raw_gaze_screen = map_gaze_to_screen_calibrated(gaze_vector)
                            ema_output = update_ema(raw_gaze_screen, smoothing_factor=0.1)
                            curr_time = time.time()
                            dt = curr_time - fixation_start_time if curr_time - fixation_start_time > 0 else 0.033
                            kalman_filter.F[0, 2] = dt
                            kalman_filter.F[1, 3] = dt
                            kalman_filter.predict()
                            kalman_state = kalman_filter.update(raw_gaze_screen)
                            kalman_output = np.array([kalman_state[0, 0], kalman_state[1, 0]])
                            hybrid_output = (ema_output + kalman_output) / 2.0
                            median_output = update_median(hybrid_output)
                            current_gaze_screen = median_output
                            current_gaze_screen = np.clip(current_gaze_screen, [0, 0], [SCREEN_WIDTH, SCREEN_HEIGHT])
                            distance = np.linalg.norm(current_gaze_screen - np.array(current_target))
                            if distance < min_distance:
                                min_distance = distance
                    draw_background(window)
                    draw_target(window, current_target, color=(255, 0, 0))
                    # CHANGE: Gaze dot color changed from blue (0, 0, 255) to black (0, 0, 0)
                    pygame.draw.circle(window, (0, 0, 0), (int(current_gaze_screen[0]), int(current_gaze_screen[1])), 10)
                    pygame.display.update()
                    clock.tick(30)
                saccadic_data.append({
                    "trial": trial + 1,
                    "target_x": current_target[0],
                    "target_y": current_target[1],
                    "target_onset": target_onset_time,
                    "fixation_start": fixation_start_time,
                    "latency": saccadic_latency,
                    "fixation_x": current_gaze_screen[0],
                    "fixation_y": current_gaze_screen[1],
                    "accuracy": min_distance
                })
                trial += 1
                break
    return saccadic_data

# -------------------------------
# Smooth Pursuit Task
# -------------------------------
def run_pursuit_task(cap):
    # Updated instructions for Smooth Pursuit Task:
    pursuit_instructions = [
        "Smooth Pursuit Task:",
        "Move your head and eyes in the direction the red dot moves.",
        "Press any key to begin."
    ]
    show_instructions(pursuit_instructions)
    pursuit_duration = 10  # seconds
    pursuit_start_time = time.time()
    pursuit_data = []
    pursuit_interval = 2   # seconds between new random targets
    prev_pursuit_target = (SCREEN_WIDTH//2, SCREEN_HEIGHT//2)
    next_target_time = pursuit_start_time + pursuit_interval
    current_pursuit_target = prev_pursuit_target

    def interpolate_target(t, t0, t1, start, end):
        ratio = (t - t0) / (t1 - t0) if t1 != t0 else 1.0
        x = start[0] + ratio * (end[0] - start[0])
        y = start[1] + ratio * (end[1] - start[1])
        return (int(x), int(y))

    prev_gaze = np.array([SCREEN_WIDTH//2, SCREEN_HEIGHT//2])
    prev_time_frame = time.time()

    while time.time() - pursuit_start_time < pursuit_duration:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                break
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                break
        t_now = time.time()
        if t_now >= next_target_time:
            prev_pursuit_target = current_pursuit_target
            current_pursuit_target = (random.randint(MARGIN, SCREEN_WIDTH - MARGIN),
                                      random.randint(MARGIN, SCREEN_HEIGHT - MARGIN))
            next_target_time = t_now + pursuit_interval
        interp_target = interpolate_target(t_now, t_now - (t_now - pursuit_start_time) % pursuit_interval,
                                           next_target_time, prev_pursuit_target, current_pursuit_target)
        ret, frame = cap.read()
        if not ret:
            continue
        frame = cv2.flip(frame, 1)
        boxes = face_detection_infer(frame)
        current_gaze_screen = np.array([SCREEN_WIDTH//2, SCREEN_HEIGHT//2])
        if boxes:
            x_min, y_min, x_max, y_max = boxes[0]
            face_crop = frame[y_min:y_max, x_min:x_max]
            lmk_input = preprocess_input(face_crop, 60, 60)
            lmk_output = landmarks_compiled([lmk_input])
            lmk_result = lmk_output[next(iter(lmk_output))].reshape(-1, 2)
            hp_input = preprocess_input(face_crop, 60, 60)
            hp_output = headpose_compiled([hp_input])
            yaw   = hp_output["angle_y_fc"][0][0]
            pitch = hp_output["angle_p_fc"][0][0]
            roll  = hp_output["angle_r_fc"][0][0]
            left_eye_img, right_eye_img = get_eye_crops(face_crop, lmk_result)
            if left_eye_img.size and right_eye_img.size:
                left_eye_input = preprocess_input(left_eye_img, 60, 60)
                right_eye_input = preprocess_input(right_eye_img, 60, 60)
                head_pose_array = np.array([[yaw, pitch, roll]], dtype=np.float32)
                gaze_output = gaze_compiled({
                    "left_eye_image": left_eye_input,
                    "right_eye_image": right_eye_input,
                    "head_pose_angles": head_pose_array
                })
                gaze_vector = gaze_output["gaze_vector"][0]
                raw_gaze_screen = map_gaze_to_screen_calibrated(gaze_vector)
                ema_output = update_ema(raw_gaze_screen, smoothing_factor=0.1)
                curr_time = time.time()
                dt = curr_time - prev_time_frame if curr_time - prev_time_frame > 0 else 0.033
                prev_time_frame = curr_time
                kalman_filter.F[0, 2] = dt
                kalman_filter.F[1, 3] = dt
                kalman_filter.predict()
                kalman_state = kalman_filter.update(raw_gaze_screen)
                kalman_output = np.array([kalman_state[0,0], kalman_state[1,0]])
                hybrid_output = (ema_output + kalman_output) / 2.0
                median_output = update_median(hybrid_output)
                current_gaze_screen = median_output
                current_gaze_screen = np.clip(current_gaze_screen, [0, 0], [SCREEN_WIDTH, SCREEN_HEIGHT])
                velocity = np.linalg.norm(current_gaze_screen - prev_gaze) / dt if dt > 0 else 0
                prev_gaze = current_gaze_screen.copy()
                pursuit_data.append({
                    "timestamp": curr_time,
                    "target_x": interp_target[0],
                    "target_y": interp_target[1],
                    "gaze_x": current_gaze_screen[0],
                    "gaze_y": current_gaze_screen[1],
                    "velocity": velocity
                })
        draw_background(window)
        draw_target(window, interp_target, color=(255, 0, 0))
        # CHANGE: Gaze dot color changed from blue (0, 0, 255) to black (0, 0, 0)
        pygame.draw.circle(window, (0, 0, 0), (int(current_gaze_screen[0]), int(current_gaze_screen[1])), 10)
        pygame.display.update()
        clock.tick(30)
    return pursuit_data

# -------------------------------
# Main Experiment Function
# -------------------------------
def run_gaze_experiment():
    """
    Loads calibration results from CALIBRATION_FILE, then immediately runs the saccadic and smooth pursuit tasks.
    Saves the collected data (CSV) and generates plots.
    Returns True on successful completion.
    """
    global min_x, min_y, max_x, max_y, global_calib
    calib_results = load_calibration()
    global_calib = calib_results
    min_x = calib_results.get("min_x", -1)
    min_y = calib_results.get("min_y", -1)
    max_x = calib_results.get("max_x", 1)
    max_y = calib_results.get("max_y", 1)
    print("Using calibration:", global_calib)
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Camera not available.")
        return False

    # Run Saccadic Task
    saccadic_data = run_saccadic_task(cap)
    # Run Smooth Pursuit Task
    pursuit_data = run_pursuit_task(cap)
    cap.release()
    pygame.quit()

    # -------------------------------
    # Save Data to CSV Files
    # -------------------------------
    os.makedirs("data", exist_ok=True)
    saccadic_filename = os.path.join("data", "saccadic_task.csv")
    with open(saccadic_filename, "w", newline="") as f:
        fieldnames = ["trial", "target_x", "target_y", "target_onset",
                      "fixation_start", "latency", "fixation_x", "fixation_y", "accuracy"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in saccadic_data:
            writer.writerow(row)
    print("Saccadic task data saved to", saccadic_filename)

    pursuit_filename = os.path.join("data", "pursuit_task.csv")
    with open(pursuit_filename, "w", newline="") as f:
        fieldnames = ["timestamp", "target_x", "target_y", "gaze_x", "gaze_y", "velocity"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in pursuit_data:
            writer.writerow(row)
    print("Pursuit task data saved to", pursuit_filename)

    # -------------------------------
    # Generate Plots
    # -------------------------------
    saccadic_df = pd.read_csv(saccadic_filename)
    pursuit_df = pd.read_csv(pursuit_filename)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    axes[0, 0].hist(saccadic_df["latency"], bins=10, edgecolor='black')
    axes[0, 0].set_title("Saccadic Latency Distribution")
    axes[0, 0].set_xlabel("Saccadic Latency (s)")
    axes[0, 0].set_ylabel("Frequency")
    axes[0, 1].plot(saccadic_df["trial"], saccadic_df["accuracy"], marker='o', color='blue')
    axes[0, 1].set_title("Saccadic Accuracy Over Trials")
    axes[0, 1].set_xlabel("Trial")
    axes[0, 1].set_ylabel("Accuracy (pixels)")
    pursuit_df["time"] = pursuit_df["timestamp"] - pursuit_df["timestamp"].iloc[0]
    axes[1, 0].plot(pursuit_df["time"], pursuit_df["target_y"], 'r-', label='Ideal')
    axes[1, 0].plot(pursuit_df["time"], pursuit_df["gaze_y"], 'k--', label='Actual')
    axes[1, 0].set_title("Smooth Pursuit Tracking")
    axes[1, 0].set_xlabel("Time (s)")
    axes[1, 0].set_ylabel("Eye Position (pixels)")
    axes[1, 0].legend()
    axes[1, 1].boxplot(pursuit_df["velocity"].dropna())
    axes[1, 1].set_title("Eye Movement Velocity Distribution")
    axes[1, 1].set_ylabel("Velocity (pixels/s)")
    plt.tight_layout()
    os.makedirs("Plots", exist_ok=True)
    plt.savefig(os.path.join("Plots", "gaze_metrics_plot.png"))
    plt.close(fig)
    print("Plot saved to 'Plots/gaze_metrics_plot.png'")

    # Append average metrics to CSV
    avg_latency = saccadic_df["latency"].mean()
    avg_accuracy = saccadic_df["accuracy"].mean()
    avg_velocity = pursuit_df["velocity"].mean()
    new_row = {
        "timestamp": time.time(),
        "avg_latency": avg_latency,
        "avg_accuracy": avg_accuracy,
        "avg_velocity": avg_velocity
    }
    averages_file = os.path.join("data", "average_Saccadic_metrics.csv")
    file_exists = os.path.exists(averages_file)
    with open(averages_file, 'w', newline='') as f:
        fieldnames = ["timestamp", "avg_latency", "avg_accuracy", "avg_velocity"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writeheader()
        writer.writerow(new_row)
    print("Averages updated in", averages_file)

    return True

if __name__ == "__main__":
    result = run_gaze_experiment()
    print("Gaze Experiment Completed:", result)
