import pygame
import random
import time
import os
import csv
from pygame import mixer
import sys

pygame.init()
mixer.init()

def show_instruction_box(screen, font):
    instruction_text = [
        "Welcome to the Number Sequence game!",
        "You will be shown a number sequence.",
        "Remember it and input it using the on-screen keypad.",
        "Press Submit when done, Clear to re-enter.",
        "You have 60 seconds per round.",
        "",
        "Press SPACE to start..."
    ]

    screen.fill((0, 0, 0))
    y_offset = 150

    for line in instruction_text:
        text = font.render(line, True, (255, 255, 255))
        text_rect = text.get_rect(center=(WIDTH // 2, y_offset))
        screen.blit(text, text_rect)
        y_offset += 50

    pygame.display.update()

    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                waiting = False

WIDTH, HEIGHT = 1366, 768
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Memory Game")

background_image = pygame.image.load("assets/Temple.png")
background_image = pygame.transform.scale(background_image, (WIDTH, HEIGHT))

font_style = "fonts/Nirmala.ttf"
font_large = pygame.font.Font(font_style, 70)
font_medium = pygame.font.Font(font_style, 40)

submit_rect = pygame.Rect(WIDTH // 2 - 160, HEIGHT - 150, 120, 60)
clear_rect = pygame.Rect(WIDTH // 2 + 40, HEIGHT - 150, 120, 60)

DATA_CSV_PATH = os.path.join("data", "Number_Sequence.csv")
os.makedirs("data", exist_ok=True)

reaction_times = []
accuracies = []

sequence_length = 3
num_rounds = 5
round_data = []

keypad_buttons = []

def draw_keypad():
    keypad_buttons.clear()
    keys = [str(i) for i in range(10)]
    for idx, key in enumerate(keys):
        x = 500 + (idx % 5) * 70
        y = 300 + (idx // 5) * 100
        rect = pygame.Rect(x, y, 60, 60)
        pygame.draw.rect(screen, (255, 255, 255), rect)
        pygame.draw.rect(screen, (0, 0, 0), rect, 2)
        text = font_medium.render(key, True, (0, 0, 0))
        screen.blit(text, (x + 15, y + 10))
        keypad_buttons.append((rect, key))

def draw_submit_clear():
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

def display_sequence(seq):
    screen.blit(background_image, (0, 0))
    text = font_large.render(seq, True, (0, 0, 0))
    screen.blit(text, (WIDTH // 2 - text.get_width() // 2, 100))
    pygame.display.update()
    time.sleep(5)

    # After 5s, show background again with no number, just a message
    screen.blit(background_image, (0, 0))
    message = font_medium.render("Get ready to recall the number...", True, (0, 0, 0))
    screen.blit(message, (WIDTH // 2 - message.get_width() // 2, HEIGHT // 2))
    pygame.display.update()

    # Wait 60 seconds
    wait_start = time.time()
    while time.time() - wait_start < 60:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        time.sleep(1)

def Memory_game_main():
    global sequence_length
    user_input = ""
    final_length = 3
    show_instruction_box(screen, font_medium)

    for round_num in range(num_rounds):
        sequence = "".join(random.choices("0123456789", k=sequence_length))
        display_sequence(sequence)

        input_complete = False
        user_input = ""
        screen.blit(background_image, (0, 0))
        draw_keypad()
        draw_submit_clear()
        pygame.display.update()

        start_time = time.time()
        timeout = False

        while not input_complete and not timeout:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mouse_pos = event.pos
                    if submit_rect.collidepoint(mouse_pos):
                        input_complete = True
                    elif clear_rect.collidepoint(mouse_pos):
                        user_input = ""
                    else:
                        for rect, digit in keypad_buttons:
                            if rect.collidepoint(mouse_pos):
                                user_input += digit
                                if len(user_input) == len(sequence):
                                    input_complete = True

            if time.time() - start_time > 60:
                timeout = True

            screen.blit(background_image, (0, 0))
            draw_keypad()
            draw_submit_clear()
            typed_text = font_large.render(user_input, True, (0, 0, 0))
            screen.blit(typed_text, (WIDTH // 2 - typed_text.get_width() // 2, 200))
            pygame.display.update()

        reaction_time = time.time() - start_time if not timeout else 60.0
        is_correct = int(user_input == sequence)
        reaction_times.append(reaction_time)
        accuracies.append(is_correct)

        round_data.append({
            "round": round_num + 1,
            "sequence": sequence,
            "user_input": user_input,
            "reaction_time": reaction_time,
            "accuracy": is_correct
        })

        if is_correct:
            sequence_length += 1
            final_length = sequence_length
        else:
            sequence_length = 3

    avg_time = round(sum(reaction_times) / len(reaction_times), 2)
    avg_accuracy = round(sum(accuracies) / len(accuracies) * 100, 2)

    with open(DATA_CSV_PATH, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=round_data[0].keys())
        writer.writeheader()
        writer.writerows(round_data)

    global data_dict
    data_dict = {
        "Number sequence-Avg correct answers": avg_accuracy,
        "Number sequence-Avg response time (ms)": avg_time * 1000,
        "Number sequence - Length of sequence reached": final_length
    }

    return data_dict

if __name__ == "__main__":
    result = Memory_game_main()
    print(result)
    pygame.quit()
