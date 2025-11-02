# Filling the Board (FTB) - Pygame Keyboard Version
import pygame
import random
import time
import csv
import os
import pyttsx3
import matplotlib.pyplot as plt
from modules.whisker_helper import whiskers_explains

# Initialize Pygame and audio
pygame.init()
engine = pyttsx3.init()
engine.setProperty('rate', 150)

# Screen setup
WIDTH, HEIGHT = 1366, 768
BUTTON_FONT =  pygame.font.SysFont("Arial", 36)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Filling the Board (FTB)")

# Colors & Fonts
WHITE, BLACK, CYAN, GREEN, RED = (255,255,255), (0,0,0), (0,255,255), (0,255,0), (255,0,0)
QUESTION_FONT = pygame.font.SysFont("Arial", 64)
FEEDBACK_FONT = pygame.font.SysFont("Arial", 40)

# Background image
BACKGROUND_IMAGE = pygame.image.load("assets/Temple.png")
BACKGROUND_IMAGE = pygame.transform.scale(BACKGROUND_IMAGE, (WIDTH, HEIGHT))

# Metrics storage
metrics = {
    "increment": {"step_times": [], "total_errors": 0, "substitution": 0, "omission": 0, "reversal": 0, "correct_steps": 0},
    "decrement": {"step_times": [], "total_errors": 0, "substitution": 0, "omission": 0, "reversal": 0, "correct_steps": 0},
}

def speak(text):
    engine.say(text)
    try:
        engine.runAndWait()
    except:
        pass

