import pygame
import sys
import time
import csv
import os
import random
import matplotlib.pyplot as plt
from pygame import mixer
import pandas as pd
from modules.whisker_helper import whiskers_explains

# Audio utility
from audio_utils import play_file, tts_to_file, speak

# Init
pygame.init()
pygame.font.init()
mixer.init()

SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Recall & Recognition Game")

WHITE, BLACK = (255, 255, 255), (0, 0, 0)
BUTTON_COLOR = (0, 150, 255)

button_font = pygame.font.Font(None, 50)
instruction_font = pygame.font.Font(None, 40)

data_dict = {}  # Declared globally to avoid NameError


def check_quit():
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            print("🛑 Quit event detected. Exiting cleanly.")
            pygame.quit()
            sys.exit()
        yield event



def load_image(path, size=None):
    try:
        img = pygame.image.load(path)
        if size:
            img = pygame.transform.scale(img, size)
        return img
    except Exception as e:
        print(f"Error loading image {path}: {e}")
        return pygame.Surface(size or (200, 200))


def fade_out(duration=300):
    fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade_surface.fill(BLACK)
    for alpha in range(0, 255, 5):
        fade_surface.set_alpha(alpha)
        screen.blit(fade_surface, (0, 0))
        pygame.display.update()
        pygame.time.delay(duration // 4)


def draw_button(rect, text, font):
    pygame.draw.rect(screen, BUTTON_COLOR, rect, border_radius=20)
    text_surf = font.render(text, True, WHITE)
    screen.blit(text_surf, text_surf.get_rect(center=rect.center))


# Assets
ASSET_DIR = "assets/Recall_Recog"
list_items = [f.split('.')[0] for f in os.listdir(ASSET_DIR) if f.endswith(".png")] if os.path.exists(ASSET_DIR) else []
list_items.sort()
item_images = {item: load_image(os.path.join(ASSET_DIR, f"{item}.png"), (200, 200)) for item in list_items}

target_items = ["apple", "blueberry", "lotus", "birds", "grapes"]
distractor_pool = [i for i in list_items if i.lower() not in [t.lower() for t in target_items]]

categories_dict = {
    "apple": "Fruits", "blueberry": "Fruits", "lotus": "Objects",
    "birds": "Animals", "grapes": "Fruits", "mango": "Fruits", "fruit": "Fruits"
}

clue_texts = {
    "apple": "It is a fruit, usually red or green.",
    "blueberry": "It is a blue coloured fruit.",
    "lotus": "It is our national flower.",
    "birds": "They fly in the sky.",
    "grapes": "They come in bunches and are sweet.",
    "mango": "It is known as the king of fruits.",
    "fruit": "It is a sweet or savory edible part of a plant."
}


def recall_recog_main(session_time):
    session_data = []

    intro_bg = load_image("assets/Recall_Recog_original_background.png", (SCREEN_WIDTH, SCREEN_HEIGHT))
    screen.blit(intro_bg, (0, 0))
    pygame.display.update()
    time.sleep(2.5)

    speak("Hey, I need your help here. Come fast")

    start_button_rect = pygame.Rect(SCREEN_WIDTH - 250, SCREEN_HEIGHT - 100, 180, 60)
    while True:
        screen.blit(intro_bg, (0, 0))
        draw_button(start_button_rect, "Let's Go", button_font)
        pygame.display.update()
        for event in check_quit():
            if event.type == pygame.MOUSEBUTTONDOWN and start_button_rect.collidepoint(event.pos):
                break
        else:
            continue
        break

    fade_out()

    memorization_bg = load_image("assets/Recall_Recog_Page_1_Reference.png", (SCREEN_WIDTH, SCREEN_HEIGHT))
    screen.blit(memorization_bg, (0, 0))
    pygame.display.update()
    speak("You will be provided with images. You need to remember the objects that were present in the fruit recognition game.")
    time.sleep(8)
    fade_out()

    recall_bg = load_image("assets/Recall_Recog_background_scroll.png", (SCREEN_WIDTH, SCREEN_HEIGHT))
    center_x, center_y = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 150
    offsets_x = [-200, 0, 200]

    for target in target_items:
        hasUsedCue, incorrectClicks, responded, correct_answer_given = False, 0, False, False
        response_time = 30

        screen.blit(recall_bg, (0, 0))
        correct_img = item_images.get(target)
        distractors = random.sample(distractor_pool, 2)
        options = [(target, correct_img)] + [(d, item_images[d]) for d in distractors]
        random.shuffle(options)

        for i, (_, opt_img) in enumerate(options):
            screen.blit(opt_img, (center_x + offsets_x[i], center_y))

        repeat_rect = pygame.Rect(50, SCREEN_HEIGHT - 80, 200, 50)
        clue_rect = pygame.Rect(SCREEN_WIDTH - 250, SCREEN_HEIGHT - 80, 200, 50)
        draw_button(repeat_rect, "Repeat", button_font)
        draw_button(clue_rect, "Clue", button_font)
        pygame.display.update()

        speak("Please select the object that you remember from the Fruit recognition game.")
        start_time = time.time()

        while time.time() - start_time < 30 and not responded:
            for event in check_quit():
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = event.pos
                    if repeat_rect.collidepoint(pos):
                        speak("Please select the object that you remember from the Fruit recognition game.")
                    elif clue_rect.collidepoint(pos):
                        speak(clue_texts.get(target, "No clue available."))
                        hasUsedCue = True
                    else:
                        for i, (opt_item, _) in enumerate(options):
                            rect = pygame.Rect(center_x + offsets_x[i], center_y, 200, 200)
                            if rect.collidepoint(pos):
                                response_time = round(time.time() - start_time, 3)
                                correct_answer_given = (opt_item == target)
                                if not correct_answer_given:
                                    incorrectClicks += 1
                                responded = True
                                break

        recall_type = "CuedRecall" if hasUsedCue else "FreeRecall"
        session_data.append({
            "SessionID": session_time,
            "Item": target,
            "Category": categories_dict.get(target, "Unknown"),
            "RecallType": recall_type,
            "Correct": int(correct_answer_given),
            "IncorrectClicks": incorrectClicks,
            "ResponseTime": response_time,
            "Timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        })

        fade_out(duration=150)

    os.makedirs("data", exist_ok=True)
    csv_path = "data/Recall_Recognition.csv"
    write_header = not os.path.exists(csv_path)

    with open(csv_path, "a", newline="") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow([
                "SessionID", "Item", "Category", "RecallType",
                "Correct", "IncorrectClicks", "ResponseTime", "Timestamp"
            ])
        for row in session_data:
            writer.writerow(list(row.values()))

    total_trials = len(session_data)
    avg_correct = sum([r["Correct"] for r in session_data]) / total_trials if total_trials else 0
    avg_rt = sum([r["ResponseTime"] for r in session_data]) / total_trials if total_trials else 0
    avg_cues = sum([1 for r in session_data if r["RecallType"] == "CuedRecall"]) / total_trials if total_trials else 0

    global data_dict
    data_dict = {
        "Recall+Recognition-Avg correct answers": avg_correct,
        "Recall+Recognition-Avg response time": avg_rt,
        "Recall+Recognition-clues used": avg_cues
    }

    print("\n--- Session Summary Data Dictionary ---")
    print(data_dict)
    print("--------------------------------------\n")

    generate_combined_plots(session_time)
    time.sleep(3)

    return data_dict


def generate_combined_plots(session_time):
    # Placeholder (You can add matplotlib or seaborn plotting logic here)
    pass


if __name__ == "__main__":
    recall_recog_main()
