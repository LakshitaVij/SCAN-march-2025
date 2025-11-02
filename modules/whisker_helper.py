# modules/whisker_helper.py
import pygame
import cv2
import numpy as np
import threading
import sys
from modules.whiskers_voice import whiskers_voice

# Screen dimensions and colors
WIDTH, HEIGHT = 1366, 768
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)


def whiskers_explains(dialog, video_path, screen):
    """
    Embed video playback with Whiskers avatar and narration into the provided Pygame screen.
    """
    # Load Whiskers avatar image
    try:
        whiskers_image = pygame.image.load("./assets/indian_boy.png").convert_alpha()
        whiskers_image = pygame.transform.scale(whiskers_image, (300, 400))
    except Exception as e:
        print("Error loading Whiskers image:", e)
        whiskers_image = None

    # Start narration in background
    voice_thread = threading.Thread(target=whiskers_voice, args=(dialog,))
    voice_thread.start()

    # Open video
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("Error: Cannot open video file.")
        voice_thread.join()
        return

    clock = pygame.time.Clock()
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_count = 0

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        ret, frame = cap.read()
        if not ret or frame_count >= total_frames:
            # Stop only after voice narration ends
            if not voice_thread.is_alive():
                break
        else:
            # Process and blit frame
            frame = cv2.resize(frame, (640, 360))
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame = np.rot90(frame, 3)
            frame = cv2.flip(frame, 1)
            surface = pygame.surfarray.make_surface(frame)

            screen.fill(WHITE)
            pygame.draw.rect(screen, WHITE, (500, 150, 680, 380))
            pygame.draw.rect(screen, BLACK, (500, 150, 680, 380), 5)
            screen.blit(surface, (510, 160))
            if whiskers_image:
                screen.blit(whiskers_image, (50, 160))
            pygame.display.flip()

            frame_count += 1
            clock.tick(30)

    cap.release()
    voice_thread.join()


def show_instruction(screen, font):
    """
    Play the instruction video with narration, then show a text reminder.
    """
    try:
        whiskers_explains(
            "Observe the video carefully. You'll repeatedly add or subtract numbers.",
            "assets/FTB.mp4",
            screen
        )
    except Exception as e:
        print("whiskers_explains error:", e)

    # After video, narrate prompt
    whiskers_voice("Please try to remember every number you enter.")

    # Display on-screen instruction text
    screen.fill(BLACK)
    msg = font.render(
        "Remember each result after adding or subtracting.",
        True, WHITE
    )
    screen.blit(
        msg,
        (WIDTH // 2 - msg.get_width() // 2, HEIGHT // 2)
    )
    pygame.display.flip()

    # Wait 3 seconds while handling events
    end_time = pygame.time.get_ticks() + 3000
    while pygame.time.get_ticks() < end_time:
        for evt in pygame.event.get():
            if evt.type == pygame.QUIT:
                pygame.quit()
                sys.exit()


# If run as script for testing
if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("FTB Instruction Test")
    font = pygame.font.Font(None, 36)

    show_instruction(screen, font)