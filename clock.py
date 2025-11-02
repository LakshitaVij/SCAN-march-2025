import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
from io import StringIO
import pygame
import sys
import time
import cv2
import numpy as np

WINDOW_WIDTH, WINDOW_HEIGHT = 1280, 720

def play_clock_intro():
    video_path = "assets/3pmclock.png"
    audio_path = "clock.mp3"

    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Clock Drawing Instruction")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("⚠️ Could not load intro video.")
        return

    try:
        pygame.mixer.music.load(audio_path)
        pygame.mixer.music.play()
    except Exception as e:
        print(f"⚠️ Audio load error: {e}")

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


def clockdrawingtest(base_url="http://192.168.0.88:8000/Desktop/Clock_Drawing/"):
    """
    Plays an instruction video, then fetches:
    - clock_similarity_index from drawing_similarity.txt
    - clock_average_pressure from pressure_profile.csv
    If anything fails, returns both as None.
    """
    play_clock_intro()

    try:
        if not base_url.endswith("/"):
            base_url += "/"

        res = requests.get(base_url, timeout=5)
        res.raise_for_status()

        soup = BeautifulSoup(res.text, "html.parser")
        p_folders = sorted(
            [a['href'].strip('/') for a in soup.find_all('a', href=True) if re.match(r'^P\d+/?$', a['href'])],
            key=lambda x: int(x[1:])
        )

        valid_folder = None
        for folder in reversed(p_folders):
            folder_url = base_url + folder + "/"
            sim_url = folder_url + "drawing_similarity.txt"
            csv_url = folder_url + "pressure_profile.csv"

            try:
                sim_check = requests.head(sim_url, timeout=3)
                csv_check = requests.head(csv_url, timeout=3)

                if sim_check.status_code == 200 and csv_check.status_code == 200:
                    valid_folder = folder
                    break
            except:
                continue

        if not valid_folder:
            print("❌ No valid folder found with required files.")
            return {
                "clock_similarity_index": None,
                "clock_average_pressure": None
            }

        print(f"✅ Using folder: {valid_folder}")
        folder_url = base_url + valid_folder + "/"

        # Parse similarity
        sim_text = requests.get(folder_url + "drawing_similarity.txt", timeout=5).text.strip()
        sim_match = re.search(r"[-+]?\d*\.\d+|\d+", sim_text)
        similarity_index = float(sim_match.group()) if sim_match else None

        # Parse pressure
        csv_text = requests.get(folder_url + "pressure_profile.csv", timeout=5).text
        df = pd.read_csv(StringIO(csv_text))
        average_pressure = df.iloc[:, 1].mean() if df.shape[1] > 1 else None

        return {
            "clock_similarity_index": similarity_index,
            "clock_average_pressure": average_pressure
        }

    except Exception as e:
        print(f"[❌ Clock Drawing ERROR] {e}")
        return {
            "clock_similarity_index": None,
            "clock_average_pressure": None
        }

# Optional test run
if __name__ == "__main__":
    result = clockdrawingtest()
    print("📊 Final Result:", result)
