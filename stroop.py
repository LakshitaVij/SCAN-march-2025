import os
import time
import pygame
import sys
import random

pygame.init()
pygame.font.init()

# Screen settings
WIDTH, HEIGHT = 1366, 768
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Butterfly Color Word Game")

# Fonts
FONT_STYLE = "fonts/Nirmala.ttf"
FONT_LARGE = pygame.font.Font(FONT_STYLE, 70)
FONT_MEDIUM = pygame.font.Font(FONT_STYLE, 30)

# Load images
bg = pygame.image.load("mountains.png")
bg = pygame.transform.scale(bg, (WIDTH, HEIGHT))
bfly = pygame.image.load("btfly.png")
bfly = pygame.transform.scale(bfly, (150, 150))

# Input + button settings
input_rect = pygame.Rect(WIDTH // 4, 600, 500, 60)
submit_rect = pygame.Rect(WIDTH // 2 - 160, HEIGHT - 120, 120, 50)
clear_rect = pygame.Rect(WIDTH // 2 + 40, HEIGHT - 120, 120, 50)

# Word-color mapping
WORD_COLOR_MAP = {
    "red": (0, 0, 255),      # blue
    "blue": (255, 255, 0),   # yellow
    "yellow": (0, 255, 0),   # green
    "green": (255, 0, 0),    # red
    "orange": (255, 255, 0)  # yellow
}

# Reverse map for scoring
RGB_TO_NAME = {
    (0, 0, 255): "blue",
    (255, 255, 0): "yellow",
    (0, 255, 0): "green",
    (255, 0, 0): "red"
}

def show_instruction():
    screen.fill((0, 0, 0))
    lines = [
        "Watch the butterfly carry a word!",
        "Remember the COLOR of the word (not the word itself).",
        "After it flies, you'll be asked to enter the color.",
        "Press SPACE to start."
    ]
    y = 200
    for line in lines:
        rendered = FONT_MEDIUM.render(line, True, (255, 255, 255))
        screen.blit(rendered, (WIDTH // 2 - rendered.get_width() // 2, y))
        y += 50
    pygame.display.update()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                return

def butterfly_fly(word, color):
    start_x = -bfly.get_width()
    end_x = WIDTH
    y = HEIGHT // 3
    duration = 5
    start_time = time.time()

    while time.time() - start_time < duration:
        t = (time.time() - start_time) / duration
        x = int(start_x + t * (end_x - start_x))
        screen.blit(bg, (0, 0))
        screen.blit(bfly, (x, y))
        word_render = FONT_LARGE.render(word, True, color)
        screen.blit(word_render, (x + 60, y - 50))
        pygame.display.update()
        time.sleep(0.01)

def wait(seconds):
    screen.blit(bg, (0, 0))
    pygame.display.update()
    time.sleep(seconds)

def get_input(correct_color_name):
    user_text = ""
    input_done = False
    start_time = time.time()
    while not input_done and time.time() - start_time < 5:
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN:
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

        screen.blit(bg, (0, 0))
        prompt = FONT_LARGE.render("What was the COLOR of the word?", True, (255, 255, 255))
        screen.blit(prompt, (WIDTH // 2 - prompt.get_width() // 2, 400))

        # Input box
        pygame.draw.rect(screen, (255, 255, 255), input_rect)
        pygame.draw.rect(screen, (0, 0, 0), input_rect, 2)
        txt_surface = FONT_LARGE.render(user_text, True, (0, 0, 0))
        screen.blit(txt_surface, (input_rect.x , input_rect.y - 30))

        # Submit and Clear buttons
        pygame.draw.rect(screen, (0, 255, 0), submit_rect)
        screen.blit(FONT_MEDIUM.render("Submit", True, (0, 0, 0)), (submit_rect.x + 10, submit_rect.y + 10))
        pygame.draw.rect(screen, (255, 0, 0), clear_rect)
        screen.blit(FONT_MEDIUM.render("Clear", True, (0, 0, 0)), (clear_rect.x + 10, clear_rect.y + 10))

        pygame.display.update()
    return user_text.strip().lower()

def run_stroop():
    show_instruction()

    words = list(WORD_COLOR_MAP.items())
    random.shuffle(words)
    score = 0

    for word, rgb in words:
        butterfly_fly(word, rgb)
        wait(10)
        answer = get_input(RGB_TO_NAME[rgb])
        if answer == RGB_TO_NAME[rgb].lower():
            score += 1

    percent_correct = round((score / len(words)) * 100, 2)
    data_dict = {"stroop % correct": percent_correct}

    return data_dict

# If you want to test directly:
if __name__ == '__main__':
    result = run_stroop()
    print(result)