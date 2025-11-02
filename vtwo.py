import os
import time
import csv
import random
import string
import pygame
import sys
from datetime import datetime

# === Create session CSV ===
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
session_time = datetime.now().strftime("%Y%m%d-%H%M%S")
master_file = os.path.join(DATA_DIR, f"master_results_{session_time}.csv")

# === Master Columns ===
master_columns = [
    "ParticipantID", "Timestamp",
    "Avg FSR Force",
    "Phonemic Fluency - Number of Words",
    "Averaged Fixation Proportion",
    "Averaged Gaze Velocity",  # ← Added missing comma here
    "Motor coordination - Avg reaction time (ms)",
    "Motor coordination - Avg targets hit (%)",
    "Motor coordination - Avg correct categorisation",
    "Glabella-blink rate",
    "ITMT-Total duration",
    "ITMT-Avg inter-step timing",
    "ITMT-Accuracy(%)",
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
    "Months-% months in listed",
    "Spell backwards-Avg correct answers",
    "Spell backwards-Avg response time (ms)",
    "HandTremor - Avg Thumb-Index Distance",
    "HandTremor - Avg X-Amplitude",
    "HandTremor - Avg Y-Amplitude",
    "Romberg-# of times they are unstable",
    "Bradykinesia-Avg min distance", #add marking stars
    "Bradykinesia-Avg max distance",
    "Bradykinesia-Tap count",
    "Spiral- cosine similarity score",
    "Clock- cosine similarity score",
    "VAT-average correct",
    "VAT-average response time",
    "Recognition - Avg Accuracy (%)",
    "Recognition - Avg Response Time (s)",
    "Recall+Recognition-Avg correct answers",
    "Recall+Recognition-Avg response time ",
    "Recall+Recognition-clues used",
    "FTP - average accuracy",
    "FTP - average response time",
    "FTP - average confidence rating",
    "FTP - average recognition stage",
    "Ataxia-mean distance",
    "Ataxia-min distance",
    "Ataxia-shaking"
]

participant_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

with open(master_file, 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction='ignore')
    writer.writeheader()

print(f"✔ Master CSV initialized: {master_file}")
print(f"✔ Participant ID: {participant_id}, Timestamp: {timestamp}")

def append_master_row(row_dict):
    with open(master_file, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction='ignore')
        writer.writerow(row_dict)

# === Imports ===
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
from eyetrackingslowtarget import main as eye_slow_main
from ftbb import FTB_main
from facialrecognitionneuroscan import run_facial_tracking
from Thankyou import show_thank_you_scene
from fsr import run_fsr_pipeline
from gaze_tracking import run_gaze_tracking
from verbalfluency import run_phonemic_fluency

# === Pygame helpers ===
def init_pygame():
    if not pygame.get_init():
        pygame.init()
    if not pygame.display.get_init():
        pygame.display.init()
    if not pygame.mixer.get_init():
        pygame.mixer.init()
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

# === Main Run ===
def main():
    pygame.display.set_caption("NeuroScan360")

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
        #("kamal_intro", run_intro),
       # ("Village_intro", run_village_intro),
       # ("ITMT", run_ITMT),
       # ("Recognition_test", recog_test_main),
       # ("Math Test", Math_test_main),
       # ("Temple_intro", show_temple_scene),
       # ("Temple_Entry", show_temple_entry_scene),
       # ("Number Sequence", Memory_game_main),
       # ("ftbb", FTB_main),
       # ("Recall Recognition", recall_recog_main),
       # ("ftpp", run_ftp),
       # ("para", run_app),
       # ("Motorsac", motorsac_main),
       #("Thumb Index", thumb_index_main),
       # ("Glabella", glabella_main),
       # ("PRT", prt_main),
       # ("eyetrackingslowtarget", eye_slow_main),
       # ("gaze_tracking", run_gaze_tracking),
        ("Phonemic Fluency", run_phonemic_fluency),
        #("Thank_you", show_thank_you_scene)
    ]

    for label, fn in tests:
        results = run_test(label, fn)
        session_results.update(results)

    fsr_data = run_fsr_pipeline()
    session_results.update(fsr_data)

    append_master_row(session_results)
    print(f"📑 Session results saved to {master_file}")

    pygame.quit()

if __name__ == "__main__":
    main()