def show_instruction():
    instruction_text = [
        "In the Filling the Board (FTB) game,",
        "you will solve simple math problems by adding or subtracting.",
        "Type your answer using the keyboard and press Submit.",
        "Try to be quick and accurate.",
        "You can replay instructions, undo a move, or submit when done.",
        "Press SPACE to start the test."
    ]

    screen.fill(BLACK)

    # Render each line one by one
    y_offset = 150
    for line in instruction_text:
        text = FEEDBACK_FONT.render(line, True, WHITE)
        text_rect = text.get_rect(center=(WIDTH // 2, y_offset))
        screen.blit(text, text_rect)
        y_offset += 60  # spacing between lines

    pygame.display.update()

    # Wait for SPACE key
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                waiting = False

def draw_game(question, answer_so_far, feedback=""):
    screen.blit(BACKGROUND_IMAGE, (0, 0))
    q_surf = QUESTION_FONT.render(question, True, 'yellow')
    screen.blit(q_surf, (WIDTH//2 - q_surf.get_width()//2, HEIGHT//5))
    ans_txt = FEEDBACK_FONT.render(f"Answer: {answer_so_far}", True, WHITE)
    screen.blit(ans_txt, (WIDTH//2 - ans_txt.get_width()//2, HEIGHT//2))
    if feedback:
        color = RED if "Wrong" in feedback else GREEN
        fb = FEEDBACK_FONT.render(feedback, True, color)
        screen.blit(fb, (WIDTH//2 - fb.get_width()//2, HEIGHT - 100))
    pygame.display.flip()

def classify_error(ans, corr):
    if ans == "": return "omission"
    if str(ans) == str(corr)[::-1]: return "reversal"
    return "substitution"
# Add just before run_phase
INPUT_FONT = pygame.font.SysFont("Arial", 50)

def draw_game_with_input(question, user_input, feedback=""):
    screen.blit(BACKGROUND_IMAGE, (0, 0))
    q_surf = QUESTION_FONT.render(question, True, 'yellow')
    screen.blit(q_surf, (WIDTH//2 - q_surf.get_width()//2, HEIGHT//5))

    # Input Box
    input_rect = pygame.Rect(WIDTH//2 - 100, HEIGHT//2, 200, 70)
    pygame.draw.rect(screen, WHITE, input_rect)
    input_txt = INPUT_FONT.render(user_input, True, BLACK)
    screen.blit(input_txt, (input_rect.centerx - input_txt.get_width()//2, input_rect.centery - input_txt.get_height()//2))

    # Submit Button
    submit_rect = pygame.Rect(WIDTH//2 - 150, HEIGHT//2 + 100, 120, 50)
    pygame.draw.rect(screen, GREEN, submit_rect)
    submit_txt = BUTTON_FONT.render("Submit", True, BLACK)
    screen.blit(submit_txt, (submit_rect.centerx - submit_txt.get_width()//2, submit_rect.centery - submit_txt.get_height()//2))

    # Clear Button
    clear_rect = pygame.Rect(WIDTH//2 + 30, HEIGHT//2 + 100, 120, 50)
    pygame.draw.rect(screen, RED, clear_rect)
    clear_txt = BUTTON_FONT.render("Clear", True, BLACK)
    screen.blit(clear_txt, (clear_rect.centerx - clear_txt.get_width()//2, clear_rect.centery - clear_txt.get_height()//2))

    if feedback:
        color = RED if "Wrong" in feedback else GREEN
        fb = FEEDBACK_FONT.render(feedback, True, color)
        screen.blit(fb, (WIDTH//2 - fb.get_width()//2, HEIGHT - 100))

    pygame.display.flip()
    return submit_rect, clear_rect

def run_phase(phase, start_val, y):
    current = start_val
    for _ in range(5):
        if phase == "increment":
            correct = current + 7
            q_txt = f"{current} + 7"
        else:
            correct = current - 3
            q_txt = f"{current} - 3"

        speak(q_txt)
        feedback = ""
        start = time.time()
        user_input = ""
        answered = False

        while not answered:
            submit_btn, clear_btn = draw_game_with_input(q_txt, user_input, feedback)
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN and user_input.strip() != "":
                        try:
                            ans = int(user_input.strip())
                        except:
                            ans = ""
                        duration = time.time() - start
                        metrics[phase]["step_times"].append(duration)
                        if ans == correct:
                            feedback = "Correct"
                            metrics[phase]["correct_steps"] += 1
                        else:
                            feedback = "Wrong"
                            metrics[phase]["total_errors"] += 1
                            err = classify_error(str(ans), str(correct))
                            metrics[phase][err] += 1
                        answered = True
                    elif event.key == pygame.K_BACKSPACE:
                        user_input = user_input[:-1]
                    elif event.unicode.isdigit() or (event.unicode == '-' and user_input == ''):
                        user_input += event.unicode

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    mx, my = event.pos
                    if submit_btn.collidepoint(mx, my) and user_input.strip() != "":
                        try:
                            ans = int(user_input.strip())
                        except:
                            ans = ""
                        duration = time.time() - start
                        metrics[phase]["step_times"].append(duration)
                        if ans == correct:
                            speak("Correct")
                            feedback = "Correct"
                            metrics[phase]["correct_steps"] += 1
                        else:
                            speak("Wrong")
                            feedback = "Wrong"
                            metrics[phase]["total_errors"] += 1
                            err = classify_error(str(ans), str(correct))
                            metrics[phase][err] += 1
                        answered = True
                    elif clear_btn.collidepoint(mx, my):
                        user_input = ""

        current = correct
        time.sleep(0.5)


def show_completion():
    screen.fill(BLACK)
    txt = FEEDBACK_FONT.render("FTB Test Complete!", True, WHITE)
    screen.blit(txt, (WIDTH//2 - txt.get_width()//2, HEIGHT//2))
    pygame.display.flip()
    time.sleep(3)

def plot_results():
    import numpy as np
    steps = np.arange(1, 6)
    incr = metrics["increment"]["step_times"]
    decr = metrics["decrement"]["step_times"]
    plt.figure(figsize=(12,4))
    plt.subplot(1,2,1)
    plt.plot(steps, incr, label="Increment")
    plt.plot(steps, decr, label="Decrement")
    plt.title("Time per Step")
    plt.legend()
    plt.subplot(1,2,2)
    errs = [metrics["increment"]["total_errors"], metrics["decrement"]["total_errors"]]
    plt.bar(["Increment","Decrement"], errs)
    plt.title("Total Errors")
    plt.tight_layout()
    os.makedirs("Plots", exist_ok=True)
    plt.savefig("Plots/FTB_summary.png")
    plt.close()

def save_results():
    avg_inc = sum(metrics["increment"]["step_times"]) / 5
    avg_dec = sum(metrics["decrement"]["step_times"]) / 5
    acc_inc = metrics["increment"]["correct_steps"] / 5 * 100
    acc_dec = metrics["decrement"]["correct_steps"] / 5 * 100
    data_dict = {
        "FTB-Time taken": round((avg_inc + avg_dec)/2, 2),
        "FTB-Accuracy(%) increment": round(acc_inc, 2),
        "FTB-Accuracy(%) decrement": round(acc_dec, 2)
    }
    csv_path = os.path.join("data", "FTB_results.csv")
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    with open(csv_path, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=data_dict.keys())
        if f.tell() == 0:
            writer.writeheader()
        writer.writerow(data_dict)
    return data_dict

def FTB_main():
    show_instruction()
    x = random.randint(10, 50)
    run_phase("increment", x, 7)
    while True:
        x2 = random.randint(20, 60)
        if x2 >= 15:
            break
    run_phase("decrement", x2, 3)
    show_completion()
    plot_results()
    results = save_results()
    return results

if __name__ == "__main__":
    print(FTB_main())