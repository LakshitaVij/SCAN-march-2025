import pygame
import sys
import random
import time
import os
import csv
import matplotlib.pyplot as plt
import numpy as np
import pyttsx3
from modules.whisker_helper import whiskers_explains

# -------------------------------
# Initialize TTS Engine
# -------------------------------
engine = pyttsx3.init()
# Set speech rate to slow down the voice (default is around 200, so 150 is slower)
engine.setProperty('rate', 150)

def speak_instruction(text):
    engine.say(text)
    engine.runAndWait()

# -------------------------------
# Initialization and Screen Setup
# -------------------------------
pygame.init()
WIDTH, HEIGHT = 1366, 768
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Filling the Board (FTB)")

# -------------------------------
# Load Assets
# -------------------------------
BACKGROUND_IMAGE = pygame.image.load("assets/Temple.png")
BACKGROUND_IMAGE = pygame.transform.scale(BACKGROUND_IMAGE, (WIDTH, HEIGHT))

TABLET_IMAGE = pygame.image.load("assets/stone tablet.png")
TABLET_IMAGE = pygame.transform.scale(TABLET_IMAGE, (400, 150))

# -------------------------------
# Font Setup
# -------------------------------
try:
    font_large = pygame.font.Font("fonts/Nirmala.ttf", 50)
    font_medium = pygame.font.Font("fonts/Nirmala.ttf", 36)
except:
    font_large = pygame.font.SysFont("arial", 50)
    font_medium = pygame.font.SysFont("arial", 36)

# -------------------------------
# Color Definitions
# -------------------------------
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (100, 100, 100)
RED = (255, 0, 0)

# -------------------------------
# Game Constants
# -------------------------------
STEPS_PER_PHASE = 5
MAX_ATTEMPTS = 3

