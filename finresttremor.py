import os, sys, time, json
import pandas as pd
import requests
import pygame
import cv2
import numpy as np
from threading import Thread

# === CONFIG ===
CSV_URL = "http://192.168.0.82/download"
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
LOCAL_CSV = os.path.join(DATA_DIR, "resttremor_latest.csv")
RESULT_JSON = os.path.join(DATA_DIR, "resttremor_result.json")
WINDOW_WIDTH, WINDOW_HEIGHT = 1280, 720

__all__ = ["resttremortest", "RESULT_JSON"]

def play_rest_tremor_intro():
    video_path = "watch.mp4"
    audio_path = "watch.mp3"

    # init pygame safely
    if not pygame.get_init():
        pygame.init()
    if not pygame.display.get_init():
        pygame.display.init()
    # audio is optional
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    except Exception:
        pass  # continue without audio

    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Rest Tremor Instruction")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(" Could not load rest tremor intro video.")
        pygame.display.quit()
        pygame.quit()
        return

    # try audio
    try:
        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()
    except Exception as e:
        print(f" Audio load error: {e}")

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

        clock.tick(30)

    cap.release()
    # let audio finish if playing
    try:
        while pygame.mixer.get_init() and pygame.mixer.music.get_busy():
            pygame.time.wait(100)
    except Exception:
        pass

    pygame.display.quit()
    pygame.quit()

def _resttremor_background():
    try:
        # wait 15 minutes BEFORE pulling data
        time.sleep(15 * 60)

        print(" Downloading rest tremor CSV (bg)...")
        with requests.get(CSV_URL, stream=True, timeout=10) as response:
            response.raise_for_status()
            with open(LOCAL_CSV, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

        print(" CSV downloaded (bg). Computing metric...")
        df = pd.read_csv(LOCAL_CSV, on_bad_lines='skip')
        if df.empty or "frequencyData" not in df.columns:
            raise ValueError(" 'frequencyData' missing or file empty.")

        avg_rest_tremors = round(df["frequencyData"].mean(), 2)
        print(f" Avg Rest tremors (bg): {avg_rest_tremors} Hz")

        with open(RESULT_JSON, "w") as f:
            json.dump({"Avg Rest tremors": avg_rest_tremors}, f)

    except Exception as e:
        print(f"[ REST TREMOR (bg) ERROR] {e}")
        try:
            with open(RESULT_JSON, "w") as f:
                json.dump({"Avg Rest tremors": None}, f)
        except Exception:
            pass

def resttremortest():
    try:
        play_rest_tremor_intro()
        Thread(target=_resttremor_background, daemon=True).start()
        print(" Rest tremor scheduled in background; moving on...")
        return {}
    except Exception as e:
        print(f"[ REST TREMOR ERROR] {e}")
        return {}

if __name__ == "__main__":
    result = resttremortest()
    print(" Immediate Return (placeholder):", result)
    print(f" Background will write to: {RESULT_JSON}")
