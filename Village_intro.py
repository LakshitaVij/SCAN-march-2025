import pygame
import sys

def run_village_intro():
    # Initialize Pygame
    pygame.init()

    # Screen dimensions
    SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Neuroscan360")

    # Load assets
    background = pygame.image.load("assets/village_intro.png")
    background = pygame.transform.scale(background, (SCREEN_WIDTH, SCREEN_HEIGHT))

    boatman = pygame.image.load("assets/boatman.png")
    boatman = pygame.transform.scale(boatman, (200, 200))  # Resize for boat size

    indian_boy = pygame.image.load("assets/indian_boy.png")  # Ensure this file exists
    indian_boy = pygame.transform.scale(indian_boy, (450, 650))  # Resize as needed

    # Load background music and voice-over
    pygame.mixer.init()
    pygame.mixer.music.load("assets/birds_chirping.mp3")  # Background music
    pygame.mixer.music.play(-1)  # Loop indefinitely
    voice_over = pygame.mixer.Sound("assets/will_you_come_to_see.mp3")  # Ensure this file exists

    # Define waypoints for boat movement
    waypoints = [
        (520, 520),
        (540, 540),
        (550, 550),
        (560, 560),
        (580, 580),  # **Boatman stops at this point**
        (600, 600)   # Final point (won't be reached)
    ]

    # Initial position and movement variables
    current_index = 0
    boatman_x, boatman_y = waypoints[current_index]
    speed = 1

    # Flags for transition
    boatman_reached_blur_point = False
    blurred_screen = False
    voice_played = False
    button_active = False

    # Button properties
    button_font = pygame.font.Font(None, 50)
    button_text = button_font.render("Yes, let's go", True, (255, 255, 255))
    button_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 150, 200, 80)

    running = True
    while running:
        screen.blit(background, (0, 0))  # Draw background

        if not boatman_reached_blur_point:
            # Boatman movement
            screen.blit(boatman, (boatman_x, boatman_y))

            if current_index < len(waypoints) - 2:  # Stop at second last point
                next_x, next_y = waypoints[current_index + 1]
                dx, dy = next_x - boatman_x, next_y - boatman_y
                distance = (dx ** 2 + dy ** 2) ** 0.5

                if distance < speed:  # Switch to next waypoint
                    current_index += 1
                else:
                    boatman_x += speed * (dx / distance)
                    boatman_y += speed * (dy / distance)
            else:
                boatman_reached_blur_point = True
                blurred_screen = True  # Trigger blur effect

        if blurred_screen:
            # Create a single strong blur effect
            blur_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            blur_surface.fill((0, 0, 0))  # Black overlay
            blur_surface.set_alpha(200)  # Strong blur effect
            screen.blit(blur_surface, (0, 0))  # Apply blur

            # Display the Indian boy on the left side
            screen.blit(indian_boy, (100, SCREEN_HEIGHT // 2 - 250))  # Position on the left side

            if not voice_played:
                voice_over.play()
                voice_played = True  # Ensure voice-over plays only once

        # Once the voice-over finishes, show the **3D button**
        if voice_played and not pygame.mixer.get_busy():  # Check if audio is done
            button_active = True

        if button_active:
            # Draw 3D button effect
            pygame.draw.rect(screen, (50, 50, 50), button_rect.move(5, 5), border_radius=10)  # Shadow
            pygame.draw.rect(screen, (0, 150, 0), button_rect, border_radius=10)  # Main button
            pygame.draw.rect(screen, (255, 255, 255), button_rect, 3, border_radius=10)  # Border

            # Render text on button
            text_rect = button_text.get_rect(center=button_rect.center)
            screen.blit(button_text, text_rect)

        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.MOUSEBUTTONDOWN and button_active:
                if button_rect.collidepoint(event.pos):
                    running = False  # Exit game

        pygame.display.update()
        pygame.time.delay(30)

    
    return "village_intro_completed"  # Return a string indicating completion


