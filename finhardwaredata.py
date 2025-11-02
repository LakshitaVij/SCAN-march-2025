import os, csv, time, json, random, string, pickle
from datetime import datetime

import pygame
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from resttremor import resttremortest, wait_for_resttremor, RESULT_JSON

# === Constants ===
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

session_time = datetime.now().strftime("%Y%m%d-%H%M%S")
master_file = os.path.join(DATA_DIR, f"master_results_{session_time}.csv")

FOLDER_ID = "1MPb-BVC-a5oDztEgykSWMwulE0vXy9Bb"
SCOPES = ["https://www.googleapis.com/auth/drive.file"]

participant_id = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

# === Column definitions ===
master_columns = [
    "ParticipantID", "Timestamp",
    "Avg FSR Force",
    "Avg Rest tremors",
    "spiral_similarity_index",
    "spiral_average_pressure",
    "clock_similarity_index",
    "clock_average_pressure",
    "markingstars_similarity_index"
]

# === Create CSV with headers ===
if not os.path.exists(master_file):
    with open(master_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction="ignore")
        writer.writeheader()
print(f"✔ Master CSV initialized: {master_file}")
print(f"✔ Participant ID: {participant_id}, Timestamp: {timestamp}")

def append_master_row(row_dict):
    with open(master_file, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction="ignore")
        writer.writerow(row_dict)

def upload_to_drive(file_path):
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.pickle", "wb") as token:
            pickle.dump(creds, token)

    service = build("drive", "v3", credentials=creds)
    file_metadata = {"name": os.path.basename(file_path), "parents": [FOLDER_ID]}
    media = MediaFileUpload(file_path, mimetype="text/csv")
    uploaded = service.files().create(body=file_metadata, media_body=media, fields="id").execute()
    print(f"Uploaded to Google Drive with file ID: {uploaded['id']}")

# === External modules (assumed present) ===
from Intro import intro
from details import get_user_name
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT
from clock import clockdrawingtest
from fsr import fsrtest
from spiral import spiraltest
from markingstars import markingstars_test

def init_pygame():
    if not pygame.get_init():
        pygame.init()
    if not pygame.display.get_init():
        pygame.display.init()
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    except Exception:
        pass
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("NeuroScan360")  # set caption AFTER display exists
    return screen

def fade_out():
    screen = pygame.display.get_surface()
    if screen:
        fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        fade.fill((0, 0, 0))
        for alpha in range(0, 255, 15):
            fade.set_alpha(alpha)
            screen.blit(fade, (0, 0))
            pygame.display.update()
            pygame.time.delay(50)

def run_test(label, func):
    try:
        init_pygame()
        data = func() or {}
        if not isinstance(data, dict):
            print(f"{label} returned non-dict (got {type(data)}); skipping")
            return {}
        print(f"{label} succeeded")
        return data
    except Exception as e:
        print(f"{label} failed: {e}")
        return {}
    finally:
        fade_out()

def main():
    init_pygame()  # ensure SDL is ready before using display anywhere

    try:
        if intro() == "intro_completed":
            print("Intro completed")
    except Exception as e:
        print(f"Intro skipped: {e}")
    fade_out()

    try:
        name, age = get_user_name()
        print(f"User: {name}, Age: {age}")
    except Exception as e:
        print(f"User details skipped: {e}")
    fade_out()

    session_results = {"ParticipantID": participant_id, "Timestamp": timestamp}

    # Start rest-tremor FIRST to overlap the 15-min wait with other tasks
    tests = [
        ("resttremor", resttremortest),
        ("clock", clockdrawingtest),
        ("fsr", fsrtest),
        ("spiral", spiraltest),
        ("markingstars", markingstars_test),
    ]

    for label, fn in tests:
        print(f"Running test: {label}")
        results = run_test(label, fn)
        session_results.update(results)

    # Wait for rest tremor to finish (up to a cap), then merge
    # Adjust the cap as you like; 20 minutes is safe for 15-min capture + download.
    print("Waiting for rest tremor data (will continue when ready or when timeout hits)...")
    rt = wait_for_resttremor(timeout=20 * 60)  # seconds
    if rt:
        session_results.update(rt)
    else:
        # Fallback: if a JSON exists already, try to read it once
        if os.path.exists(RESULT_JSON):
            try:
                with open(RESULT_JSON) as f:
                    session_results.update(json.load(f))
            except Exception as e:
                print("Could not merge rest tremor result:", e)

    print("Saving session results...")
    append_master_row(session_results)
    print(f"Session results appended to {master_file}")

    try:
        print(f"Uploading {master_file} to Google Drive...")
        upload_to_drive(master_file)
    except Exception as e:
        print(f"Upload to Google Drive failed: {e}")

    pygame.quit()

if __name__ == "__main__":
    main()
