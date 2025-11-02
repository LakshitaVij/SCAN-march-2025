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
BASE_URL = "http://192.168.0.88:8000/Desktop/Marking_stars/"
WINDOW_WIDTH, WINDOW_HEIGHT = 1280, 720

# --- Intro video ---
def play_markingstars_intro():
    video_path = "assets/markingstars.mp4"
    audio_path = "assets/markingstars.mp3"

    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Marking Stars Instruction")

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


# --- Main wrapper ---
def markingstars_test(base_url=BASE_URL):
    """
    Plays intro, fetches latest valid Marking Stars results, and returns:
    - markingstars_similarity_index (from .txt)
    - markingstars_average_pressure (from .csv)
    If error: returns values as None.
    """
    try:
        play_markingstars_intro()

        if not base_url.endswith("/"):
            base_url += "/"

        res = requests.get(base_url)
        if res.status_code != 200:
            print(f"[ERROR] Could not access {base_url} (status code {res.status_code})")
            return {"markingstars_similarity_index": None, "markingstars_average_pressure": None}

        soup = BeautifulSoup(res.text, "html.parser")
        p_links = [a['href'] for a in soup.find_all('a', href=True) if re.match(r'^P\d+/?$', a['href'])]
        if not p_links:
            print("[!] No P folders found.")
            return {"markingstars_similarity_index": None, "markingstars_average_pressure": None}

        latest_p = max(p_links, key=lambda x: int(re.findall(r'\d+', x)[0]))
        latest_url = base_url + latest_p
        print(f"✅ Using latest participant folder: {latest_p.strip('/')}")

        # --- drawing_similarity.txt ---
        sim_url = latest_url + "drawing_similarity.txt"
        sim_res = requests.get(sim_url)
        similarity_index = None
        if sim_res.status_code == 200:
            sim_text = sim_res.text.strip()
            try:
                similarity_index = float(re.findall(r"[-+]?\d*\.\d+|\d+", sim_text)[0])
            except:
                print("[!] Could not parse similarity index.")
        else:
            print("[!] drawing_similarity.txt not found.")

        # --- pressure_profile.csv ---
        csv_url = latest_url + "pressure_profile.csv"
        csv_res = requests.get(csv_url)
        average_pressure = None
        if csv_res.status_code == 200:
            df = pd.read_csv(StringIO(csv_res.text))
            if df.shape[1] > 1:
                average_pressure = df.iloc[:, 1].mean()
            else:
                print("[!] pressure_profile.csv has insufficient columns.")
        else:
            print("[!] pressure_profile.csv not found.")

        return {
            "markingstars_similarity_index": similarity_index,
            "markingstars_average_pressure": average_pressure
        }

    except Exception as e:
        print(f"[❌ ERROR] Unexpected error: {e}")
        return {"markingstars_similarity_index": None, "markingstars_average_pressure": None}


# --- Optional test block ---
if __name__ == "__main__":
    result = markingstars_test()
    print("📊 Marking Stars Result:", result)
