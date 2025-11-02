import pygame
import time
import os
import csv
import random
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from gtts import gTTS
from pygame import mixer
import seaborn as sns

# Pygame Initialization
pygame.init()
mixer.init()

SESSION_ID = str(int(time.time()))
print(f"Current SESSION_ID: {SESSION_ID}")

# Screen Setup
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Visual Association Test")

# Load Assets
background = pygame.image.load("assets/VAT_background.png")
background = pygame.transform.scale(background, (SCREEN_WIDTH, SCREEN_HEIGHT))
blur_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
blur_surface.fill((0, 0, 0))
blur_surface.set_alpha(200)
indian_boy = pygame.image.load("assets/indian_boy.png")
indian_boy = pygame.transform.scale(indian_boy, (450, 650))

# Game Data Paths
DATA_CSV_PATH = "data/VAT.csv"
PLOTS_PATH = "Plots/VAT_metrics.png"

# Image Sequences
images1 = ['VAT/bicycle_helmet.png', 'VAT/chair_clock.png', 'VAT/child_ballon.png', 'VAT/dog_ball.png', "VAT/nest_egg.png", "VAT/shoes_hat.png"]
images2 = ['VAT/bicycle.png', 'VAT/chair.png', 'VAT/child.png', 'VAT/dog.png', "VAT/nest.png", "VAT/shoes.png"]
answers = {'VAT/bicycle.png': 'helmet', 'VAT/chair.png': 'clock', 'VAT/child.png': 'balloon', 'VAT/dog.png': 'ball', 'VAT/nest.png': 'egg', 'VAT/shoes.png': 'hat'}
options_dict = {
    "helmet": ["helmet", "cap", "knee pad", "phone"],
    "clock": ["clock", "watch", "timer", "chair"],
    "balloon": ["balloon", "kite", "bubble", "bottle"],
    "ball": ["ball", "frisbee", "bat", "cat"],
    "egg": ["egg", "omelet", "shell", "book"],
    "hat": ["hat", "cap", "helmet", "pen"]
}
categories = {
    "helmet": "Objects", "clock": "Landmarks", "balloon": "Objects", 
    "ball": "Animals", "egg": "Objects", "hat": "Objects"
}

# Metrics
correct_count = 0
semantic_errors = 0
random_errors = 0
response_times = []
confidence_ratings = []
trial_categories = []
trial_numbers = []
session_initialized = False

# Helper: Central quit handling
def handle_quit_events():
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        yield event

