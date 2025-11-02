import pygame
import sys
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
from Number_Sequence import Memory_game_main, main_menu
from Garden_Intro import garden_entry_scene
from Recall_Recognition import recall_recog_main
from _FTB import FTB_main
from FTP import FTP_main
from Thankyou import show_thank_you_scene
from thumb_index import main as thumb_index_distance_tracker
from glabella import main as blink_detection_tracker
from PRT import main as hand_tremor_detection
from paragraph_analysis import run_app as run_paragraph_analysis

# Initialize Pygame
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("NeuroScan360")

def fade_out():
    if not pygame.get_init():
        return
    current_screen = pygame.display.get_surface()
    if current_screen is None:
        return
    fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade_surface.fill((0, 0, 0))
    for alpha in range(0, 255, 15):  # Faster fade-out effect
        fade_surface.set_alpha(alpha)
        current_screen.blit(fade_surface, (0, 0))
        pygame.display.update()
        pygame.time.delay(50)


def main():
    try:
        # Run the intro first
        if FTP_main():
            fade_out()
            if intro() == "intro_completed":
                print("------------------Intro Completed-------------------------")
                fade_out()

                if get_user_name():
                    print("--------------Details taken from user-----------------")
                    fade_out()

                    if run_intro() == "intro_kamal_completed":
                        print("--------------Kamal Introduced-----------------")
                        fade_out()

                        if run_village_intro() == "village_intro_completed":
                            print("--------------Village Introduced-----------------")
                            fade_out()

                            # Run the ITMT game and check if it completed successfully
                            if run_ITMT():
                                print("--------------ITMT Completed-----------------")
                                fade_out()

                                if recog_test_main():
                                    print("--------------Recognition Test Completed-----------------")
                                    fade_out()

                                    if Math_test_main():
                                        print("--------------Math Adaptive Test Completed-----------------")
                                        fade_out()

                                        # Add a print statement to check if we reach this point
                                        print("Proceeding to show temple scene...")
                                        if show_temple_scene():
                                            print("--------------Temple scene Introduced-----------------")
                                            fade_out()

                                            if show_temple_entry_scene():
                                                print("--------------Entering the Temple-----------------")
                                                fade_out()

                                                if main_menu():
                                                    print("--------------Number Sequence Completed-----------------")
                                                    fade_out() 

                                                    if FTB_main():
                                                        fade_out()

                                                        if VAT_main():
                                                            print("--------------VAT Completed-----------------")
                                                            fade_out()

                                                            if garden_entry_scene():
                                                                fade_out()

                                                                if recall_recog_main():
                                                                    fade_out()


                                                                    if run_paragraph_analysis():
                                                                        print("--------------Paragraph Analysis Completed-----------------")
                                                                        fade_out()
                                                                        if thumb_index_distance_tracker:
                                                                            thumb_index_distance_tracker()
                                                                            if blink_detection_tracker():
                                                                                print("Blink Detection Test Passed")
                                                                                if hand_tremor_detection():
                                                                                    print("Hand Tremor Detection Test Passed")
                                                                                    if show_thank_you_scene():
                                                                                        print("--------------Thank You Scene Completed-----------------")
                                                            
                                    
    except pygame.error as e:
        print(f"Pygame error occurred: {e}")
    except Exception as e:
        print(f"Unexpected error: {e}")
    finally:
        pygame.quit()
if __name__ == "__main__":
    main()
