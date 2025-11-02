import pygame
import random
import time
import csv
import sys
import os

# -------------------------------
# Configuration
# -------------------------------
WIDTH, HEIGHT = 800, 600
BG_COLOR = (0, 0, 0)
TARGET_COLOR = (0, 255, 0)
LEFT_COLOR = (255, 0, 0)
RIGHT_COLOR = (0, 0, 255)
TARGET_RADIUS = 20

ROUND_DURATION = 30.0
MAX_DISPLAY_TIME = 3.0

SLOW_ITI_MIN, SLOW_ITI_MAX = 2.0, 4.0
FAST_ITI_MIN, FAST_ITI_MAX = 0.5, 1.0
CHOICE_ITI_MIN, CHOICE_ITI_MAX = 1.0, 3.0

ROUND1_CSV = "round1_slow.csv"
ROUND2_CSV = "round2_fast.csv"
ROUND3_CSV = "round3_choice.csv"
SUMMARY_CSV = "summary_all_rounds.csv"

# Globals initialized later
screen = None
font = None
clock = None


def wait_for_space(prompt_lines):
    while True:
        screen.fill(BG_COLOR)
        for i, line in enumerate(prompt_lines):
            text = font.render(line, True, (255, 255, 255))
            screen.blit(text, (40, 50 + i * 40))
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                return True
        clock.tick(60)


def run_round_space(output_csv, iti_min, iti_max, round_number, records_list):
    results = []
    start_round = time.time()
    target_count = 0

    while time.time() - start_round < ROUND_DURATION:
        delay = random.uniform(iti_min, iti_max)
        iti_start = time.time()
        while time.time() - iti_start < delay:
            if time.time() - start_round >= ROUND_DURATION:
                return
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
            clock.tick(60)

        x = random.randint(TARGET_RADIUS, WIDTH - TARGET_RADIUS)
        y = random.randint(TARGET_RADIUS, HEIGHT - TARGET_RADIUS)
        screen.fill(BG_COLOR)
        pygame.draw.circle(screen, TARGET_COLOR, (x, y), TARGET_RADIUS)
        pygame.display.flip()

        appear_time = time.time()
        rt = "not clicked"
        correctness = 0
        reacted = False

        while time.time() - appear_time < MAX_DISPLAY_TIME:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    rt = time.time() - appear_time
                    correctness = 1
                    reacted = True
                    break
            if reacted:
                break
            clock.tick(60)

        screen.fill(BG_COLOR)
        pygame.display.flip()

        target_count += 1
        results.append((target_count, rt))
        records_list.append((round_number, target_count, rt, correctness))

    with open(output_csv, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["target", "reaction_time_s"])
        for target_num, reaction_time in results:
            writer.writerow([target_num, reaction_time])
    print(f"Round {round_number} results saved to: {os.path.abspath(output_csv)}")


def run_round_choice(output_csv, iti_min, iti_max, round_number, records_list):
    results = []
    start_round = time.time()
    target_count = 0

    while time.time() - start_round < ROUND_DURATION:
        delay = random.uniform(iti_min, iti_max)
        iti_start = time.time()
        while time.time() - iti_start < delay:
            if time.time() - start_round >= ROUND_DURATION:
                return
            clock.tick(60)

        color_choice = random.choice(["red", "blue"])
        if color_choice == "red":
            x = random.randint(TARGET_RADIUS, WIDTH // 2 - TARGET_RADIUS)
            circle_color = LEFT_COLOR
            correct_key = pygame.K_LEFT
        else:
            x = random.randint(WIDTH // 2 + TARGET_RADIUS, WIDTH - TARGET_RADIUS)
            circle_color = RIGHT_COLOR
            correct_key = pygame.K_RIGHT
        y = random.randint(TARGET_RADIUS, HEIGHT - TARGET_RADIUS)

        screen.fill(BG_COLOR)
        pygame.draw.circle(screen, circle_color, (x, y), TARGET_RADIUS)
        pygame.display.flip()

        appear_time = time.time()
        rt = "not clicked"
        correctness = 0
        responded = False

        while time.time() - appear_time < MAX_DISPLAY_TIME:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN:
                    rt = time.time() - appear_time
                    correctness = 1 if event.key == correct_key else 0
                    responded = True
                    break
            if responded:
                break
            clock.tick(60)

        screen.fill(BG_COLOR)
        pygame.display.flip()

        target_count += 1
        results.append((target_count, rt, correctness))
        records_list.append((round_number, target_count, rt, correctness))

    with open(output_csv, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["target", "reaction_time_s", "correct_y_n"])
        for target_num, reaction_time, corr in results:
            yn = "y" if corr == 1 else "n"
            writer.writerow([target_num, reaction_time, yn])
    print(f"Round {round_number} results saved to: {os.path.abspath(output_csv)}")


def write_summary_csv(records_list, output_csv):
    with open(output_csv, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["target", "round", "average_reaction_time_s", "average_correctness"])
        for round_num, target_num, rt, corr in records_list:
            writer.writerow([target_num, round_num, rt, f"{corr:.4f}"])
    print(f"All rounds complete. Summary saved to: {os.path.abspath(output_csv)}")


def main():
    global screen, font, clock
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Reaction Time Test: All Rounds")
    font = pygame.font.SysFont(None, 28)
    clock = pygame.time.Clock()

    all_records = []

    if not wait_for_space([
        "Tutorial: Rounds 1 & 2",
        "Green circle appears, press SPACE.",
        "Round 1 is slow. Round 2 is fast.",
        "Press SPACE to start Round 1."
    ]):
        return

    run_round_space(ROUND1_CSV, SLOW_ITI_MIN, SLOW_ITI_MAX, 1, all_records)

    if not wait_for_space([
        "Round 1 complete.",
        "Press SPACE to start Round 2 (fast)."
    ]):
        return

    run_round_space(ROUND2_CSV, FAST_ITI_MIN, FAST_ITI_MAX, 2, all_records)

    if not wait_for_space([
        "Round 2 complete.",
        "Press SPACE to start Round 3. Press the left arrow key if the red dot appears, or press the right arrow key if the blue dot appears"
    ]):
        return

    run_round_choice(ROUND3_CSV, CHOICE_ITI_MIN, CHOICE_ITI_MAX, 3, all_records)

    write_summary_csv(all_records, SUMMARY_CSV)

    total_targets = len(all_records)
    total_reacted = sum(1 for _, _, rt, _ in all_records if rt != "not clicked")
    avg_reaction_time = (
        sum(float(rt) for _, _, rt, _ in all_records if rt != "not clicked") / total_reacted
        if total_reacted > 0 else 0
    ) * 1000

    avg_targets_hit = (total_reacted / total_targets) * 100 if total_targets > 0 else 0
    avg_correct_categorisation = (
        sum(corr for _, _, _, corr in all_records) / total_targets * 100 if total_targets > 0 else 0
    )

    data_dict = {
        "Motor coordination - Avg reaction time (ms)": round(avg_reaction_time, 2),
        "Motor coordination - Avg targets hit (%)": round(avg_targets_hit, 2),
        "Motor coordination - Avg correct categorisation": round(avg_correct_categorisation, 2)
    }

    print("\n✅ Final Metrics:", data_dict)
    return data_dict


if __name__ == "__main__":
    try:
        main()
    except pygame.error as e:
        print(f"❌ Pygame error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
    finally:
        pygame.quit()
        sys.exit()
