import os
import time
import csv
import random
import string
import sys
import pickle
import inspect
from datetime import datetime

# --- Third-party ---
import pygame
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials

# === Set constants ===
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
session_time = datetime.now().strftime("%Y%m%d-%H%M%S")
master_file = os.path.join(DATA_DIR, f"master_results_{session_time}.csv")

# Google Drive folder ID
FOLDER_ID = '1MPb-BVC-a5oDztEgykSWMwulE0vXy9Bb'
SCOPES = ['https://www.googleapis.com/auth/drive.file']

# Define full column list
master_columns = [
    "ParticipantID", "Timestamp",

    'eye_total_points',
    'avg_fixation_duration',
    'avg_saccadic_velocity',

    "Glabella-Blinks",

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
]

# === Create Master CSV Header ===
if not os.path.exists(master_file):
    with open(master_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction='ignore')
        writer.writeheader()

# === ID and timestamp ===
participant_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
print(f"✔ Master CSV initialized: {master_file}")
print(f"✔ Participant ID: {participant_id}, Timestamp: {timestamp}")

# === Append a session row to the master CSV ===
def append_master_row(row_dict):
    with open(master_file, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=master_columns, extrasaction='ignore')
        writer.writerow(row_dict)

# === Upload to Google Drive ===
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
    file_metadata = {'name': os.path.basename(file_path), 'parents': [FOLDER_ID]}
    media = MediaFileUpload(file_path, mimetype='text/csv')
    file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
    print(f"✅ Uploaded to Google Drive with file ID: {file['id']}")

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
from finaleyetrack import run_butterfly_gaze_session
from ataxia import ataxia
from rombergtest import rombergtest
from clock import clockdrawingtest
from fsr import fsrtest
from resttremor import resttremortest
from spiral import spiraltest

# ============================================================
#                PYGAME SAFETY GUARDS (CRITICAL)
# ============================================================

# Some modules may call pygame.quit() / pygame.display.quit() which kills the shared window.
# We turn these into safe no-ops (and log) during the pipeline.
_REAL_PYGAME_QUIT = pygame.quit
_REAL_DISPLAY_QUIT = pygame.display.quit

def _guarded_pygame_quit():
    print("⚠️ A module called pygame.quit(); ignored to preserve pipeline window.")

def _guarded_display_quit():
    print("⚠️ A module called pygame.display.quit(); ignored to preserve pipeline window.")

pygame.quit = _guarded_pygame_quit
pygame.display.quit = _guarded_display_quit

# ============================================================
#                UNIFIED PYGAME WINDOW UTILITIES
# ============================================================

def init_pygame_once():
    """Initialize pygame, create a single persistent window and return the screen."""
    if not pygame.get_init():
        pygame.init()
    if not pygame.display.get_init():
        pygame.display.init()

    # Mixer: try once, continue if it fails (macOS can be finicky).
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
    except Exception:
        pass

    screen = pygame.display.get_surface()
    if screen is None:
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("NeuroScan360")
    screen.fill((0, 0, 0))
    pygame.display.flip()
    return screen

def ensure_surface():
    """Guarantee we have a valid display surface."""
    if (not pygame.get_init()) or (not pygame.display.get_init()) or (pygame.display.get_surface() is None):
        return init_pygame_once()
    return pygame.display.get_surface()

def _pump_events():
    """Keep window responsive between modules (important on macOS)."""
    if not pygame.get_init() or not pygame.display.get_init():
        return
    # Drain queue lightly
    for _evt in pygame.event.get():
        # Ignore quit during automated pipeline
        pass

def draw_title_card(title: str):
    screen = ensure_surface()
    if not pygame.font.get_init():
        pygame.font.init()
    font = pygame.font.SysFont(None, 56)
    screen.fill((0, 0, 0))
    text = font.render(title, True, (240, 240, 240))
    rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    screen.blit(text, rect)
    pygame.display.flip()

def crossfade_to(next_title: str, duration_ms=500):
    """Simple crossfade into a title card."""
    screen = ensure_surface()
    last = screen.copy()
    draw_title_card(next_title)
    nxt = screen.copy()

    clock = pygame.time.Clock()
    elapsed = 0
    while elapsed < duration_ms:
        _pump_events()
        t = elapsed / float(duration_ms)
        alpha = int(t * 255)
        screen.blit(last, (0, 0))
        overlay = nxt.copy()
        overlay.set_alpha(alpha)
        screen.blit(overlay, (0, 0))
        pygame.display.flip()
        elapsed += clock.tick(60)

