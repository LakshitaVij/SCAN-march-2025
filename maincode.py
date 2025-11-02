import os
import csv
import time
import random
import string
import pygame
import sys

# --- Test modules ---
from Intro import intro
from details import get_user_name
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT
from ITMT import run_ITMT
from Math_Test import Math_test_main
# from VAT import VAT_main
# import other tests...

# --- Master CSV Session Setup ---
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

session_id = time.strftime("%Y%m%d-%H%M%S")
master_file = os.path.join(DATA_DIR, f"master_results_{session_id}.csv")

# List all the columns you need, in order
master_columns = [
    "ParticipantID", "Timestamp",
    "Phonemic Fluency - Number of Words",
    "Proportion Target Hit (>12%)",
    "SaccadicSlowTargets-Avg fixation duration of thresholded targets",
    "Average Velocity of Saccades in meter/second",
    "Motor coordination - Avg reaction time (ms)",
    "Motor coordination - Avg targets hit (%)",
    "Motor coordination - Avg correct categorisation",
    "Glabella-blink rate",
    "ITMT-Total duration", "ITMT-Avg inter-step timing", "ITMT-Accuracy(%)",
    "FTB-Time taken", "FTB-Accuracy(%)",
    "Math-Avg correct answers", "Math-Avg response time (ms)",
    "Number sequence-Avg correct answers", "Number sequence-Avg response time (ms)",
    "Number sequence - Length of sequence reached",
    "Paragraph Analysis-PitchMean(Hz)", "Paragraph Analysis-PitchStd(Hz)",
    "Paragraph Analysis-Duration(sec)", "Paragraph Analysis-WordCount",
    "Paragraph Analysis-SpeechRate(WPM)", "Paragraph Analysis-PauseCount",
    "Paragraph Analysis-ComprehensionAcc(%)", "Paragraph Analysis-GroupingScore",
    "Paragraph Analysis-CategoryAcc(%)", "Paragraph Analysis-Transcription",
    "Paragraph Analysis-Grouping Score", "Paragraph Analysis-Categorisation of pairs (%)",
    "Months-% months in listed",
    "Spell backwards-Avg correct answers", "Spell backwards-Avg response time (ms)",
    "Pill Rolling - Avg thumb-finger distance",
    "Romberg-# of times they are unstable",
    "Bradykinesia-Avg min distance", "Bradykinesia-Avg max distance", "Bradykinesia-Tap count",
    "Spiral- cosine similarity score", "Clock- cosine similarity score",
    "VAT-average correct", "VAT-average response time",
    "Recall+Recognition-Avg correct answers", "Recall+Recognition-Avg response time ",
    "Recall+Recognition-clues used",
    "FTP - average accuracy", "FTP - average response time",
    "FTP - average confidence rating", "FTP - average recognition stage",
    "Ataxia-mean distance", "Ataxia-min distance", "Ataxia-shaking"
]

# Generate participant/session identifiers
participant_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

# Write header once
with open(master_file, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(master_columns)

print(f"🆕 Session CSV: {master_file}")
print(f"🆔 Participant: {participant_id} at {timestamp}")

def append_test_data(data_dict):
    """
    Append exactly the keys in data_dict to their matching columns.
    """
    with open(master_file, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=master_columns)
        row = {"ParticipantID": participant_id,
               "Timestamp": timestamp,
               **data_dict}
        writer.writerow(row)
    print(f"✅ Appended columns: {list(data_dict.keys())}")

# --- Pygame helpers ---
def init_pygame():
    if not pygame.get_init():
        pygame.init()
    if not pygame.display.get_init():
        pygame.display.init()
    return pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

def fade_out():
    screen = pygame.display.get_surface()
    if not screen:
        return
    fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade.fill((0, 0, 0))
    for alpha in range(0, 255, 15):
        fade.set_alpha(alpha)
        screen.blit(fade, (0, 0))
        pygame.display.update()
        pygame.time.delay(50)

# --- Runner ---
def run_and_print(label, func):
    """
    Runs func(), expects a dict result, and appends it to CSV.
    """
    try:
        init_pygame()
        result = func() or {}
        print(f"✅ {label} - Success")
    except Exception as e:
        result = {}
        print(f"❌ {label} - Skipped ({e})")
    sys.stdout.flush()
    fade_out()
    if result:
        append_test_data(result)

def main():
    try:
        screen = init_pygame()
        pygame.display.set_caption("NeuroScan360")

        # Optional: run your intro & user-detail flows
        try:
            if intro() == "intro_completed":
                print("✅ Intro Completed")
        except:
            print("❌ Intro Skipped")
        sys.stdout.flush(); fade_out()

        try:
            name, age = get_user_name()
            print(f"✅ User: {name}, Age: {age}")
        except:
            print("❌ User details Skipped")
        sys.stdout.flush(); fade_out()

        # Run all tests and append their data
        #run_and_print("Kamal Intro", run_intro)
        #run_and_print("Village Intro", run_village_intro)
        #run_and_print("ITMT", run_ITMT)
        #run_and_print("Recognition Test", recog_test_main)
        run_and_print("Math Adaptive Test", Math_test_main)
        #run_and_print("Temple Scene", show_temple_scene)
        #run_and_print("Temple Entry", show_temple_entry_scene)
        #run_and_print("Number Sequence", run_Number_Sequence)
        #run_and_print("FTB", FTB_main)
        #run_and_print("VAT", VAT_main)
        #run_and_print("Garden Intro", garden_entry_scene)
        #run_and_print("Recall Recognition", recall_recog_main)
        #run_and_print("FTP", FTP_main)
        #run_and_print("Paragraph Analysis", para.run_app)
        #run_and_print("Blink Detection", blink_detection_tracker)
        #run_and_print("Thumb Index Distance", thumb_index_distance_tracker)
        #run_and_print("Hand Tremor Detection", hand_tremor_detection)
        #run_and_print("Motor Coordination", motorsac.main)

        # Dashboard & database update
        try:
            #generate_dashboard_pdf(name, age)
            #update_master_database()
            print("✅ Dashboard and Master Database updated")
        except Exception as e:
            print(f"❌ Skipping Dashboard/Database: {e}")
        sys.stdout.flush()
        fade_out()

        # Spiral Test
        #run_and_print("Spiral Test", run_spiral_app)

        # Thank-you scene
        try:
            #show_thank_you_scene()
            print("✅ Thank You Scene Completed")
        except Exception as e:
            print(f"❌ Skipping Thank You Scene: {e}")
        sys.stdout.flush()

    except Exception as e:
        print(f"❌ Unexpected error: {e}")
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
