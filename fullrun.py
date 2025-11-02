import os
import time
import csv
import random
import string
import pygame
import sys
import pickle
import threading
import queue

from datetime import datetime
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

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

master_columns = [
    "ParticipantID", "Timestamp",
    
    'eye_total_points',
    'avg_fixation_duration',
    'avg_saccadic_velocity',

    "Glabella-Blinks",

    "ITMT-Total duration",
    "ITMT-Avg inter-step timing",
    "ITMT-Accuracy(%)",
    
    "Spiral-Similarity Index",
    "Spiral-Avg Pressure",  
    
    "Facial - Avg mask probability",
    "Facial - Avg lip distance",
    "Facial - Avg left eyebrow X",
    "Facial - Avg right eyebrow X",

    "FTB-Time taken",
    "FTB-Accuracy(%) increment",
    "FTB-Accuracy(%) decrement",

    "Math-Avg correct answers",
    "Math-Avg response time (ms)",

    "Number sequence-Avg correct answers",
    "Number sequence-Avg response time (ms)",
    "Number sequence - Length of sequence reached",

    "Paragraph Analysis-PitchMean(Hz)",
    "Paragraph Analysis-PitchStd(Hz)",
    "Paragraph Analysis-Duration(sec)",
    "Paragraph Analysis-WordCount",
    "Paragraph Analysis-SpeechRate(WPM)",
    "Paragraph Analysis-PauseCount",
    "Paragraph Analysis-ComprehensionAcc(%)",
    "Paragraph Analysis-GroupingScore",
    "Paragraph Analysis-CategoryAcc(%)",
    "Paragraph Analysis-Transcription",
    "Paragraph Analysis-Grouping Score",
    "Paragraph Analysis-Categorisation of pairs (%)",

    "HandTremor - Avg Thumb-Index Distance",
    "HandTremor - Avg X-Amplitude",
    "HandTremor - Avg Y-Amplitude",

    "VAT-average correct",
    "VAT-average response time",
    
    "Recognition - Avg Accuracy (%)",
    "Recognition - Avg Response Time (s)",

    "Recall+Recognition-Avg correct answers",
    "Recall+Recognition-Avg response time",
    "Recall+Recognition-clues used",

    "FTP - average accuracy",
    "FTP - average response time",
    "FTP - average confidence rating",
    "FTP - average recognition stage",
    
    "Motor coordination - Avg reaction time (ms)",
    "Motor coordination - Avg targets hit (%)",
    "Motor coordination - Avg correct categorisation",
    "Romberg-# of times they are unstable",
    
    "Ataxia-mean distance",
    "Ataxia-min distance",
    "Ataxia-shaking",
    "stroop % correct",
    "spell_backwards: % correct"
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
    print(f"✅ Uploaded to Google Drive with file ID: {uploaded['id']}")

# === Import Modules ===
from Intro import intro
from details import get_user_name
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT
from kamal_intro import run_intro
from Village_intro import run_village_intro
from ITMT import run_ITMT
from Math_Test import Math_test_main
from recognition_test import recog_test_main
from Temple_intro import show_temple_scene
from Temple_Entry import show_temple_entry_scene
from VATi import VAT_main
from Number_Sequence import Memory_game_main
from Garden_Intro import garden_entry_scene
from Recall_Recognition import recall_recog_main
from ftpp import run_ftp
from motorsac import main as motorsac_main
from thumb_index import main as thumb_index_main
from glabella import main as glabella_main
from PRT import main as prt_main
from para import run_app
from ftbb import FTB_main
from facialrecognitionneuroscan import run_facial_tracking
from Thankyou import show_thank_you_scene
from finaleyetrack import run_butterfly_gaze_session
from ataxia import ataxia
from rombergtest import rombergtest
from clock import clockdrawingtest
from fsr import fsrtest
from resttremor import resttremortest
from spiral import spiraltest
from markingstars import markingstars_test
from spellback import run_spell_backwards_game
from stroop import run_stroop
from facialrecognitionneuroscan import run_facial_tracking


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
            print(f"⚠️ {label} returned non-dict (got {type(data)}); skipping")
            return {}
        print(f"✅ {label} succeeded")
        return data
    except Exception as e:
        print(f"❌ {label} failed: {e}")
        return {}
    finally:
        fade_out()
def run_in_background(fn, *args, **kwargs):
    result_queue = queue.Queue()

    def wrapper():
        try:
            result = fn(*args, **kwargs)
            result_queue.put(result)
        except Exception as e:
            print(f"❌ Background function failed: {e}")
            result_queue.put({})  # return empty result if error

    thread = threading.Thread(target=wrapper)
    thread.start()
    return thread, result_queue

# === Main ===
def main():
    pygame.display.set_caption("NeuroScan360")
    #print("🧪 Starting facial tracking in background...")
    #facial_thread, facial_result_queue = run_in_background(run_facial_tracking, 60)

    try:
        if intro() == "intro_completed":
            print("✅ Intro completed")
    except Exception as e:
        print(f"❌ Intro skipped: {e}")
    fade_out()

    try:
        name, age = get_user_name()
        print(f"✅ User: {name}, Age: {age}")
    except Exception as e:
        print(f"❌ User details skipped: {e}")
    fade_out()

    session_results = {
        "ParticipantID": participant_id,
        "Timestamp": timestamp
    }

    tests = [
       ("kamal_intro", run_intro),
       ("clock", clockdrawingtest),
       ("fsr", fsrtest),
      ("resttremor", resttremortest),
      ("spiral", spiraltest),
     ("Village_intro", run_village_intro),
    ("ITMT", run_ITMT),
     ("Recognition_test", recog_test_main),
     ("Math Test", lambda: Math_test_main(session_time)),
     ("Temple_intro", show_temple_scene),
    ("Temple_Entry", show_temple_entry_scene),
     ("Number Sequence", Memory_game_main),
       ("ftbb", FTB_main),
     ("Recall Recognition", lambda: recall_recog_main(session_time)),
     ("ftpp", run_ftp),
     ("para", run_app),
     ("VATi", VAT_main),
    ("Motorsac", motorsac_main),
    ("Thumb Index", thumb_index_main),
    ("Glabella", glabella_main),
    ("PRT", prt_main),
      ("ataxia", ataxia),
    ("spellback", run_spell_backwards_game),
    ("stroop", run_stroop),
    ("rombergtest", rombergtest),
    ("finaleyetrack", run_butterfly_gaze_session),
        ("Thank_you", show_thank_you_scene)
    ]


    for label, fn in tests:
        print(f"🧪 Running test: {label}")
        results = run_test(label, fn)
        session_results.update(results)
      #  print("⏳ Waiting for facial tracking to complete...")
        #facial_thread.join()
       # facial_data = facial_result_queue.get()
       # session_results.update(facial_data)

    print("💾 Saving session results...")
    append_master_row(session_results)
    print(f"📑 Session results appended to {master_file}")

    try:
        print(f"☁️ Uploading {master_file} to Google Drive...")
        upload_to_drive(master_file)
    except Exception as e:
        print(f"❌ Upload to Google Drive failed: {e}")

    pygame.quit()

if __name__ == "__main__":
    main()