# Metrics logging
def log_metrics(trial, user_response, response_time, category, correct_answer, confidence):
    global correct_count, semantic_errors, random_errors, session_initialized
    correct, error_type = classify_response(user_response, correct_answer)
    if correct:
        correct_count += 1
    elif error_type == "Semantic Error":
        semantic_errors += 1
    else:
        random_errors += 1

    response_times.append(response_time)
    confidence_ratings.append(confidence)
    trial_categories.append(category)
    trial_numbers.append(trial)

    os.makedirs("data", exist_ok=True)
    mode = "w" if not session_initialized else "a"
    with open(DATA_CSV_PATH, mode, newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not session_initialized:
            writer.writerow(["SessionID", "Trial", "Correct", "ResponseTime", "Category", "ErrorType", "Confidence"])
            session_initialized = True
        writer.writerow([SESSION_ID, trial, correct, response_time, category, error_type, confidence])

# Classify responses
def classify_response(user_response, correct_answer):
    if user_response == correct_answer:
        return True, "Correct"
    elif user_response in options_dict[correct_answer]:
        return False, "Semantic Error"
    else:
        return False, "Random Error"

# Play intro with quit handling
def play_intro():
    screen.blit(background, (0, 0))
    pygame.display.update()
    time.sleep(2.5)
    screen.blit(blur_surface, (0, 0))
    screen.blit(indian_boy, (SCREEN_WIDTH - 450, SCREEN_HEIGHT // 2 - 250))
    pygame.display.update()
    mixer.music.load("assets/VAT_Intro.mp3")
    mixer.music.play()
    while mixer.music.get_busy():
        handle_quit_events()
        pygame.time.wait(100)
    pygame.draw.rect(screen, (0, 150, 0), pygame.Rect(SCREEN_WIDTH//2 - 100, SCREEN_HEIGHT - 150, 240, 80), border_radius=10)
    font_obj = pygame.font.Font(None, 50)
    text_surf = font_obj.render("Let's Start", True, (255, 255, 255))
    screen.blit(text_surf, (SCREEN_WIDTH//2 - 60, SCREEN_HEIGHT - 130))
    pygame.display.update()
    waiting = True
    while waiting:
        for event in handle_quit_events():
            if event.type == pygame.MOUSEBUTTONDOWN:
                x, y = event.pos
                if SCREEN_WIDTH//2 - 100 <= x <= SCREEN_WIDTH//2 + 140 and SCREEN_HEIGHT - 150 <= y <= SCREEN_HEIGHT - 70:
                    waiting = False
    return True

# Display image with voice

def generate_voice(text, filename):
    filepath = f"assets/{filename}.mp3"
    if not os.path.exists(filepath):
        tts = gTTS(text=text, lang='en', tld="co.in")
        tts.save(filepath)
    return filepath

def display_image_with_voice(image, voice_text, i):
    img = pygame.image.load(f"assets/{image}")
    img = pygame.transform.scale(img, (420, 420))
    screen.blit(background, (0, 0))
    screen.blit(img, (690, 80))
    pygame.display.update()
    if i == 0 and voice_text:
        voice_path = generate_voice(voice_text, "instruction")
        mixer.music.load(voice_path)
        mixer.music.play()
        while mixer.music.get_busy():
            handle_quit_events()
            pygame.time.wait(100)
    time.sleep(5)

# MCQ display

def show_mcq_with_instruction(image, correct_answer, is_first_call=False):
    img = pygame.image.load(f"assets/{image}")
    img = pygame.transform.scale(img, (400, 300))
    screen.blit(background, (0, 0))
    screen.blit(img, (600, 200))
    instruction_voice = generate_voice("Identify the missing thing from the image and click on the correct option", "Missing_instruction")

    if is_first_call:
        mixer.music.load(instruction_voice)
        mixer.music.play()
        while mixer.music.get_busy():
            handle_quit_events()
            pygame.time.wait(100)

    repeat_button = pygame.Rect(SCREEN_WIDTH - 320, SCREEN_HEIGHT - 100, 300, 80)
    pygame.draw.rect(screen, (0, 100, 255), repeat_button, border_radius=10)
    font_path = "fonts/Nirmala.ttf"
    font_obj = pygame.font.Font(font_path, 24)
    text_surf = font_obj.render("Repeat Instruction", True, (255, 255, 255))
    text_rect = text_surf.get_rect(center=repeat_button.center)
    screen.blit(text_surf, text_rect)

    options = options_dict[correct_answer]
    random.shuffle(options)
    buttons = []
    for idx, option in enumerate(options):
        rect = pygame.Rect(1000, 150 + idx * 80, 200, 60)
        pygame.draw.rect(screen, (255, 255, 255), rect, border_radius=10)
        text_surf = font_obj.render(option, True, (0, 0, 0))
        text_rect = text_surf.get_rect(center=rect.center)
        screen.blit(text_surf, text_rect)
        buttons.append((rect, option))

    pygame.display.update()
    attempts = 0
    start_time = time.time()
    while attempts < 3:
        for event in handle_quit_events():
            if event.type == pygame.MOUSEBUTTONDOWN:
                if repeat_button.collidepoint(event.pos):
                    mixer.music.load(instruction_voice)
                    mixer.music.play()
                for rect, option in buttons:
                    if rect.collidepoint(event.pos):
                        response_time = time.time() - start_time
                        correct, _ = classify_response(option, correct_answer)
                        confidence = max(1 - (attempts * 0.25), 0)
                        log_metrics(attempts + 1, option, response_time, categories[correct_answer], correct_answer, confidence)
                        if correct:
                            return True
                        else:
                            attempts += 1
                            if attempts < 3:
                                try_again_voice = generate_voice("Please try again", "try_again")
                                mixer.music.load(try_again_voice)
                                mixer.music.play()
        pygame.time.delay(50)
    return False

# Main function
def VAT_main():
    if not play_intro():
        return False

    for i, image in enumerate(images1):
        display_image_with_voice(image, "Please observe the image carefully and try to remember it." if i == 0 else "", i)

    for i, image in enumerate(images2):
        show_mcq_with_instruction(image, answers[image], is_first_call=(i == 0))

    avg_corr = (correct_count / len(trial_numbers)) * 100 if trial_numbers else 0
    avg_rt = np.mean(response_times) if response_times else 0
    data_dict = {
        'VAT-average correct': round(avg_corr, 2),
        'VAT-average response time': round(avg_rt, 2)
    }
    return data_dict

if __name__ == '__main__':
    result = VAT_main()
    print('VAT_main returned:', result)
    pygame.quit()
