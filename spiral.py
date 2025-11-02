import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
from io import StringIO
import pygame
import cv2
import numpy as np
import sys

# --- CONFIG ---
BASE_URL = "http://192.168.0.86:8000/Desktop/Writing_Application/"
WINDOW_WIDTH, WINDOW_HEIGHT = 1280, 720

# --- Intro video ---
def play_spiral_intro():
    video_path = "spiral.mp4"
    audio_path = "spiral.mp3"

    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Spiral Instruction")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(" Could not load spiral intro video.")
        return

    try:
        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()
    except Exception as e:
        print(f" Audio load error: {e}")

    clock = pygame.time.Clock()
    margin = 30

    while True:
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
                cap.release()
                pygame.quit()
                sys.exit()

        clock.tick(30)

    cap.release()
    while pygame.mixer.music.get_busy():
        pygame.time.wait(100)
    pygame.quit()


# --- Main wrapper ---
def spiraltest(base_url=BASE_URL):
    """
    Plays intro, fetches latest valid spiral test data, and returns:
    - spiral_similarity_index (from .txt)
    - spiral_average_pressure (from .csv)
    If error: returns values as None.
    """
    try:
        play_spiral_intro()

        if not base_url.endswith("/"):
            base_url += "/"

        res = requests.get(base_url)
        res.raise_for_status()

        soup = BeautifulSoup(res.text, "html.parser")
        p_folders = sorted(
            [a['href'].strip('/') for a in soup.find_all('a', href=True) if re.match(r'^P\d+/?$', a['href'])],
            key=lambda x: int(x[1:])
        )

        valid_folder = None
        for folder in reversed(p_folders):
            folder_url = base_url + folder + "/"
            sim_url = folder_url + "spiral_similarity.txt"
            csv_url = folder_url + "spiral_test.csv"

            try:
                sim_check = requests.head(sim_url, timeout=3)
                csv_check = requests.head(csv_url, timeout=3)
                if sim_check.status_code == 200 and csv_check.status_code == 200:
                    valid_folder = folder
                    break
            except:
                continue

        if not valid_folder:
            print(" No valid folder with both required spiral files.")
            return {"spiral_similarity_index": None, "spiral_average_pressure": None}

        print(f" Using folder: {valid_folder}")
        folder_url = base_url + valid_folder + "/"

        sim_text = requests.get(folder_url + "spiral_similarity.txt").text.strip()
        sim_match = re.search(r"[-+]?\d*\.\d+|\d+", sim_text)
        similarity_index = float(sim_match.group()) if sim_match else None

        csv_text = requests.get(folder_url + "spiral_test.csv").text
        df = pd.read_csv(StringIO(csv_text))
        average_pressure = df["Pressure"].mean() if "Pressure" in df.columns else None

        return {
            "spiral_similarity_index": similarity_index,
            "spiral_average_pressure": average_pressure
        }

    except Exception as e:
        print("[ SPIRAL TEST ERROR]", e)
        return {"spiral_similarity_index": None, "spiral_average_pressure": None}


# --- Optional direct run ---
if __name__ == "__main__":
    result = spiraltest()
    print("Spiral Test Result:", result)
