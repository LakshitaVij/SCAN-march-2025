import pygame
import time
import os
import sys

def run_spell_backwards_game():
    # === Setup ===
    pygame.init()
    WIDTH, HEIGHT = 1366, 768
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Spell Backwards Game")

    font_path = "fonts/Nirmala.ttf"
    font_large = pygame.font.Font(font_path, 50)
    font_medium = pygame.font.Font(font_path, 20)

    background_image = pygame.image.load("assets/Temple.png")
    background_image = pygame.transform.scale(background_image, (WIDTH, HEIGHT))

    submit_rect = pygame.Rect(WIDTH // 2 - 160, HEIGHT - 150, 120, 60)
    clear_rect = pygame.Rect(WIDTH // 2 + 40, HEIGHT - 150, 120, 60)
    input_box_rect = pygame.Rect(WIDTH //2  - 200, 500, 600, 60)

    WORDS = ["apple", "brain", "clean", "heavy", "chair"]
    user_inputs = []
    correct_count = 0

    def show_instruction():
        screen.fill((0, 0, 0))
        lines = [
            "Welcome to the Spell Backwards Game!",
            "A word will appear for 5 seconds.",
            "You will then have 60 seconds to type the word backwards.",
            "Press Submit to enter or Clear to retype.",
            "Press SPACE to start..."
        ]
        y_offset = 200
        for line in lines:
            text = font_medium.render(line, True, (255, 255, 255))
            text_rect = text.get_rect(center=(WIDTH // 2, y_offset))
            screen.blit(text, text_rect)
            y_offset += 50
        pygame.display.update()
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    waiting = False

    def show_word(word):
        screen.blit(background_image, (0, 0))
        text = font_large.render(word, True, (0, 0, 0))
        screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 100))
        pygame.display.update()
        time.sleep(5)

        screen.blit(background_image, (0, 0))
        wait_text = font_medium.render("Get ready to spell the word backwards...", True, (0, 0, 0))
        screen.blit(wait_text, (WIDTH // 2 - wait_text.get_width() // 2, HEIGHT // 2))
        pygame.display.update()

        wait_start = time.time()
        while time.time() - wait_start < 2:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
            time.sleep(1)

    def draw_buttons_and_input(user_text):
        pygame.draw.rect(screen, (255, 255, 255), input_box_rect)
        pygame.draw.rect(screen, (0, 0, 0), input_box_rect, 2)

        trimmed_text = user_text
        while font_large.size(trimmed_text)[0] > input_box_rect.width - 20:
            trimmed_text = trimmed_text[1:]

        text_surface = font_large.render(trimmed_text, True, (0, 0, 0))
        screen.blit(text_surface, (input_box_rect.x + 10, input_box_rect.y + 10))

        pygame.draw.rect(screen, (0, 255, 0), submit_rect)
        submit_text = font_medium.render("Submit", True, (0, 0, 0))
        screen.blit(submit_text, (
            submit_rect.centerx - submit_text.get_width() // 2,
            submit_rect.centery - submit_text.get_height() // 2
        ))

        pygame.draw.rect(screen, (255, 0, 0), clear_rect)
        clear_text = font_medium.render("Clear", True, (0, 0, 0))
        screen.blit(clear_text, (
            clear_rect.centerx - clear_text.get_width() // 2,
            clear_rect.centery - clear_text.get_height() // 2
        ))

    def get_user_typing_input(word):
        user_text = ""
        input_done = False
        while not input_done:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_BACKSPACE:
                        user_text = user_text[:-1]
                    elif event.key == pygame.K_RETURN:
                        input_done = True
                    else:
                        user_text += event.unicode
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if submit_rect.collidepoint(event.pos):
                        input_done = True
                    elif clear_rect.collidepoint(event.pos):
                        user_text = ""

            screen.blit(background_image, (0, 0))
            prompt = font_medium.render("Type the word backwards:", True, (0, 0, 0))
            screen.blit(prompt, (WIDTH // 2 - prompt.get_width() // 2, 300))
            draw_buttons_and_input(user_text)
            pygame.display.update()
        return user_text.strip()

    show_instruction()
    for word in WORDS:
        show_word(word)
        user_input = get_user_typing_input(word)
        user_inputs.append((word, user_input))
        if user_input.lower() == word[::-1].lower():
            correct_count += 1

    percent_correct = round((correct_count / len(WORDS)) * 100, 2)
    data_dict = {
        "spell_backwards: % correct": percent_correct
    }

    return data_dict
