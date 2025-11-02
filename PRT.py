import pygame
import cv2
import mediapipe as mp
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import csv
from collections import deque
import time
import sys

# --- GLOBAL WINDOW SETTINGS ---
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800

# --- HELPER FUNCTIONS ---
def wait_for_music():
    clock = pygame.time.Clock()
    while pygame.mixer.music.get_busy():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        clock.tick(30)

def fade_out(image_surface, screen, duration=500, steps=30):
    delay = duration // steps
    for alpha in np.linspace(0, 255, steps):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(int(alpha))
        screen.blit(image_surface, (0, 0))
        screen.blit(overlay, (0, 0))
        pygame.display.update()
        pygame.time.delay(delay)

def cvimage_to_pygame(cv_image):
    rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
    transposed = np.transpose(rgb_image, (1, 0, 2))
    return pygame.surfarray.make_surface(transposed)

def matplotlib_to_pygame(fig, size):
    fig.canvas.draw()
    w, h = fig.canvas.get_width_height()
    buf = np.frombuffer(fig.canvas.tostring_argb(), dtype=np.uint8)
    buf = buf.reshape((h, w, 4))
    rgb_image = buf[:, :, 1:4]
    rgb_image = cv2.resize(rgb_image, size)
    bgr_image = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)
    return cvimage_to_pygame(bgr_image)

def play_intro_video(screen):
    video_path = "assets/hand_tremor.mp4"
    audio_path = "assets/hand_tremor.mp3"

    print("[DEBUG] Opening intro video:", video_path)
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("[ERROR] Could not open video.")
        return

    try:
        pygame.mixer.music.load(audio_path)
        print("[DEBUG] Loaded audio:", audio_path)
    except Exception as e:
        print(f"[ERROR] Error loading audio: {e}")
        pygame.quit()
        return

    pygame.mixer.music.play()
    clock = pygame.time.Clock()
    margin = 20
    avail_width = WINDOW_WIDTH - 2 * margin
    avail_height = WINDOW_HEIGHT - 2 * margin

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[DEBUG] End of intro video reached.")
            break

        frame_h, frame_w = frame.shape[:2]
        scale_factor = min(avail_width / frame_w, avail_height / frame_h)
        new_w = int(frame_w * scale_factor)
        new_h = int(frame_h * scale_factor)
        frame_resized = cv2.resize(frame, (new_w, new_h))

        video_surface = cvimage_to_pygame(frame_resized)
        screen.fill((0, 0, 0))
        pos_x = margin + (avail_width - new_w) // 2
        pos_y = margin + (avail_height - new_h) // 2
        screen.blit(video_surface, (pos_x, pos_y))
        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        clock.tick(30)

    cap.release()
    wait_for_music()
    last_frame = screen.copy()
    fade_out(last_frame, screen, duration=500, steps=30)
    print("[DEBUG] Intro video phase complete.")

