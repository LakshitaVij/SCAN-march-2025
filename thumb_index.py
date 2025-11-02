import pygame
import cv2
import mediapipe as mp
import numpy as np

# 1) Force a non-interactive backend for Matplotlib
import matplotlib
matplotlib.use("Agg")  # Must be set before importing pyplot
import matplotlib.pyplot as plt
from collections import deque
import time
import os
import sys

WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800

# Utility functions

def wait_for_music():
    clock = pygame.time.Clock()
    while pygame.mixer.music.get_busy():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        clock.tick(30)


def fade_out(image, screen, duration=500, steps=30):
    delay = duration // steps
    for alpha in np.linspace(0, 255, steps):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(int(alpha))
        screen.blit(image, (0, 0))
        screen.blit(overlay, (0, 0))
        pygame.display.update()
        pygame.time.delay(delay)


def cvimage_to_pygame(cv_image):
    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
    # Transpose so shape is (width, height, channels)
    transposed = np.transpose(rgb_image, (1, 0, 2))
    return pygame.surfarray.make_surface(transposed)


def matplotlib_to_pygame(fig, size):
    fig.canvas.draw()
    w, h = fig.canvas.get_width_height()
    buf = np.frombuffer(fig.canvas.tostring_argb(), dtype=np.uint8)
    buf = buf.reshape((h, w, 4))
    # ARGB -> drop alpha -> reorder to RGB
    rgb_image = buf[:, :, 1:4]
    # Resize via OpenCV
    rgb_image = cv2.resize(rgb_image, size)
    # Convert back to a Pygame surface
    return cvimage_to_pygame(cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR))


def play_intro_video(screen):
    """
    Plays the intro video ("assets/thumb_index.mp4") with the corresponding
    voiceover ("assets/thumb_index.mp3") and displays it with a 20-pixel margin.
    After the video and audio finish, a fade-out transition is applied.
    """
    video_path = "assets/thumbfinger.mp4"
    audio_path = "thumbfinger.mp3"
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("Error loading video.")
        return

    try:
        pygame.mixer.music.load(audio_path)
    except Exception as e:
        print(f"Error loading audio: {e}")
        pygame.quit()
        sys.exit(1)

    pygame.mixer.music.play()
    clock = pygame.time.Clock()
    margin = 20
    avail_width = WINDOW_WIDTH - 2 * margin
    avail_height = WINDOW_HEIGHT - 2 * margin

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Resize frame to fit within available area while preserving aspect ratio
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
                cap.release()
                pygame.quit()
                sys.exit()

        clock.tick(30)  # Aim for 30 FPS

    cap.release()
    wait_for_music()

    # Fade out the last frame of the video
    last_frame = screen.copy()
    fade_out(last_frame, screen, duration=500, steps=30)


def game_loop(game_duration, screen):
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    # Try primary camera index 0, fallback to 1
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        cap = cv2.VideoCapture(1)
    if not cap.isOpened():
        print("Error: Could not open webcam (indices 0 or 1).")
        sys.exit(1)

    hands = mp_hands.Hands(min_detection_confidence=0.5,
                           min_tracking_confidence=0.5)

    # Prepare real-time plot
    fig, ax = plt.subplots(figsize=(5, 4))
    line, = ax.plot([], [], 'r-', label="Thumb-Index Distance")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 1)
    ax.set_title("Real-Time Thumb-Index Distance")
    ax.set_xlabel("Frame")
    ax.set_ylabel("Distance")
    ax.legend()

    distance_values = deque(maxlen=100)
    start_time = time.time()
    clock = pygame.time.Clock()

    CAMERA_SIZE = (550, 400)
    GRAPH_SIZE = (550, 400)
    GAP = 50
    composite_width = CAMERA_SIZE[0] + GRAPH_SIZE[0] + GAP
    composite_height = max(CAMERA_SIZE[1], GRAPH_SIZE[1])

    # Tap detection variables
    tap_count = 0
    tap_events = []
    state = "open"
    current_tap_min = None
    current_tap_max = None
    TAP_THRESHOLD = 0.08
    all_distances = []

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        elapsed = time.time() - start_time
        if elapsed >= game_duration:
            break

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)
        
        if results.multi_hand_landmarks:
            landmarks = results.multi_hand_landmarks[0]
            mp_drawing.draw_landmarks(frame, landmarks, mp_hands.HAND_CONNECTIONS)
            thumb = landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
            index = landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            distance = np.linalg.norm([
                thumb.x - index.x,
                thumb.y - index.y
            ])
            distance_values.append(distance)
            all_distances.append(distance)
            cv2.putText(frame, f"Distance: {distance:.4f}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

            # Tap detection
            if state == "open":
                current_tap_max = distance if current_tap_max is None else max(current_tap_max, distance)
                if distance < TAP_THRESHOLD:
                    state = "tap"
                    current_tap_min = distance
            else:
                current_tap_min = min(current_tap_min, distance)
                if distance >= TAP_THRESHOLD:
                    tap_events.append({"min": current_tap_min, "max": current_tap_max})
                    tap_count += 1
                    state = "open"
                    current_tap_max = distance

        # Update plot
        if distance_values:
            line.set_data(range(len(distance_values)), list(distance_values))
            ax.set_xlim(max(0, len(distance_values) - 100), len(distance_values))
            ax.set_ylim(0, max(distance_values) + 0.1)
        else:
            line.set_data([], [])

        fig.canvas.draw()
        graph_surface = matplotlib_to_pygame(fig, GRAPH_SIZE)

        frame_resized = cv2.resize(frame, CAMERA_SIZE)
        camera_surface = cvimage_to_pygame(frame_resized)

        composite = pygame.Surface((composite_width, composite_height))
        composite.fill((255, 255, 255))
        composite.blit(camera_surface, (0, 0))
        composite.blit(graph_surface, (CAMERA_SIZE[0] + GAP, 0))

        screen.fill((0, 0, 0))
        comp_x = (WINDOW_WIDTH - composite_width) // 2
        comp_y = (WINDOW_HEIGHT - composite_height) // 2
        screen.blit(composite, (comp_x, comp_y))
        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        clock.tick(30)

    cap.release()
    hands.close()
    plt.close(fig)

    # Compute results
    if tap_events:
        avg_min = sum(e["min"] for e in tap_events) / len(tap_events)
        avg_max = sum(e["max"] for e in tap_events) / len(tap_events)
    else:
        avg_min = avg_max = 0

    data_folder = "data"
    os.makedirs(data_folder, exist_ok=True)
    with open(os.path.join(data_folder, "Bradykinesia.csv"), "w") as f:
        f.write("tap_count,avg_min,avg_max\n")
        f.write(f"{tap_count},{avg_min:.4f},{avg_max:.4f}\n")

    data_dict = {
        "Bradykinesia-TapCount": tap_count,
        "Bradykinesia-AvgMin": avg_min,
        "Bradykinesia-AvgMax": avg_max,
    }
    print(data_dict)
    return data_dict


def main():
    pygame.init()
    pygame.mixer.init()

    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Game Window")

    play_intro_video(screen)
    result = game_loop(game_duration=30, screen=screen)
    print("Game ended. Results:", result)
    return result

if __name__ == "__main__":
    main()
