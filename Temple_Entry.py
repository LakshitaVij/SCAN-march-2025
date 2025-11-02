import pygame
import sys

def show_temple_entry_scene():
    pygame.init()
    
    # Create a window (adjust size as needed)
    screen_width, screen_height = 1366, 768
    screen = pygame.display.set_mode((screen_width, screen_height))
    pygame.display.set_caption("Temple Entry Scene")

    # Load background image
    background = pygame.image.load("assets/Temple_Entry.png")
    # Optionally scale the image to fit the screen
    background = pygame.transform.scale(background, (screen_width, screen_height))

    # Initialize mixer and play sound
    pygame.mixer.init()
    pygame.mixer.music.load("assets/birds_chirping.mp3")
    pygame.mixer.music.set_volume(1.0)  # Adjust volume as needed
    pygame.mixer.music.play()

    # Track start time
    start_time = pygame.time.get_ticks()

    running = True
    while running:
        # Check if 4 seconds have passed
        current_time = pygame.time.get_ticks()
        if current_time - start_time >= 4000:  # 4000 ms = 4 seconds
            running = False
            pygame.mixer.music.stop()
            break

        # Handle events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        # Draw background
        screen.blit(background, (0, 0))
        pygame.display.flip()

    # Play voice after 4 seconds
    pygame.mixer.music.load("assets/Temple_Entry.mp3")  # Load the voice file
    pygame.mixer.music.play()  # Play the voice

    # Wait for the voice to finish
    while pygame.mixer.music.get_busy():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

    # Fade out the screen
    fade_surface = pygame.Surface((screen_width, screen_height))
    fade_surface.fill((0, 0, 0))  # Fill with black
    for alpha in range(0, 255, 5):  # Fade out effect
        fade_surface.set_alpha(alpha)
        screen.blit(background, (0, 0))
        screen.blit(fade_surface, (0, 0))
        pygame.display.flip()
        pygame.time.delay(30)  # Delay for fade effect

    # Return True once the scene is done
    return True

if __name__ == "__main__":
    result = show_temple_entry_scene()
    print("Function returned:", result)
