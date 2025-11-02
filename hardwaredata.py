import os
import time
import csv
import random
import string
import pygame
import sys
import pickle
import json 

from datetime import datetime
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import resttremor
from resttremor import resttremortest
RESULT_JSON = resttremor.RESULT_JSON

# === Constants ===
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
session_time = datetime.now().strftime("%Y%m%d-%H%M%S")
master_file = os.path.join(DATA_DIR, f"master_results_{session_time}.csv")

FOLDER_ID = '1MPb-BVC-a5oDztEgykSWMwulE0vXy9Bb'
SCOPES = ['https://www.googleapis.com/auth/drive.file']

participant_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

# === Column definitions ===

# List of master CSV column headers
master_columns = [
    "ParticipantID", "Timestamp",
    "Avg FSR Force",
    "Avg Rest tremors",
    "spiral_similarity_index",
    "spiral_average_pressure",
    "clock_similarity_index",
    "clock_average_pressure",
    "Avg stars marked",
    "markingstars_similarity_index",
    "markingstars_average_pressure" 
]

# === Create CSV with headers ===
if not os.path.exists(master_file):
    with open(master_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction='ignore')
        writer.writeheader()

print(f"✔ Master CSV initialized: {master_file}")
print(f"✔ Participant ID: {participant_id}, Timestamp: {timestamp}")

# === Utility: Append one row ===
def append_master_row(row_dict):
    with open(master_file, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction='ignore')
        writer.writerow(row_dict)

# === Utility: Upload to Google Drive ===
def upload_to_drive(file_path):
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)

    service = build('drive', 'v3', credentials=creds)
    file_metadata = {
        'name': os.path.basename(file_path),
        'parents': [FOLDER_ID]
    }
    media = MediaFileUpload(file_path, mimetype='text/csv')
    uploaded = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
    print(f" Uploaded to Google Drive with file ID: {uploaded['id']}")

# === Import Modules ===
from Intro import intro
from details import get_user_name
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT

from clock import clockdrawingtest
from fsr import fsrtest
from resttremor import resttremortest
from spiral import spiraltest
from markingstars import markingstars_test



# === Pygame Setup ===
def init_pygame():
    if not pygame.get_init(): pygame.init()
    if not pygame.display.get_init(): pygame.display.init()
    if not pygame.mixer.get_init(): pygame.mixer.init()
    return pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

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

# === Test Runner ===
def run_test(label, func):
    try:
        init_pygame()
        data = func() or {}
        if not isinstance(data, dict):
            print(f" {label} returned non-dict (got {type(data)}); skipping")
            return {}
        print(f"{label} succeeded")
        return data
    except Exception as e:
        print(f" {label} failed: {e}")
        return {}
    finally:
        fade_out()

# === Main ===
def main():
    pygame.display.set_caption("NeuroScan360")

    try:
        if intro() == "intro_completed":
            print(" Intro completed")
    except Exception as e:
        print(f" Intro skipped: {e}")
    fade_out()

    try:
        name, age = get_user_name()
        print(f" User: {name}, Age: {age}")
    except Exception as e:
        print(f" User details skipped: {e}")
    fade_out()

    session_results = {
        "ParticipantID": participant_id,
        "Timestamp": timestamp
    }

    tests = [
       ("clock", clockdrawingtest),
       ("fsr", fsrtest),
       ("resttremor", resttremortest),
       ("spiral", spiraltest),

    ]


    for label, fn in tests:
        print(f" Running test: {label}")
        results = run_test(label, fn)
        session_results.update(results)
    if os.path.exists(RESULT_JSON):
        try:
            with open(RESULT_JSON) as f:
                session_results.update(json.load(f))
        except Exception as e:
            print(" Could not merge rest tremor result:", e)

    print(" Saving session results...")
    append_master_row(session_results)
    print(f" Session results appended to {master_file}")

    try:
        print(f" Uploading {master_file} to Google Drive...")
        upload_to_drive(master_file)
    except Exception as e:
        print(f"Upload to Google Drive failed: {e}")

    pygame.quit()

if __name__ == "__main__":
    main()
