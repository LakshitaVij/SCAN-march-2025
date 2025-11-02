import pygame
import sys
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT

def intro():
    pygame.init()
    
    # Load background image
    background = pygame.image.load("assets/intro_background.png")
    
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Neuroscan-360 Phase 1")
    
    # Define colors
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    GRAY = (200, 200, 200)
    DARK_GRAY = (100, 100, 100)
    
    # Load font
    font_path = "fonts/Elika Gorica Regular.ttf"
    font = pygame.font.Font(font_path, 50)
    
    # Define text
    text = "Welcome to Neuroscan 360"
    text_surface = font.render(text, True, BLACK)
    text_rect = text_surface.get_rect(center=((SCREEN_WIDTH // 2) + 20 , SCREEN_HEIGHT // 3))
    
    # Button properties
    button_text = "Continue"
    button_font = pygame.font.Font(None, 48)
    button_surface = button_font.render(button_text, True, BLACK)
    button_rect = button_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 1.7))
    button_bg_rect = pygame.Rect(button_rect.x - 20, button_rect.y - 10, button_rect.width + 40, button_rect.height + 20)
    
    # Load and play background music at a low volume
    pygame.mixer.init()
    pygame.mixer.music.load("assets/intro_music.mp3")  # Ensure this file exists
    pygame.mixer.music.set_volume(0.2)  # Low volume background music
    pygame.mixer.music.play(-1)  # Loop indefinitely
    
    # Load and play voice-over
    voice_over = pygame.mixer.Sound("assets/intro_voice_over.mp3")  # Ensure this file exists
    voice_over.play()
    
    running = True
    while running:
        screen.blit(background, (0, 0))
        
        # Draw text
        screen.blit(text_surface, text_rect)
        
        # Draw 3D-like button
        pygame.draw.rect(screen, DARK_GRAY, button_bg_rect.move(3, 3), border_radius=10)  # Shadow
        pygame.draw.rect(screen, GRAY, button_bg_rect, border_radius=10)  # Main button
        pygame.draw.rect(screen, WHITE, button_bg_rect, 3, border_radius=10)  # Border
        screen.blit(button_surface, button_rect)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if button_bg_rect.collidepoint(event.pos):
                    return "intro_completed"
        
        pygame.display.update()


