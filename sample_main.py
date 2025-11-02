import pygame
import os
import time
import subprocess
from gtts import gTTS
from moviepy.editor import VideoFileClip
from pydub import AudioSegment
from pydub.playback import play
import threading

# Paths for assets
INTRO_VIDEO = "videos/Intro_boat_scene.mp4"  # First video
INTRO_ITMT = "videos/frog_ITMT.mp4"  # Second video
ITMT_CODE = "ITMT.py"  # Python script to run
INTRO_RECOG = "videos/Recognition_Test.mp4"
RECOG_CODE = "Recognition_Test.py"
INTRO_BOAT = "videos/Intro_boat_scene.mp4"
MATH_TEST = "Math_Test.py"
INTRO_FTB = "videos/FTB_Intro.mp4"
FTB_TEST = "_FTB.py"
TEMPLE_INTRO = "videos/Temple_Entry.mp4"
NUMBER_SEQUENCE = "videos/Number_Sequence.mp4"
NUMBER_SEQUENCE_CODE = "Number_Sequence.py"

# Initialize pygame
pygame.init()
pygame.mixer.quit()  # Avoid conflicts with external audio playback

# Set screen to fullscreen
SCREEN_WIDTH, SCREEN_HEIGHT = pygame.display.Info().current_w, pygame.display.Info().current_h
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("The Enchanted River")

# Function to generate and play speech in the background
def speak(text, filename="speech.mp3"):
    tts = gTTS(text=text, lang="en")
    tts.save(filename)
    audio = AudioSegment.from_mp3(filename)

    # Play in a separate thread to avoid blocking pygame loop
    threading.Thread(target=play, args=(audio,)).start()
    return len(audio) / 1000  # Return duration of the speech

# Function to play video inside pygame
def play_video(video_path):
    clip = VideoFileClip(video_path).resize((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()
    start_time = pygame.time.get_ticks()

    while (pygame.time.get_ticks() - start_time) < (clip.duration * 1000):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()

        frame = clip.get_frame((pygame.time.get_ticks() - start_time) / 1000)
        frame_surface = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
        screen.blit(pygame.transform.scale(frame_surface, (SCREEN_WIDTH, SCREEN_HEIGHT)), (0, 0))

        pygame.display.update()
        clock.tick(30)

# Function to create a fade effect
def fade_out(duration=1):
    fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade_surface.fill((0, 0, 0))  # Black fade

    for alpha in range(0, 256, int(255 / (duration * 60))):  # Adjust based on FPS
        fade_surface.set_alpha(alpha)
        screen.blit(fade_surface, (0, 0))
        pygame.display.update()
        pygame.time.delay(int(1000 / 60))  # Frame delay for smooth fade-out

#------------------Introduction--------------------------------
speech_duration = speak("Welcome to the enchanted river, young traveler. Are you ready for adventure?")
time.sleep(1)  
play_video(INTRO_VIDEO)
fade_out()

#----------------------------ITMT------------------------------
speech_duration = speak("Get ready You are about to face your first challenge.")
time.sleep(1)  
play_video(INTRO_ITMT)
fade_out()
subprocess.run(["python", ITMT_CODE])

#----------------------------RECOGNITION TEST------------------------------
speech_duration = speak("Get ready You are about to face your Second challenge.")
time.sleep(1)  
play_video(INTRO_RECOG)
fade_out()
subprocess.run(["python", RECOG_CODE])

#-----------------------------MATH TEST---------------------------------------
speech_duration = speak("Get ready You are about to face your THird challenge.")
time.sleep(1)  
play_video(INTRO_BOAT)
fade_out()
subprocess.run(["python", MATH_TEST])

#----------------------------TEMPLE INTRO---------------------------------------
speech_duration = speak("This is the ancient temple that have various mysteries to unlock")
time.sleep(1)  
play_video(TEMPLE_INTRO)
fade_out()

#-----------------------------FTB GAME---------------------------------------
speech_duration = speak("Get ready You are about to face your Fourth challenge.")
time.sleep(1)  
play_video(INTRO_FTB)
fade_out()
subprocess.run(["python", FTB_TEST])

#--------------------------MATH SEQUENCE------------------------------------
speech_duration = speak("Get ready You are about to face your Fifth challenge.")
time.sleep(1)  
play_video(NUMBER_SEQUENCE)
fade_out()
subprocess.run(["python", NUMBER_SEQUENCE_CODE])

fade_out()