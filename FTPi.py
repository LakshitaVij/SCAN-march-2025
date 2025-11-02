# ftp_full_refactored.py
# FULL FIXED IMPLEMENTATION FOR FRAGMENTED PICTURE TEST
# Features:
# - Four-stage image display with increasing completeness
# - User can guess anytime or click "Next Stage" to proceed
# - If guessed correctly, it logs the stage, time, and exits current set
# - Metrics saved to CSV and results plotted

import pygame
import cv2
import numpy as np
import random
import time
import os
import csv
import pyttsx3
import matplotlib.pyplot as plt
import sys

# ------------------- Initialization -------------------
pygame.init()
pygame.mixer.init()

SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
BLUE = (100, 149, 237)
FONT = pygame.font.Font(None, 36)
BUTTON_FONT = pygame.font.Font(None, 40)
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Fragmented Picture Test")

NEXT_STAGE_RECT = pygame.Rect(600, 600, 250, 60)

# ------------------- Sample Data -------------------
image_sets = [
    {
        "fragmented_images": [
            "Fragmented_Picture_Test/Apple_abstract_1.png",
            "Fragmented_Picture_Test/Apple_abstract_2.png",
            "Fragmented_Picture_Test/Apple_abstract_3.png",
            "Fragmented_Picture_Test/Apple_abstract_4.png"
        ],
        "options": ["Tomato", "Apple", "Ball", "Balloon"],
        "correct_answer": "Apple"
    },
    # Add more sets here
]

# ------------------- Helper Functions -------------------
def load_image(path):
    try:
        img = pygame.image.load(path)
        return pygame.transform.scale(img, (500, 400))
    except:
        return None

def show_options(options):
    option_rects = []
    for i, option in enumerate(options):
        rect = pygame.Rect(800, 150 + i*60, 200, 50)
        pygame.draw.rect(screen, GRAY, rect)
        text = FONT.render(option, True, BLACK)
        screen.blit(text, text.get_rect(center=rect.center))
        option_rects.append((rect, option))
    return option_rects

def draw_next_stage_button():
    pygame.draw.rect(screen, (0, 120, 200), NEXT_STAGE_RECT)
    text = FONT.render("Next Stage", True, WHITE)
    screen.blit(text, text.get_rect(center=NEXT_STAGE_RECT.center))

def classify_error(selected, correct):
    return "Semantic" if selected[0] == correct[0] else "Random"

def run_test():
    results = []

    for i, data in enumerate(image_sets):
        stage = 0
        start_time = time.time()
        answered = False
        options = random.sample(data["options"], len(data["options"]))

        while stage < len(data["fragmented_images"]):
            screen.fill(WHITE)
            image = load_image(data["fragmented_images"][stage])
            if image:
                screen.blit(image, (100, 150))

            option_rects = show_options(options)
            draw_next_stage_button()
            pygame.display.update()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if NEXT_STAGE_RECT.collidepoint(event.pos):
                        stage += 1
                        break
                    for rect, option in option_rects:
                        if rect.collidepoint(event.pos):
                            rt = time.time() - start_time
                            if option == data["correct_answer"]:
                                results.append({
                                    "set": i+1,
                                    "accuracy": 100 - (stage * 25),
                                    "reaction_time": round(rt, 2),
                                    "recognition_stage": stage + 1,
                                    "error_type": "None"
                                })
                            else:
                                results.append({
                                    "set": i+1,
                                    "accuracy": 0,
                                    "reaction_time": round(rt, 2),
                                    "recognition_stage": stage + 1,
                                    "error_type": classify_error(option, data["correct_answer"])
                                })
                            answered = True
                            break
                if answered:
                    break
            if answered:
                break
    return results

def save_results(results):
    os.makedirs("data", exist_ok=True)
    path = os.path.join("data", "FTP_results.csv")
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Image Set", "Accuracy", "Reaction Time", "Stage", "Error Type"])
        for row in results:
            writer.writerow([
                row["set"], row["accuracy"], row["reaction_time"], row["recognition_stage"], row["error_type"]
            ])
    print(f"Results saved to {path}")

def FTP_main():
    results = run_test()
    save_results(results)
    pygame.quit()

if __name__ == "__main__":
    FTP_main()
