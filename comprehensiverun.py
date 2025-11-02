import pygame
import sys
import cv2
import os
from Intro import intro
from details import get_user_name
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT
from kamal_intro import run_intro
from Village_intro import run_village_intro
from ITMT import run_ITMT
from recognition_test import recog_test_main
from Math_Test import Math_test_main
from Temple_intro import show_temple_scene
from Temple_Entry import show_temple_entry_scene
from VAT import VAT_main
from Number_Sequence import main_menu
from Garden_Intro import garden_entry_scene
from Recall_Recognition import recall_recog_main
from _FTB import FTB_main
from FTP import FTP_main
from Thankyou import show_thank_you_scene
from thumb_index import main as thumb_index_distance_tracker
from glabella import main as blink_detection_tracker
from PRT import main as hand_tremor_detection
import para
from Dashboard import generate_dashboard_pdf
from spiral_test import run_spiral_app
import motorsac
from mastercsvfin import append_test_data


def init_pygame():
    if not pygame.get_init():
        pygame.init()
    if not pygame.display.get_init():
        pygame.display.init()
    return pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

def fade_out():
    current_screen = pygame.display.get_surface()
    if current_screen is None:
        return
    fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade_surface.fill((0, 0, 0))
    for alpha in range(0, 255, 15):
        fade_surface.set_alpha(alpha)
        current_screen.blit(fade_surface, (0, 0))
        pygame.display.update()
        pygame.time.delay(50)

def run_and_print(label, func):
    try:
        init_pygame()
        func()
        print(f"✅ {label} - Success")
    except Exception as e:
        print(f"❌ {label} - Skipped due to error: {e}")
    sys.stdout.flush()
    fade_out()

def main():
    try:
        # Initialize Pygame initially
        screen = init_pygame()
        pygame.display.set_caption("NeuroScan360")

        try:
            if intro() == "intro_completed":
                print("✅ Intro Completed")
            else:
                print("❌ Intro did not complete as expected")
        except Exception as e:
            print(f"❌ Skipping Intro: {e}")
        sys.stdout.flush()
        fade_out()

        try:
            name, age = get_user_name()
            if age:
                print("✅ User details captured")
            else:
                print("❌ User details not fully captured")
        except Exception as e:
            print(f"❌ Skipping user details: {e}")
            name, age = "Unknown", "Unknown"
        sys.stdout.flush()
        fade_out()

        run_and_print("Kamal Intro", run_intro)
        run_and_print("Village Intro", run_village_intro)
        run_and_print("ITMT", run_ITMT)
        run_and_print("Recognition Test", recog_test_main)
        run_and_print("Math Adaptive Test", Math_test_main)
        run_and_print("Temple Scene", show_temple_scene)
        run_and_print("Temple Entry", show_temple_entry_scene)
        run_and_print("Number Sequence", main_menu)
        run_and_print("FTB", FTB_main)
        run_and_print("VAT", VAT_main)
        run_and_print("Garden Intro", garden_entry_scene)
        run_and_print("Recall Recognition", recall_recog_main)
        run_and_print("FTP", FTP_main)
        run_and_print("Paragraph Analysis", para.run_app)
        run_and_print("Blink Detection", blink_detection_tracker)
        run_and_print("Thumb Index Distance", thumb_index_distance_tracker)
        run_and_print("Hand Tremor Detection", hand_tremor_detection)
        run_and_print("Motor Coordination", motorsac.main)

        try:
            generate_dashboard_pdf(name, age)
            update_master_database()
            print("✅ Dashboard and Master Database updated")
        except Exception as e:
            print(f"❌ Skipping Dashboard/Database: {e}")
        sys.stdout.flush()
        fade_out()

        run_and_print("Spiral Test", run_spiral_app)

        try:
            show_thank_you_scene()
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
