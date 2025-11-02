import pygame
import cv2
import numpy as np
import random
import time
import matplotlib.pyplot as plt
import os
import csv
import pyttsx3
import sys
from datetime import datetime

# -------------------------------------------------------------------------
# Pygame and Mixer Initialization
# -------------------------------------------------------------------------
pygame.init()
pygame.mixer.init()
pygame.font.init()
HEIGHT, WIDTH = 1366, 768
font_style = "fonts/Nirmala.ttf"
font_medium = pygame.font.Font(font_style, 20)

def show_instruction_box(screen, font):
    instruction_text = [
        "Welcome to the Fragmented Picture Test (FTP)",
        "",
        "You will be shown a series of abstract images of an object.",
        "With each stage, the image becomes clearer.",
        "Choose the correct object from the options on the right.",
        "",
        "Click 'Next Stage' to reveal the next image if unsure.",
        "",
        "Press SPACE to start the test."
    ]

    screen.fill((0, 0, 0))  # Clear screen
    y_offset = 120

    for line in instruction_text:
        text = font.render(line, True, (255, 255, 255))
        text_rect = text.get_rect(center=(WIDTH // 2, y_offset))
        screen.blit(text, text_rect)
        y_offset += 50

    pygame.display.update()

    # Wait for SPACE key
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                waiting = False

# -------------------------------------------------------------------------
# Constants & Global Setup
# -------------------------------------------------------------------------
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
BLUE = (100, 149, 237)
FONT = pygame.font.Font(None, 36)
BUTTON_FONT = pygame.font.Font(None, 50)

# Timer
TIMER_LIMIT = 30

# Screen
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Fragmented Picture Test")

# Master CSV Setup
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
session_id = datetime.now().strftime("%Y%m%d-%H%M%S")
master_file = os.path.join(DATA_DIR, f"master_results_{session_id}.csv")

master_columns = [
    "ParticipantID", "Timestamp",
    "FTP - average accuracy",
    "FTP - average response time",
    "FTP - average confidence rating",
    "FTP - average recognition stage"
]

# Participant ID
participant_id = f"P-{random.randint(1000,9999)}"

# Assets
indian_boy = pygame.image.load("assets/indian_boy.png")
indian_boy = pygame.transform.scale(indian_boy, (450, 650))

# Button Rectangles
start_button_rect = pygame.Rect(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT - 150, 200, 80)
next_stage_rect = pygame.Rect(600, 600, 200, 60)

# -------------------------------------------------------------------------
# Image Sets
# -------------------------------------------------------------------------
image_sets = [
    {
        "label": "Apple",
        "images": [
            "Fragmented_Picture_Test/Apple_abstract_1.png",
            "Fragmented_Picture_Test/Apple_abstract_2.png",
            "Fragmented_Picture_Test/Apple_abstract_3.png",
            "Fragmented_Picture_Test/Apple_abstract_4.png"
        ],
        "options": ["Apple", "Tomato", "Ball", "Moon"],
        "correct": "Apple"
    },
    {
        "label": "Book",
        "images": [
            "Fragmented_Picture_Test/Book_abstract_1.png",
            "Fragmented_Picture_Test/Book_abstract_2.png",
            "Fragmented_Picture_Test/Book_abstract_3.png",
            "Fragmented_Picture_Test/Book_abstract_4.png"
        ],
        "options": ["Book", "Shirt", "Lake", "Mountain"],
        "correct": "Book"
    }
]

# -------------------------------------------------------------------------
# Quit Checker (Safe exit)
# -------------------------------------------------------------------------
def check_quit():
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return
        yield event

# -------------------------------------------------------------------------
# Helper Functions
# -------------------------------------------------------------------------
def show_image(image_path):
    img = pygame.image.load(image_path)
    img = pygame.transform.scale(img, (400, 400))
    rect = img.get_rect(center=(SCREEN_WIDTH//2 - 200, SCREEN_HEIGHT//2))
    screen.blit(img, rect)

def draw_options(options):
    btns = []
    x = SCREEN_WIDTH//2 + 100
    y = 250
    for opt in options:
        rect = pygame.Rect(x, y, 200, 50)
        pygame.draw.rect(screen, GRAY, rect)
        text = FONT.render(opt, True, BLACK)
        screen.blit(text, text.get_rect(center=rect.center))
        btns.append((rect, opt))
        y += 70
    return btns

def run_test():
    results = []
    for image_set in image_sets:
        stage = 0
        correct = False
        start_time = time.time()
        response_time = 0
        confidence = 0
        recog_stage = 0
        acc = 0

        while stage < 4 and not correct:
            screen.fill(WHITE)
            show_image(image_set['images'][stage])
            buttons = draw_options(image_set['options'])
            pygame.draw.rect(screen, BLUE, next_stage_rect)
            next_text = FONT.render("Next Stage", True, WHITE)
            screen.blit(next_text, next_text.get_rect(center=next_stage_rect.center))
            pygame.display.flip()

            waiting = True
            while waiting:
                for event in check_quit():
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        pos = event.pos
                        if next_stage_rect.collidepoint(pos):
                            waiting = False
                            break
                        for rect, opt in buttons:
                            if rect.collidepoint(pos):
                                response_time = time.time() - start_time
                                confidence = max(1, 5 - (response_time / TIMER_LIMIT) * 4)
                                recog_stage = stage + 1
                                if opt == image_set['correct']:
                                    correct = True
                                    acc = (4 - stage) * 25
                                waiting = False
                                break
            stage += 1

        if not correct:
            response_time = TIMER_LIMIT
            confidence = 1
            recog_stage = 4

        results.append({
            "accuracy": acc,
            "reaction_time": round(response_time, 2),
            "confidence": round(confidence, 2),
            "stage": recog_stage
        })
    return results

def save_to_master(metrics):
    avg_accuracy = np.mean([m['accuracy'] for m in metrics])
    avg_rt = np.mean([m['reaction_time'] for m in metrics])
    avg_conf = np.mean([m['confidence'] for m in metrics])
    avg_stage = np.mean([m['stage'] for m in metrics])

    row = [
        participant_id,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        round(avg_accuracy, 2),
        round(avg_rt, 2),
        round(avg_conf, 2),
        round(avg_stage, 2)
    ]
    write_header = not os.path.exists(master_file)
    with open(master_file, 'a', newline='') as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(master_columns)
        writer.writerow(row)

# -------------------------------------------------------------------------
# Run
# -------------------------------------------------------------------------
def FTP_main():
    results = run_test()
    avg_accuracy = np.mean([m['accuracy'] for m in results])
    avg_rt = np.mean([m['reaction_time'] for m in results])
    avg_conf = np.mean([m['confidence'] for m in results])
    avg_stage = np.mean([m['stage'] for m in results])

    save_to_master(results)

    return {
        "FTP - average accuracy": round(avg_accuracy, 2),
        "FTP - average response time": round(avg_rt, 2),
        "FTP - average confidence rating": round(avg_conf, 2),
        "FTP - average recognition stage": round(avg_stage, 2)
    }

def run_ftp():
    show_instruction_box(screen, font_medium)
    return FTP_main()

if __name__ == "__main__":
    result = run_ftp()  # ✅ Use this instead of calling FTP_main() directly
    print("FTP Results:", result)

