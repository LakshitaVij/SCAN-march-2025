import os
import sys
import math
import pygame
import pyttsx3
import time
import threading

def generate_voice_instruction(text, filename):
    """
    Generates a voice instruction file using pyttsx3 if it doesn't already exist.
    """
    if not os.path.exists(filename):
        engine = pyttsx3.init()
        engine.setProperty('rate', 150)
        engine.setProperty('volume', 1.0)
        engine.save_to_file(text, filename)
        engine.runAndWait()
    return filename

def play_voice_instruction(text):
    """
    Plays the given voice instruction text by generating a WAV file and playing it.
    This function blocks in its own thread, allowing the main loop to run concurrently.
    """
    filename = "spiral_voice.wav"
    generate_voice_instruction(text, filename)
    try:
        voice_sound = pygame.mixer.Sound(filename)
        voice_sound.play()
        # Wait until the sound is done while processing events in this thread.
        while pygame.mixer.get_busy():
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
            pygame.time.delay(100)
    except Exception as e:
        print("Error playing voice instruction:", e)

def draw_arrowhead(surface, pt1, pt2, color):
    """
    Draws an arrowhead at pt2 for the line segment from pt1 to pt2.
    """
    angle = math.atan2(pt2[1] - pt1[1], pt2[0] - pt1[0])
    arrow_length = 20
    arrow_angle = math.pi / 6  # 30 degrees
    wing1 = (pt2[0] - arrow_length * math.cos(angle - arrow_angle),
             pt2[1] - arrow_length * math.sin(angle - arrow_angle))
    wing2 = (pt2[0] - arrow_length * math.cos(angle + arrow_angle),
             pt2[1] - arrow_length * math.sin(angle + arrow_angle))
    pygame.draw.polygon(surface, color, [pt2, wing1, wing2])

def generate_spiral(clockwise=True, size=(500, 500), bg_color=(255, 255, 255), spiral_color=(0, 0, 0)):
    """
    Generates a spiral on a pygame.Surface with an arrow indicating drawing direction.
    The spiral is drawn clockwise (by default) or anticlockwise.
    """
    surface = pygame.Surface(size)
    surface.fill(bg_color)
    cx, cy = size[0] // 2, size[1] // 2
    a = 5       # initial radius offset
    b = 8       # spacing between spiral arms
    points = []
    turns = 4
    steps = 300
    if clockwise:
        theta_values = [i * (turns * 2 * math.pi / steps) for i in range(steps)]
    else:
        theta_values = [-i * (turns * 2 * math.pi / steps) for i in range(steps)]
    for theta in theta_values:
        r = a + b * abs(theta)
        x = cx + r * math.cos(theta)
        y = cy + r * math.sin(theta)
        points.append((int(x), int(y)))
    if len(points) > 1:
        pygame.draw.lines(surface, spiral_color, False, points, 4)
        draw_arrowhead(surface, points[-2], points[-1], spiral_color)
    return surface

def run_spiral_app():
    """
    Displays the spiral drawing instruction screen:
      - Left half: A reference spiral image (with directional arrow).
      - Right half: Neatly formatted instructions.
      - Bottom right: A round Submit button.
    The program automatically resizes based on the current screen dimensions.
    A voice instruction is played concurrently (via threading).
    Returns True when the user clicks the Submit button.
    """
    # Create or get the display surface.
    screen = pygame.display.get_surface()
    if screen is None:
        # Default to 1366×768 if no surface exists.
        screen = pygame.display.set_mode((1366, 768))
    pygame.display.set_caption("Spiral Drawing Task")
    SCREEN_WIDTH, SCREEN_HEIGHT = screen.get_size()

    # Ensure the mixer is initialized.
    if not pygame.mixer.get_init():
        pygame.mixer.init()

    # Define a pleasant color scheme.
    background_color = (240, 248, 255)  # AliceBlue
    panel_color = (255, 255, 255)
    panel_border_color = (200, 200, 200)
    text_color = (50, 50, 50)
    button_color = (70, 130, 180)         # SteelBlue
    button_hover_color = (100, 149, 237)    # CornflowerBlue
    spiral_bg_color = (255, 255, 255)
    spiral_line_color = (0, 0, 0)

    # Generate the reference spiral image on the left.
    spiral_width = SCREEN_WIDTH // 2 - 40
    spiral_height = int(SCREEN_HEIGHT * 0.8)
    spiral_img = generate_spiral(clockwise=True, size=(spiral_width, spiral_height),
                                 bg_color=spiral_bg_color, spiral_color=spiral_line_color)

    # Set up fonts.
    title_font = pygame.font.SysFont("Arial", int(SCREEN_WIDTH * 0.03), bold=True)
    instr_font = pygame.font.SysFont("Arial", int(SCREEN_WIDTH * 0.02))

    # Define neatly wrapped instruction text.
    instructions = [
        "Spiral Drawing Task",
        "",
        "Please Draw the spiral shown on the left",
        "onto the board to the right of you.",
        "",
        "When you are finished, click the",
        " Submit button on the board and below to continue."
    ]

    # Voice instruction text.
    voice_text = ("Please replicate the spiral shown on the left onto your drawing board, then click the round submit button to continue.")
    # Start voice playback concurrently.
    threading.Thread(target=play_voice_instruction, args=(voice_text,), daemon=True).start()

    # Define the round submit button dimensions and position.
    button_radius = int(SCREEN_WIDTH * 0.03)
    button_x = SCREEN_WIDTH - button_radius - 30
    button_y = SCREEN_HEIGHT - button_radius - 30
    submit_button_rect = pygame.Rect(button_x - button_radius, button_y - button_radius,
                                     button_radius * 2, button_radius * 2)

    running = True
    clock = pygame.time.Clock()

    while running:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if submit_button_rect.collidepoint(event.pos):
                    running = False

        # Draw the background.
        screen.fill(background_color)

        # Draw the spiral image on the left.
        spiral_rect = spiral_img.get_rect()
        spiral_rect.left = 20
        spiral_rect.centery = SCREEN_HEIGHT // 2
        screen.blit(spiral_img, spiral_rect)

        # Draw a neat panel on the right for instructions.
        panel_rect = pygame.Rect(SCREEN_WIDTH // 2 + 20, 50, SCREEN_WIDTH // 2 - 40, SCREEN_HEIGHT - 100)
        pygame.draw.rect(screen, panel_color, panel_rect, border_radius=15)
        pygame.draw.rect(screen, panel_border_color, panel_rect, 3, border_radius=15)

        # Render and display each line of instruction text.
        y_offset = panel_rect.top + 20
        for line in instructions:
            rendered_text = instr_font.render(line, True, text_color)
            text_rect = rendered_text.get_rect(centerx=panel_rect.centerx, y=y_offset)
            screen.blit(rendered_text, text_rect)
            y_offset += rendered_text.get_height() + 10

        # Draw the round submit button.
        current_button_color = button_hover_color if submit_button_rect.collidepoint(mouse_pos) else button_color
        pygame.draw.circle(screen, current_button_color, (button_x, button_y), button_radius)
        submit_text = instr_font.render("Submit", True, (255, 255, 255))
        submit_text_rect = submit_text.get_rect(center=(button_x, button_y))
        screen.blit(submit_text, submit_text_rect)

        pygame.display.flip()
        clock.tick(60)

    return True

if __name__ == "__main__":
    pygame.init()
    pygame.mixer.init()
    # Create the display with default dimensions if none exists.
    screen = pygame.display.set_mode((1366, 768))
    result = run_spiral_app()
    print("Spiral drawing task completed, returning:", result)
