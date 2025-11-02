import pandas as pd
import requests
import os
import time
import pygame
import sys
import cv2
import numpy as np

# === CONFIG ===
CSV_URL = "http://192.168.0.51/download"
LOCAL_CSV = "data/fsr_latest.csv"
WINDOW_WIDTH, WINDOW_HEIGHT = 1280, 720


def play_fsr_intro(screen=None):
    """
    Plays the FSR intro video + audio.
    If screen is provided, DO NOT init/quit pygame (pipeline mode).
    If None, handle pygame init & quit internally (standalone mode).
    """
    standalone = screen is None

    if standalone:
        pygame.init()
        pygame.mixer.init()
        screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("FSR Instruction")

    video_path = "bradytap.mp4"
    audio_path = "brady.mp3"

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("⚠️ Could not load FSR intro video.")
        if standalone:
            pygame.quit()
        return

    # Load & play audio (ignore if fails)
    try:
        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()
    except Exception as e:
        print(f"⚠️ Audio load error: {e}")

    clock = pygame.time.Clock()
    margin = 30

    running = True
    while running:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.resize(frame, (WINDOW_WIDTH - 2 * margin, WINDOW_HEIGHT - 2 * margin))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        surface = pygame.surfarray.make_surface(np.rot90(frame))

        screen.fill((0, 0, 0))
        screen.blit(surface, (margin, margin))
        pygame.display.update()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break

        clock.tick(30)

    cap.release()

    # Wait for audio to finish (non-blocking loop)
    while pygame.mixer.music.get_busy():
        pygame.time.wait(100)

    # Only quit pygame if this function created it
    if standalone:
        pygame.quit()


def fsrtest(screen=None):
    """
    Plays intro, downloads CSV from ESP32, returns avg force.
    Never quits pygame if a screen is passed in.
    """
    play_fsr_intro(screen)

    try:
        os.makedirs(os.path.dirname(LOCAL_CSV), exist_ok=True)
        print("⏳ Waiting 30 seconds before CSV download...")
        time.sleep(30)

        print("📥 Downloading CSV from ESP32...")
        response = requests.get(CSV_URL, stream=True, timeout=10)
        response.raise_for_status()

        with open(LOCAL_CSV, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        print("✅ CSV downloaded successfully.")

        df = pd.read_csv(LOCAL_CSV, on_bad_lines='skip')
        if "Force (N)" not in df.columns or df.empty:
            raise ValueError("❌ 'Force (N)' column missing or file is empty.")

        avg_force = df["Force (N)"].mean()
        print(f"📊 Average Force: {avg_force:.2f} N")

        return {"Avg FSR Force": round(avg_force, 2)}

    except Exception as e:
        print(f"[❌ FSR Test ERROR] {e}")
        return {"Avg FSR Force": None}


# === Optional Direct Run ===
if __name__ == "__main__":
    result = fsrtest()
    print(result)
