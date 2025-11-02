import pygame
import sys
import pygame.mixer

def get_user_name():
    # Initialize pygame
    pygame.init()
    pygame.mixer.init()

    # Load background image
    bg_image = pygame.image.load("assets/scroll.png")

    # Load background music and voiceover
    pygame.mixer.music.load("assets/intro_music.mp3")
    pygame.mixer.music.play(-1)  # Loop indefinitely
    voiceover = pygame.mixer.Sound("assets/Name and age.mp3")
    voiceover.play()

    # Screen dimensions
    WIDTH, HEIGHT = bg_image.get_width(), bg_image.get_height()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Enter Name and Age")

    # Colors
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    GRAY = (200, 200, 200)
    DARK_GRAY = (100, 100, 100)

    # Fonts
    font = pygame.font.Font(None, 40)

    # Input box properties
    input_boxes = [
        pygame.Rect(WIDTH//2 - 100, HEIGHT//2 - 50, 200, 40),  # Name box
        pygame.Rect(WIDTH//2 - 100, HEIGHT//2 + 30, 200, 40)   # Age box
    ]
    active_box = None
    texts = ["", ""]  # Stores user input for name and age

    # Submit button properties
    submit_button = pygame.Rect(WIDTH//2 - 50, HEIGHT//2 + 120, 100, 40)
    cursor_visible = True
    cursor_timer = 0

    running = True
    while running:
        screen.blit(bg_image, (0, 0))  # Draw background

        # Render text with increased spacing
        name_text = font.render("Enter your Name", True, BLACK)
        age_text = font.render("Age", True, BLACK)
        screen.blit(name_text, (WIDTH//2 - name_text.get_width()//2, HEIGHT//2 - 100))
        screen.blit(age_text, (WIDTH//2 - age_text.get_width()//2, HEIGHT//2 - 10))

        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return "", ""
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if submit_button.collidepoint(event.pos):
                    return texts[0], texts[1]  # Return name and age
                for i, box in enumerate(input_boxes):
                    if box.collidepoint(event.pos):
                        active_box = i
                        break
                else:
                    active_box = None
            elif event.type == pygame.KEYDOWN and active_box is not None:
                if event.key == pygame.K_BACKSPACE:
                    texts[active_box] = texts[active_box][:-1]
                else:
                    texts[active_box] += event.unicode

        # Draw input boxes
        for i, box in enumerate(input_boxes):
            pygame.draw.rect(screen, WHITE, box)
            pygame.draw.rect(screen, BLACK if active_box == i else GRAY, box, 2)
            txt_surface = font.render(texts[i] + ("|" if active_box == i and cursor_visible else ""), True, BLACK)
            screen.blit(txt_surface, (box.x + 5, box.y + 5))

        # Draw 3D Submit Button
        pygame.draw.rect(screen, DARK_GRAY, (submit_button.x+2, submit_button.y+2, submit_button.width, submit_button.height))  # Shadow
        pygame.draw.rect(screen, BLACK, submit_button, 2)  # Border
        pygame.draw.rect(screen, WHITE, submit_button)  # Button Surface
        submit_text = font.render("Submit", True, BLACK)
        screen.blit(submit_text, (submit_button.x + (submit_button.width - submit_text.get_width()) // 2, submit_button.y + (submit_button.height - submit_text.get_height()) // 2))

        # Cursor blinking logic
        cursor_timer += 1
        if cursor_timer % 50 == 0:
            cursor_visible = not cursor_visible

        pygame.display.update()

    return texts[0], texts[1]

if __name__ == "__main__":
    name, age = get_user_name()
    print(f"Name: {name}, Age: {age}")