def combined_game_loop(duration, screen):
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    print("[DEBUG] Opening camera at index 1 (default/integrated)...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[❌ ERROR] Camera at index 1 could not be opened.")
        return False

    tremor_csv = open("data/Hand_Tremor.csv", mode="w", newline="")
    tremor_writer = csv.writer(tremor_csv)
    tremor_writer.writerow(["Timestamp", "X-Amplitude", "Y-Amplitude"])

    pill_csv = open("data/Pill_Rolling_Tremor.csv", mode="w", newline="")
    pill_writer = csv.writer(pill_csv)
    pill_writer.writerow(["Timestamp", "Average Thumb-Index Distance"])

    distance_values = deque(maxlen=100)
    x_positions = []
    y_positions = []
    x_amplitude_values = deque(maxlen=100)
    y_amplitude_values = deque(maxlen=100)

    fig_distance, ax_distance = plt.subplots(figsize=(5, 2.5))
    line_distance, = ax_distance.plot([], [], 'g-', label="Thumb-Index Distance")
    ax_distance.set_xlim(0, 100)
    ax_distance.set_ylim(0, 1)
    ax_distance.set_title("Thumb-Index Distance")
    ax_distance.set_xlabel("Frame")
    ax_distance.set_ylabel("Distance")
    ax_distance.legend()

    fig_tremor, ax_tremor = plt.subplots(figsize=(5, 2.5))
    line_x, = ax_tremor.plot([], [], 'b-', label="X-Axis Amplitude")
    line_y, = ax_tremor.plot([], [], 'r-', label="Y-Axis Amplitude")
    ax_tremor.set_xlim(0, 100)
    ax_tremor.set_ylim(0, 1)
    ax_tremor.set_title("Hand Tremor Amplitude")
    ax_tremor.set_xlabel("Frame")
    ax_tremor.set_ylabel("Amplitude")
    ax_tremor.legend()

    def update_distance_plot():
        if distance_values:
            line_distance.set_ydata(distance_values)
            line_distance.set_xdata(range(len(distance_values)))
            ax_distance.set_xlim(max(0, len(distance_values) - 100), len(distance_values))
            max_val = max(distance_values) if distance_values else 1
            ax_distance.set_ylim(0, max_val + 0.1)
        fig_distance.canvas.draw()

    def update_tremor_plot():
        if x_amplitude_values and y_amplitude_values:
            line_x.set_ydata(x_amplitude_values)
            line_x.set_xdata(range(len(x_amplitude_values)))
            line_y.set_ydata(y_amplitude_values)
            line_y.set_xdata(range(len(y_amplitude_values)))
            ax_tremor.set_xlim(max(0, len(x_amplitude_values) - 100), len(x_amplitude_values))
            max_amp = max(max(x_amplitude_values, default=0), max(y_amplitude_values, default=0))
            ax_tremor.set_ylim(0, max_amp + 0.1)
        fig_tremor.canvas.draw()

    start_time = time.time()
    clock = pygame.time.Clock()
    CAMERA_SIZE = (550, 400)
    GRAPH_SIZE = (550, 200)
    GAP = 50
    composite_width = CAMERA_SIZE[0] + GAP + GRAPH_SIZE[0]
    composite_height = CAMERA_SIZE[1]

    hands = mp_hands.Hands(min_detection_confidence=0.5, min_tracking_confidence=0.5)

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] No frame received from webcam.")
            break

        elapsed = time.time() - start_time
        if elapsed >= duration:
            print(f"[INFO] {duration} seconds elapsed. Exiting loop.")
            break

        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
                index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
                distance = np.sqrt((thumb_tip.x - index_tip.x) ** 2 + (thumb_tip.y - index_tip.y) ** 2)
                distance_values.append(distance)
                if distance_values:
                    avg_distance = round(sum(distance_values) / len(distance_values), 4)
                    timestamp = round(time.time() - start_time, 2)
                    pill_writer.writerow([timestamp, avg_distance])

                wrist = hand_landmarks.landmark[mp_hands.HandLandmark.WRIST]
                x_positions.append(wrist.x)
                y_positions.append(wrist.y)
                if len(x_positions) > 20:
                    x_positions.pop(0)
                    y_positions.pop(0)
                    x_amp = round(max(x_positions) - min(x_positions), 4)
                    y_amp = round(max(y_positions) - min(y_positions), 4)
                    x_amplitude_values.append(x_amp)
                    y_amplitude_values.append(y_amp)
                    timestamp = round(time.time() - start_time, 2)
                    tremor_writer.writerow([timestamp, x_amp, y_amp])

        update_distance_plot()
        update_tremor_plot()
        distance_surface = matplotlib_to_pygame(fig_distance, GRAPH_SIZE)
        tremor_surface = matplotlib_to_pygame(fig_tremor, GRAPH_SIZE)
        frame_resized = cv2.resize(frame, CAMERA_SIZE)
        camera_surface = cvimage_to_pygame(frame_resized)

        composite_surface = pygame.Surface((composite_width, composite_height))
        composite_surface.fill((255, 255, 255))
        composite_surface.blit(camera_surface, (0, 0))
        composite_surface.blit(distance_surface, (CAMERA_SIZE[0] + GAP, 0))
        composite_surface.blit(tremor_surface, (CAMERA_SIZE[0] + GAP, GRAPH_SIZE[1]))

        screen.fill((0, 0, 0))
        comp_x = (WINDOW_WIDTH - composite_width) // 2
        comp_y = (WINDOW_HEIGHT - composite_height) // 2
        screen.blit(composite_surface, (comp_x, comp_y))
        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        clock.tick(30)

    cap.release()
    hands.close()
    plt.close(fig_distance)
    plt.close(fig_tremor)
    tremor_csv.close()
    pill_csv.close()
    fig_distance.savefig("Plots/thumb_index_distance_plot.png")
    fig_tremor.savefig("Plots/hand_tremor_amplitude_plot.png")

    avg_distance = round(sum(distance_values) / len(distance_values), 4) if distance_values else 0
    avg_x_amp = round(sum(x_amplitude_values) / len(x_amplitude_values), 4) if x_amplitude_values else 0
    avg_y_amp = round(sum(y_amplitude_values) / len(y_amplitude_values), 4) if y_amplitude_values else 0

    data_dict = {
        "HandTremor - Avg Thumb-Index Distance": avg_distance,
        "HandTremor - Avg X-Amplitude": avg_x_amp,
        "HandTremor - Avg Y-Amplitude": avg_y_amp
    }

    print("[DEBUG] Returning data_dict:", data_dict)
    return data_dict

def main():
    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Combined Hand Analysis")
    print("[DEBUG] Pygame initialized and main window created.")

    play_intro_video(screen)
    result = combined_game_loop(duration=30, screen=screen)
    print(f"[INFO] Combined game ended. Returning: {result}")
    return result

if __name__ == "__main__":
    main()
