import os, sys, time, json
import requests
import pandas as pd
import pygame
import cv2
import numpy as np
from threading import Thread, Event

# === CONFIG ===
CSV_URL = "http://192.168.0.65/download"
DATA_DIR = "data"
WINDOW_WIDTH, WINDOW_HEIGHT = 1280, 720
LOCAL_CSV = os.path.join(DATA_DIR, "resttremor_latest.csv")
RESULT_JSON = os.path.join(DATA_DIR, "resttremor_result.json")
os.makedirs(DATA_DIR, exist_ok=True)

__all__ = ["resttremortest", "wait_for_resttremor", "RESULT_JSON"]

# worker state
_done_event = Event()
_thread = None


# ---------- small pygame helpers ----------
def _ensure_surface():
    """Return an existing display surface or create one (standalone)."""
    if not pygame.get_init():
        pygame.init()
    if not pygame.display.get_init():
        pygame.display.init()
    surf = pygame.display.get_surface()
    if surf is None:
        surf = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Rest Tremor Instruction")
    return surf

def _ensure_mixer():
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    except Exception:
        # audio optional
        pass

def _pump_events_nonblocking():
    if not pygame.get_init() or not pygame.display.get_init():
        return
    # Keep window responsive without honoring global quit
    for _ in range(2):
        for _evt in pygame.event.get():
            pass


# ---------- Intro video (R1: same unified window) ----------
def play_rest_tremor_intro():
    video_path = "watch.mp4"
    audio_path = "watch.mp3"

    screen = _ensure_surface()
    _ensure_mixer()

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("Could not load rest tremor intro video.")
        return

    # Try to play audio (optional)
    try:
        if pygame.mixer.get_init():
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play()
    except Exception as e:
        print(f"Audio load error: {e}")

    clock = pygame.time.Clock()
    margin = 30
    running = True

    while running:
        ret, frame = cap.read()
        if not ret:
            break

        # Fit inside current unified window
        sw, sh = screen.get_width(), screen.get_height()
        frame = cv2.resize(frame, (max(1, sw - 2 * margin), max(1, sh - 2 * margin)))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        surface = pygame.surfarray.make_surface(np.rot90(frame))

        screen.fill((0, 0, 0))
        screen.blit(surface, (margin, margin))
        pygame.display.update()

        # Handle minimal keys to skip (no quitting SDL)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False

        clock.tick(30)

    cap.release()
    try:
        if pygame.mixer.get_init():
            pygame.mixer.music.stop()
    except Exception:
        pass
    # DO NOT pygame.quit(); caller owns SDL lifecycle


# ---------- Background worker (non-blocking) ----------
def _resttremor_background():
    try:
        # Record period before pulling data (15 minutes)
        time.sleep(15 * 60)

        print("Downloading rest tremor CSV (bg)...")
        response = requests.get(CSV_URL, stream=True, timeout=10)
        response.raise_for_status()

        with open(LOCAL_CSV, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        print("CSV downloaded (bg). Computing metric...")
        df = pd.read_csv(LOCAL_CSV, on_bad_lines="skip")
        if df.empty or "Frequency" not in df.columns:
            raise ValueError("'Frequency' missing or file empty.")

        avg_rest_tremors = round(df["Frequency"].mean(), 2)
        print(f"Avg Rest tremors (bg): {avg_rest_tremors} Hz")

        with open(RESULT_JSON, "w") as f:
            json.dump({"Avg Rest tremors": avg_rest_tremors}, f)
    except Exception as e:
        print(f"[REST TREMOR (bg) ERROR] {e}")
        try:
            with open(RESULT_JSON, "w") as f:
                json.dump({"Avg Rest tremors": None}, f)
        except Exception:
            pass
    finally:
        _done_event.set()


# ---------- Public API ----------
def resttremortest(screen=None):
    """
    R1: Play intro in the same unified window, then start a daemon
    background worker that records for ~15 minutes and writes:
        data/resttremor_result.json -> {"Avg Rest tremors": <float|None>}
    Returns {} immediately so the pipeline continues.
    """
    global _thread
    try:
        # Use the provided screen if any (unified pipeline); otherwise create one
        if screen is not None and pygame.display.get_surface() is None:
            # If caller passed a surface but none is active (edge case), bind one
            pygame.display.set_mode(screen.get_size())
        play_rest_tremor_intro()
    except Exception as e:
        print(f"[REST TREMOR intro ERROR] {e}")

    # Start or reuse daemon worker (won't hang the app on exit)
    if _thread is None or not _thread.is_alive():
        _done_event.clear()
        _thread = Thread(target=_resttremor_background, daemon=True)
        _thread.start()
        print("Rest tremor scheduled; background worker started.")
    else:
        print("Rest tremor worker already running.")
    return {}


def wait_for_rest_tremor_result(timeout=None):
    """Deprecated alias; kept for compatibility."""
    return wait_for_resttremor(timeout)


def wait_for_resttremor(timeout=None):
    """
    Block up to `timeout` seconds for the background job to finish.
    Returns {} if not ready, or the dict from RESULT_JSON when done.
    """
    if timeout is None:
        _done_event.wait()
    else:
        if not _done_event.wait(timeout):
            return {}

    try:
        with open(RESULT_JSON) as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except Exception as e:
        print(f"Wait/merge error: {e}")
        return {}


# ---------- Standalone quick test ----------
if __name__ == "__main__":
    # Standalone: create a window and run
    if not pygame.get_init():
        pygame.init()
    if not pygame.display.get_init():
        pygame.display.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    res = resttremortest()
    print("Scheduled:", res)
    # Optionally wait (short timeout just to demo)
    print("Waiting briefly for result (5s)...")
    print(wait_for_resttremor(timeout=5))
