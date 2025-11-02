import pygame
import sys
import calendar
from datetime import datetime
from config.settings import SCREEN_WIDTH, SCREEN_HEIGHT
import pyttsx3

def speak_text(text):
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()

def select_date_calendar(screen, default_year=2024, default_month=11):
    pygame.font.init()
    font = pygame.font.Font(None, 36)
    arrow_font = pygame.font.Font(None, 48)
    instruction_font = pygame.font.Font(None, 28)
    
    # Use provided defaults for initial display
    year = default_year
    month = default_month

    running = True
    selected_date = None

    while running:
        screen.fill((255, 255, 255))
        
        # Display instruction text at the top of the screen
        instruction_text = instruction_font.render("Please choose today's date", True, (0, 0, 0))
        instruction_rect = instruction_text.get_rect(center=(SCREEN_WIDTH // 2, 20))
        screen.blit(instruction_text, instruction_rect)
        
        # Draw the month and year title
        title_text = font.render(f"{calendar.month_name[month]} {year}", True, (0, 0, 0))
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 50))
        screen.blit(title_text, title_rect)
        
        # Calculate the calendar grid
        cal = calendar.monthcalendar(year, month)
        week_days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        cell_width = 100
        cell_height = 60
        start_x = (SCREEN_WIDTH - cell_width * 7) // 2
        start_y = 100
        
        # Draw weekday headers
        for i, day in enumerate(week_days):
            day_text = font.render(day, True, (0, 0, 0))
            day_rect = day_text.get_rect(center=(start_x + i * cell_width + cell_width // 2, start_y))
            screen.blit(day_text, day_rect)
        
        # Use a list to store day rectangles and numbers
        day_rects = []  # each element is (rect, day)
        for row, week in enumerate(cal):
            for col, day in enumerate(week):
                if day != 0:
                    x = start_x + col * cell_width
                    y = start_y + (row + 1) * cell_height  # +1 for weekday header
                    rect = pygame.Rect(x, y, cell_width, cell_height)
                    pygame.draw.rect(screen, (200, 200, 200), rect, 1)  # draw cell border
                    day_text = font.render(str(day), True, (0, 0, 0))
                    day_text_rect = day_text.get_rect(center=rect.center)
                    screen.blit(day_text, day_text_rect)
                    day_rects.append((rect, day))
        
        # Draw navigation arrows
        left_arrow = arrow_font.render("<", True, (0, 0, 0))
        right_arrow = arrow_font.render(">", True, (0, 0, 0))
        left_rect = left_arrow.get_rect(center=(start_x - 50, start_y + cell_height))
        right_rect = right_arrow.get_rect(center=(start_x + 7 * cell_width + 50, start_y + cell_height))
        screen.blit(left_arrow, left_rect)
        screen.blit(right_arrow, right_rect)
        
        pygame.display.flip()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos
                # Navigate to previous month
                if left_rect.collidepoint(pos):
                    if month == 1:
                        month = 12
                        year -= 1
                    else:
                        month -= 1
                # Navigate to next month
                elif right_rect.collidepoint(pos):
                    if month == 12:
                        month = 1
                        year += 1
                    else:
                        month += 1
                else:
                    # Check if a day cell was clicked
                    for rect, day in day_rects:
                        if rect.collidepoint(pos):
                            selected_date = datetime(year, month, day)
                            running = False
                            break
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                    break

    return selected_date

def run_intro():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Neuroscan360")
    
    # Load image and audio assets for intro
    image_path = "assets/kamal_background.png"
    image = pygame.image.load(image_path)
    audio_path = "assets/kamal_intro.mp3"
    pygame.mixer.init()
    pygame.mixer.music.load(audio_path)
    pygame.mixer.music.play()
    
    def fade_out():
        fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        fade_surface.fill((0, 0, 0))
        for alpha in range(0, 255, 15):
            fade_surface.set_alpha(alpha)
            screen.blit(fade_surface, (0, 0))
            pygame.display.update()
            pygame.time.delay(50)
    
    def strong_blur(surface, intensity=10):
        for _ in range(intensity):
            surface = pygame.transform.smoothscale(surface, (surface.get_width() // 4, surface.get_height() // 4))
            surface = pygame.transform.smoothscale(surface, (surface.get_width() * 4, surface.get_height() * 4))
        return surface
    
    # Wait for the intro audio to finish playing
    while pygame.mixer.music.get_busy():
        screen.blit(image, (0, 0))
        pygame.display.update()
    
    blurred_image = strong_blur(image)
    
    # Button properties for "Let's Go"
    button_width, button_height = 200, 80
    button_rect = pygame.Rect((SCREEN_WIDTH - button_width) // 2, (SCREEN_HEIGHT - button_height) // 2 + 50, button_width, button_height)
    font = pygame.font.Font(None, 50)
    button_text = font.render("Let's Go", True, (0, 0, 0))
    button_color = (0, 255, 0)
    button_hover_color = (0, 200, 0)
    
    running = True
    while running:
        screen.blit(blurred_image, (0, 0))
        
        # Handle button hover effect
        mouse_pos = pygame.mouse.get_pos()
        if button_rect.collidepoint(mouse_pos):
            pygame.draw.rect(screen, button_hover_color, button_rect, border_radius=25)
        else:
            pygame.draw.rect(screen, button_color, button_rect, border_radius=25)
        
        # Draw button border and text
        pygame.draw.rect(screen, (0, 0, 0), button_rect, 3, border_radius=25)
        text_rect = button_text.get_rect(center=button_rect.center)
        screen.blit(button_text, text_rect)
        
        pygame.display.update()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "intro_kamal_completed"
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if button_rect.collidepoint(event.pos):
                    fade_out()
                    # Generate and play background voice prompt using pyttsx3
                    speak_text("Please   choose   today's   date")
                    # After the voice prompt, display the calendar for date selection.
                    selected_date = select_date_calendar(screen, default_year=2024, default_month=11)
                    print("Selected date:", selected_date)
                    return "intro_kamal_completed"
    
    return "intro_kamal_completed"

if __name__ == "__main__":
    result = run_intro()
    print("Kamal Intro result:", result)