# UI rectangles
input_box_rect = pygame.Rect(WIDTH // 2 - 200, 350, 400, 60)
submit_button_rect = pygame.Rect(WIDTH // 2 - 100, HEIGHT - 150, 200, 70)

# -------------------------------
# Global Metrics Dictionary
# -------------------------------
metrics = {
    "increment": {
        "step_times": [],
        "total_errors": 0,
        "substitution": 0,
        "omission": 0,
        "reversal": 0,
        "correct_steps": 0
    },
    "decrement": {
        "step_times": [],
        "total_errors": 0,
        "substitution": 0,
        "omission": 0,
        "reversal": 0,
        "correct_steps": 0
    }
}

# -------------------------------
# Fade Out Animation Function
# -------------------------------
def fade_out(text=None, duration=1000):
    fade_surface = pygame.Surface((WIDTH, HEIGHT))
    fade_surface.fill(BLACK)
    steps = 30
    for i in range(steps):
        alpha = int((i / steps) * 255)
        fade_surface.set_alpha(alpha)
        screen.blit(fade_surface, (0, 0))
        if text:
            text_surface = font_large.render(text, True, WHITE)
            screen.blit(text_surface, (WIDTH//2 - text_surface.get_width()//2,
                                       HEIGHT//2 - text_surface.get_height()//2))
        pygame.display.flip()
        pygame.time.delay(duration // steps)

# -------------------------------
# UI Drawing Function
# -------------------------------
def draw_ui(phase_label, x_init, y_val, user_input,
            feedback_message, show_feedback, step, cursor_visible):
    screen.blit(BACKGROUND_IMAGE, (0, 0))
    
    tablet_x = WIDTH // 2 - TABLET_IMAGE.get_width() // 2
    tablet_y = 80
    screen.blit(TABLET_IMAGE, (tablet_x, tablet_y))
    
    if step == 1:
        tablet_text_str = f"{phase_label} of {x_init} by {y_val}"
    else:
        if phase_label == "Serial addition":
            tablet_text_str = f"Add {y_val} to the previous result you got"
        else:
            tablet_text_str = f"Subtract {y_val} from the previous you got"
    
    tablet_text_surface = font_medium.render(tablet_text_str, True, BLACK)
    text_rect = tablet_text_surface.get_rect(
        center=(tablet_x + TABLET_IMAGE.get_width() // 2,
                tablet_y + TABLET_IMAGE.get_height() // 2)
    )
    screen.blit(tablet_text_surface, text_rect)
    
    prompt_text = "Enter your answer here"
    prompt_surface = font_medium.render(prompt_text, True, BLACK)
    screen.blit(prompt_surface, (WIDTH//2 - prompt_surface.get_width()//2, input_box_rect.y - 50))
    
    pygame.draw.rect(screen, WHITE, input_box_rect)
    pygame.draw.rect(screen, BLACK, input_box_rect, 3)
    user_text_surface = font_medium.render(user_input, True, BLACK)
    screen.blit(user_text_surface, (input_box_rect.x + 10, input_box_rect.y + 10))
    
    if cursor_visible:
        cursor_x = input_box_rect.x + 10 + user_text_surface.get_width() + 2
        cursor_y = input_box_rect.y + 10
        cursor_surface = font_medium.render("|", True, BLACK)
        screen.blit(cursor_surface, (cursor_x, cursor_y))
    
    pygame.draw.rect(screen, GRAY, submit_button_rect)
    pygame.draw.rect(screen, BLACK, submit_button_rect, 3)
    submit_text_surface = font_medium.render("Submit", True, WHITE)
    submit_text_rect = submit_text_surface.get_rect(center=submit_button_rect.center)
    screen.blit(submit_text_surface, submit_text_rect)
    
    if show_feedback and feedback_message:
        feedback_surface = font_medium.render(feedback_message, True, RED)
        screen.blit(feedback_surface, (WIDTH//2 - feedback_surface.get_width()//2,
                                       input_box_rect.y + input_box_rect.height + 20))
    pygame.display.flip()

# -------------------------------
# Classify Error Type Function
# -------------------------------
def classify_error(user_input_str, correct_str):
    if user_input_str == "":
        return "omission"
    elif user_input_str == correct_str[::-1]:
        return "reversal"
    else:
        return "substitution"

# -------------------------------
# Run Phase Function (with Timing, Error Logging, and Voice Overs)
# -------------------------------
def run_phase(phase_type, x_init, y_val):
    current_value = x_init
    phase_label = "Serial addition" if phase_type == "increment" else "Serial subtraction"
    clock = pygame.time.Clock()
    cursor_timer = 0
    cursor_visible = True

    for step in range(1, STEPS_PER_PHASE + 1):
        # Speak the dynamic instruction for the current step
        if phase_type == "increment":
            if step == 1:
                instruction_text = f"Increment {x_init} by {y_val}"
            else:
                instruction_text = f"Increment the previous result with {y_val}"
        else:
            if step == 1:
                instruction_text = f"Decrement {x_init} by {y_val}"
            else:
                instruction_text = f"Decrement the previous result with {y_val}"
        speak_instruction(instruction_text)
        
        step_start_time = time.time()
        step_correctly_solved = False
        attempt_count = 0
        user_input = ""
        feedback_message = ""
        show_feedback = False
        accepted = False

        while not accepted:
            clock.tick(30)
            cursor_timer += 1
            if cursor_timer % 30 == 0:
                cursor_visible = not cursor_visible

            draw_ui(
                phase_label=phase_label,
                x_init=x_init,
                y_val=y_val,
                user_input=user_input,
                feedback_message=feedback_message,
                show_feedback=show_feedback,
                step=step,
                cursor_visible=cursor_visible
            )

            correct_result = current_value + y_val if phase_type == "increment" else current_value - y_val
            correct_str = str(correct_result)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_BACKSPACE:
                        user_input = user_input[:-1]
                    elif event.unicode.isdigit():
                        user_input += event.unicode
                    elif event.key == pygame.K_RETURN:
                        try:
                            answer = int(user_input)
                        except ValueError:
                            answer = None

                        if answer == correct_result:
                            speak_instruction("Correct!")
                            step_correctly_solved = True
                            accepted = True
                            current_value = correct_result
                        else:
                            speak_instruction("Wrong, try again!")
                            metrics[phase_type]["total_errors"] += 1
                            err_type = classify_error(user_input, correct_str)
                            metrics[phase_type][err_type] += 1
                            attempt_count += 1
                            if attempt_count < MAX_ATTEMPTS:
                                feedback_message = "Wrong, please try again"
                                show_feedback = True
                            else:
                                feedback_message = "Wrong, moving on..."
                                show_feedback = True
                                accepted = True
                                current_value = correct_result
                        user_input = ""
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if submit_button_rect.collidepoint(event.pos):
                        try:
                            answer = int(user_input)
                        except ValueError:
                            answer = None

                        if answer == correct_result:
                            speak_instruction("Correct!")
                            step_correctly_solved = True
                            accepted = True
                            current_value = correct_result
                        else:
                            speak_instruction("Wrong, try again!")
                            metrics[phase_type]["total_errors"] += 1
                            err_type = classify_error(user_input, correct_str)
                            metrics[phase_type][err_type] += 1
                            attempt_count += 1
                            if attempt_count < MAX_ATTEMPTS:
                                feedback_message = "Wrong, please try again"
                                show_feedback = True
                            else:
                                feedback_message = "Wrong, moving on..."
                                show_feedback = True
                                accepted = True
                                current_value = correct_result
                        user_input = ""
            # End event loop

        step_time = time.time() - step_start_time
        metrics[phase_type]["step_times"].append(step_time)

        if step_correctly_solved:
            metrics[phase_type]["correct_steps"] += 1

        fade_out()  # Fade out after finishing this step

    return current_value

# -------------------------------
# Save Results to CSV Function
# -------------------------------
def save_results_to_csv(total_game_time):
    avg_incr_time = (sum(metrics["increment"]["step_times"]) / len(metrics["increment"]["step_times"])
                     if metrics["increment"]["step_times"] else 0)
    avg_decr_time = (sum(metrics["decrement"]["step_times"]) / len(metrics["decrement"]["step_times"])
                     if metrics["decrement"]["step_times"] else 0)
    total_omission = metrics["increment"]["omission"] + metrics["decrement"]["omission"]
    total_substitution = metrics["increment"]["substitution"] + metrics["decrement"]["substitution"]
    total_reversal = metrics["increment"]["reversal"] + metrics["decrement"]["reversal"]

    # Calculate accuracy
    incr_accuracy = (metrics["increment"]["correct_steps"] / STEPS_PER_PHASE) * 100
    decr_accuracy = (metrics["decrement"]["correct_steps"] / STEPS_PER_PHASE) * 100
    overall_accuracy = (incr_accuracy + decr_accuracy) / 2

    csv_path = os.path.join("data", "FTB.csv")
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    with open(csv_path, "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            "Total Game Time (s)",
            "Avg Increment Step Time (s)",
            "Avg Decrement Step Time (s)",
            "Total Omission Errors",
            "Total Substitution Errors",
            "Total Reversal Errors",
            "Increment Accuracy (%)",
            "Decrement Accuracy (%)",
            "Overall Accuracy (%)"
        ])
        writer.writerow([
            f"{total_game_time:.2f}",
            f"{avg_incr_time:.2f}",
            f"{avg_decr_time:.2f}",
            total_omission,
            total_substitution,
            total_reversal,
            f"{incr_accuracy:.2f}",
            f"{decr_accuracy:.2f}",
            f"{overall_accuracy:.2f}"
        ])
    print(f"Results saved to {csv_path}")

# -------------------------------
# Graph Plotting Function
# -------------------------------
def plot_results(total_game_time):
    STEPS = np.arange(1, STEPS_PER_PHASE + 1)

    incr_times = metrics["increment"]["step_times"]
    decr_times = metrics["decrement"]["step_times"]

    plt.figure(figsize=(14, 4))

    # (1) Time per step
    plt.subplot(1, 3, 1)
    plt.plot(STEPS, incr_times, marker='o', label="Increment Phase")
    plt.plot(STEPS, decr_times, marker='o', label="Decrement Phase")
    plt.xlabel("Step Number")
    plt.ylabel("Time (s)")
    plt.title("Time Taken per Step")
    plt.legend()
    plt.grid(True)

    # (2) Error breakdown
    total_errors = metrics["increment"]["total_errors"] + metrics["decrement"]["total_errors"]
    subs_errors = metrics["increment"]["substitution"] + metrics["decrement"]["substitution"]
    omiss_errors = metrics["increment"]["omission"] + metrics["decrement"]["omission"]
    rev_errors = metrics["increment"]["reversal"] + metrics["decrement"]["reversal"]

    error_types = ['Total Errors', 'Substitution', 'Omission', 'Reversal']
    error_values = [total_errors, subs_errors, omiss_errors, rev_errors]

    plt.subplot(1, 3, 2)
    plt.bar(error_types, error_values, color=['blue', 'orange', 'green', 'red'])
    plt.title("Error Breakdown")
    plt.ylabel("Error Count")
    plt.grid(axis='y')

    # (3) Phase accuracy
    incr_accuracy = (metrics["increment"]["correct_steps"] / STEPS_PER_PHASE) * 100
    decr_accuracy = (metrics["decrement"]["correct_steps"] / STEPS_PER_PHASE) * 100

    phases = ['Increment Phase', 'Decrement Phase']
    accuracies = [incr_accuracy, decr_accuracy]

    plt.subplot(1, 3, 3)
    plt.bar(phases, accuracies, color=['purple', 'teal'])
    plt.title("Phase Accuracy (%)")
    plt.ylabel("Accuracy (%)")
    plt.ylim(0, 100)
    plt.grid(axis='y')

    plt.tight_layout()

    plot_path = os.path.join("Plots", "FTB.png")
    os.makedirs(os.path.dirname(plot_path), exist_ok=True)
    plt.savefig(plot_path)
    print(f"Graphs saved to {plot_path}")
    print(f"Total Game Time: {total_game_time:.2f} seconds")

# -------------------------------
# Pre-Game Instruction Function
# -------------------------------
def show_pre_game_instruction():
    whiskers_explains("Please observe the video carefully, this is how the next game is played. You will be asked to add or subtract a number repeatedly with previous result. Remember the result each time you are adding or subtracting","assets/FTB.mp4")
    instruction = "Please try to remember every number you enter"
    # Speak the instruction
    speak_instruction(instruction)
    # Clear the screen and display the instruction text
    screen.fill(BLACK)
    instruction_surface = font_large.render(instruction, True, WHITE)
    screen.blit(instruction_surface, (WIDTH // 2 - instruction_surface.get_width() // 2,
                                       HEIGHT // 2 - instruction_surface.get_height() // 2))
    pygame.display.flip()
    # Wait for a few seconds before proceeding
    time.sleep(3)

# -------------------------------
# Main Game Function
# -------------------------------
def run_ftb_game():
    # Display the pre-game instruction before starting the game
    show_pre_game_instruction()
    
    game_start = time.time()

    # Increment Phase
    x_incr = random.randint(10, 50)
    y_incr = random.randint(1, 10)
    final_incr_value = run_phase("increment", x_incr, y_incr)

    # Fade-out between phases with extra text and voice over
    fade_out(text="Proceeding to the Decrement Phase", duration=1500)
    speak_instruction("Proceeding to the Decrement Phase")
    
    # Decrement Phase: Ensure x_decr >= 5 * y_decr
    while True:
        x_decr = random.randint(10, 50)
        y_decr = random.randint(1, 10)
        if x_decr >= 5 * y_decr:
            break
    final_decr_value = run_phase("decrement", x_decr, y_decr)

    game_end = time.time()
    total_game_time = game_end - game_start

    # Completion screen
    screen.fill(BLACK)
    completion_text = "FTB Test Complete!"
    completion_surface = font_large.render(completion_text, True, WHITE)
    screen.blit(completion_surface, (WIDTH // 2 - completion_surface.get_width() // 2,
                                     HEIGHT // 2 - completion_surface.get_height() // 2))
    pygame.display.flip()
    time.sleep(3)

    return total_game_time

# -------------------------------
# Main Entry Point
# -------------------------------
def FTB_main():
    total_time = run_ftb_game()
    save_results_to_csv(total_time)
    plot_results(total_time)
    return True

if __name__ == "__main__":
    FTB_main()