def fade_out():
    screen = pygame.display.get_surface()
    if not screen:
        return
    fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade.fill((0, 0, 0))
    for alpha in range(0, 255, 20):
        _pump_events()
        fade.set_alpha(alpha)
        screen.blit(fade, (0, 0))
        pygame.display.update()
        pygame.time.delay(20)

# ============================================================
#                 SMART CALLER (AUTO-PASS ARGS)
# ============================================================

def _call_with_supported_args(func, screen, session_time_str):
    """
    Call func() but automatically pass:
      - screen if it accepts 'screen' (positional or keyword)
      - session_time/session_time_str if it accepts those names
    """
    sig = None
    try:
        sig = inspect.signature(func)
    except Exception:
        # Some callables might not support signature inspection; just call directly.
        return func()

    params = sig.parameters
    kwargs = {}

    # Common patterns in your project
    if "screen" in params:
        kwargs["screen"] = screen

    # Some modules want session_time or session_time_str
    if "session_time" in params:
        kwargs["session_time"] = session_time_str
    if "session_time_str" in params:
        kwargs["session_time_str"] = session_time_str

    # If it accepts **kwargs, we're safe to pass what we have
    has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())

    if not has_varkw:
        # Filter kwargs to only what it supports
        kwargs = {k: v for k, v in kwargs.items() if k in params}

    return func(**kwargs) if kwargs else func()

# ============================================================
#                       TEST RUNNER
# ============================================================

def run_test(label, func, session_time_str):
    """Run a single module safely inside the unified window."""
    try:
        screen = ensure_surface()
        _pump_events()

        data = _call_with_supported_args(func, screen, session_time_str) or {}

        if not isinstance(data, dict):
            print(f"⚠️ {label} returned non-dict (got {type(data)}); skipping")
            return {}

        print(f"✅ {label} succeeded")
        return data

    except SystemExit as e:
        # If a module does sys.exit(), don’t kill the whole pipeline
        print(f"❌ {label} triggered SystemExit ({e}); continuing pipeline")
        return {}
    except Exception as e:
        print(f"❌ {label} failed: {e}")
        return {}
    finally:
        # If module damaged the display, restore it
        if (not pygame.get_init()) or (not pygame.display.get_init()) or (pygame.display.get_surface() is None):
            try:
                init_pygame_once()
            except Exception:
                pass
        else:
            fade_out()
        _pump_events()

# ============================================================
#                          MAIN
# ============================================================

def main():
    init_pygame_once()

    # --- Intro + demographics ---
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

    # --- Accumulate results ---
    session_results = {
        "ParticipantID": participant_id,
        "Timestamp": timestamp
    }

    # NOTE: you no longer need manual lambdas for screen-based modules.
    # The smart caller will pass screen automatically if it sees 'screen' in the signature.
    tests = [
        # ("clock", clockdrawingtest),
        ("fsr", fsrtest),
        ("resttremor", resttremortest),
        ("spiral", spiraltest),

        ("kamal_intro", run_intro),
        ("Village_intro", run_village_intro),

        # These were failing before; now auto-fixed
        ("ITMT", run_ITMT),
        ("Recognition_test", recog_test_main),

        # session_time is still supported (your Math/Recall already use it)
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

        ("finaleyetrack", run_butterfly_gaze_session),
        ("ataxia", ataxia),
        ("rombergtest", rombergtest),
        ("Thank_you", show_thank_you_scene),
    ]

    for label, fn in tests:
        crossfade_to(f"Starting: {label}", duration_ms=450)
        _pump_events()
        results = run_test(label, fn, session_time)
        session_results.update(results)
        _pump_events()

    append_master_row(session_results)
    print(f"📑 Session results appended to {master_file}")

    try:
        print(f"☁️ Uploading {master_file} to Google Drive...")
        upload_to_drive(master_file)
    except Exception as e:
        print(f"❌ Upload to Google Drive failed: {e}")

    # Restore real quit functions at the very end, then quit cleanly
    pygame.quit = _REAL_PYGAME_QUIT
    pygame.display.quit = _REAL_DISPLAY_QUIT
    pygame.quit()

if __name__ == "__main__":
    main()
