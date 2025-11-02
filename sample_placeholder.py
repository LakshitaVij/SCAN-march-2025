import pygame
import sys
import cv2
import os
from Intro import intro
from details import get_user_name
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT
from kamal_intro import run_intro  # Updated function
from Village_intro import run_village_intro
from ITMT import run_ITMT  # Updated ITMT game function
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
from paragraph_analysis import run_app as run_paragraph_analysis
from Dashboard import generate_dashboard_pdf
from metrics_collector import update_master_database
from gaze_estimation import run_gaze_experiment
from motor_coordination import run_motor_coordination
from eye_tracking import run_calibration, start_tracking, pause_tracking, stop_tracking_service
from spiral_test import run_spiral_app
# Import the calibration and tracking control functions from eye_tracking.py
from eye_tracking import run_calibration, start_tracking, pause_tracking, stop_tracking_service

# For camera operations during calibration, we need OpenCV
# (Assuming eye_tracking.py does not itself open the camera in its calibration function)

pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("NeuroScan360")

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

def main():
    try:
       if intro() == "intro_completed":
           print("Intro Completed")
           fade_out()
           if hand_tremor_detection():
               fade_out()
               if blink_detection_tracker():
                   fade_out()
                   if thumb_index_distance_tracker():
                       fade_out()
    except pygame.error as e:
        print(f"Pygame error occurred: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")
    finally:
        # Ensure background tracking is stopped on exit
        stop_tracking_service()
        pygame.quit()

if __name__ == "__main__":
    main()
