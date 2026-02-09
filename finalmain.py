import os
import time
import csv
import random
import string
import pygame
import sys
from revive import PygameLifeSupport
from datetime import datetime

life = PygameLifeSupport(1366, 768)

# === Set constants ===
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
session_time = datetime.now().strftime("%Y%m%d-%H%M%S")
master_file = os.path.join(DATA_DIR, f"master_results_{session_time}.csv")

# === CSV columns ===
master_columns = [
    "ParticipantID", "Timestamp",

    "Glabella-Blinks",

    "ITMT-Total duration",
    "ITMT-Avg inter-step timing",
    "ITMT-Accuracy(%)",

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
    "Motor coordination - Avg correct categorisation"
]

# === Create CSV header ===
if not os.path.exists(master_file):
    with open(master_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction='ignore')
        writer.writeheader()

# === Participant info ===
participant_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

print(f"✔ Master CSV initialized: {master_file}")
print(f"✔ Participant ID: {participant_id}, Timestamp: {timestamp}")

# === Append row ===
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
from Recall_Recognition import recall_recog_main
from ftpp import run_ftp
from motorsac import main as motorsac_main
from thumb_index import main as thumb_index_main
from glabella import main as glabella_main
from PRT import main as prt_main
from para import run_app
from ftbb import FTB_main
from Thankyou import show_thank_you_scene


# === Pygame utils ===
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

# === Main ===
def main():
    pygame.display.set_caption("NeuroScan360")

    try:
        intro()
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
        ("kamal_intro", run_intro),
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
        ("Thank_you", show_thank_you_scene)
    ]

    for test_name, test_fn in tests:
        print(f"\n--- Running {test_name} ---")
        life.protect(test_name, test_fn)

    append_master_row(session_results)
    print(f" Results saved locally to {master_file}")

    pygame.quit()

if __name__ == "__main__":
    main()