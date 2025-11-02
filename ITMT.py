# itmt_pipeline_safe.py  (rename to your ITMT.py if you like)

import os
import csv
import time
import pygame
import numpy as np
from datetime import datetime

# ---------- Config ----------
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
MARGIN = 0
FONT_PATH = "fonts/Nirmala.ttf"   # falls back to default if missing
ASSETS = {
    "bg": "assets/ITMT.png",
    "stone": "assets/stone.png",
    "frog": "assets/frog.png",
    "voice": "assets/instructions_fixed.wav",   # OPTIONAL: pre-generated wav; will skip if missing
}
BUTTON_FONT_SIZE = 50
TEXT_COLOR = (255, 255, 255)
LINE_COLOR = (255, 0, 0)

# ---------- Levels ----------
level_1 = {"A": (540, 550), "1": (350, 450), "B": (950, 690), "2": (550, 400),
           "C": (650, 550), "3": (750, 450), "D": (850, 550), "4": (1000, 500)}
level_2 = {"A": (1050, 530), "1": (750, 450), "B": (540, 515), "2": (550, 420),
           "C": (690, 570), "3": (350, 400), "D": (1030, 620), "4": (850, 550),
           "E": (950, 450), "5": (950, 670)}
level_3 = {"A": (800, 450), "1": (550, 400), "B": (540, 515), "2": (650, 550),
           "C": (1080, 450), "3": (900, 620), "D": (1020, 700), "4": (950, 500),
           "E": (800, 380), "5": (350, 450), "F": (1090, 520), "6": (650, 450),
           "G": (1210, 520), "7": (1120, 590)}

# ---------- Helpers (pipeline-safe, no init/quit here) ----------

def _load_font(size):
    try:
        return pygame.font.Font(FONT_PATH, size)
    except Exception:
        return pygame.font.Font(None, size)

def _load_image(path, screen, scale_to=None, alpha=True):
    if not os.path.exists(path):
        return None
    img = pygame.image.load(path)
    if alpha:
        img = img.convert_alpha(screen)
    else:
        img = img.convert(screen)
    if scale_to:
        img = pygame.transform.smoothscale(img, scale_to)
    return img

def _play_sound_nonblocking(sound_or_path):
    """Play sound if mixer is ready; do NOT block the event loop."""
    try:
        if not pygame.mixer.get_init():
            return
        if isinstance(sound_or_path, pygame.mixer.Sound):
            sound_or_path.play()
        else:
            if os.path.exists(sound_or_path):
                pygame.mixer.Sound(sound_or_path).play()
    except Exception:
        pass

def _wait_while_music_busy(pump_events=True, fps=30):
    if not pygame.mixer.get_init():
        return
    clk = pygame.time.Clock()
    while pygame.mixer.music.get_busy():
        if pump_events:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    return
        clk.tick(fps)

def _nonblocking_delay(ms=1000):
    """Delay while still pumping events (no sleep)."""
    clk = pygame.time.Clock()
    elapsed = 0
    while elapsed < ms:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
        clk.tick(60)
        elapsed += clk.get_time()

def _draw_buttons(screen, button_font, rects_texts):
    for rect, txt_surf in rects_texts:
        pygame.draw.rect(screen, (100, 100, 100), rect, border_radius=8)
        screen.blit(txt_surf, txt_surf.get_rect(center=rect.center))

def _show_instruction_box(screen, font):
    instruction_text = [
        "Welcome to the Instrumented Trail Making Test!",
        "Guide the frog across stones labeled with alternating letters and numbers:",
        "A -> 1 -> B -> 2 -> C -> 3, and so on.",
        "Click the correct stones to help the frog move forward.",
        "With each stage, the image becomes clearer.",
        "You can replay instructions, undo a move, or submit when done.",
        "Press SPACE to start the test."
    ]
    screen.fill((0, 0, 0))
    y = 150
    for line in instruction_text:
        surf = font.render(line, True, TEXT_COLOR)
        screen.blit(surf, surf.get_rect(center=(SCREEN_WIDTH // 2, y)))
        y += 50
    pygame.display.update()

    waiting = True
    clk = pygame.time.Clock()
    while waiting:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                waiting = False
        clk.tick(60)
    return True

def _fade_out(screen, ms_per_step=50):
    fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade.fill((0, 0, 0))
    clk = pygame.time.Clock()
    for alpha in range(0, 255, 15):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
        fade.set_alpha(alpha)
        screen.blit(fade, (0, 0))
        pygame.display.update()
        clk.tick(1000 // max(1, ms_per_step))

# ---------- Core gameplay ----------

def _run_level(screen, assets, button_font, level_number):
    stone_positions = {1: level_1, 2: level_2, 3: level_3}.get(level_number, {})
    correct_seq = list(stone_positions.keys())
    if not correct_seq:
        return {
            "level": level_number, "duration": 0.0,
            "inter_step_times": [], "wrong_clicks": [],
            "error_correction_pattern": [], "step_sequence": [],
            "correct_steps": 0, "accuracy_percent": 0.0
        }

    frog = assets["frog"]
    frog_flipped = assets["frog_flipped"]
    stone = assets["stone"]
    bg = assets["bg"]

    # Buttons
    submit_rect = pygame.Rect(SCREEN_WIDTH - 170, SCREEN_HEIGHT - 90, 150, 60)
    goback_rect = pygame.Rect(20, SCREEN_HEIGHT - 90, 150, 60)
    instr_rect = pygame.Rect(SCREEN_WIDTH//2 - 120, SCREEN_HEIGHT - 90, 240, 60)

    submit_txt = button_font.render("Submit", True, TEXT_COLOR)
    goback_txt = button_font.render("Go Back", True, TEXT_COLOR)
    instr_txt = button_font.render("Instructions", True, TEXT_COLOR)

    current_index = 0
    frog_pos = list(stone_positions[correct_seq[0]])
    frog_rect = frog.get_rect(center=frog_pos)
    visited = [tuple(frog_pos)]
    game_completed = False

    inter_step_times = []
    last_time = time.time()
    wrong_clicks = []
    error_correction = []
    step_sequence = []

    # Optional voice cue (non-blocking)
    if ASSETS["voice"] and os.path.exists(ASSETS["voice"]) and pygame.mixer.get_init():
        try:
            s = pygame.mixer.Sound(ASSETS["voice"])
            s.play()
        except Exception:
            pass

    clk = pygame.time.Clock()

    def draw():
        screen.blit(bg, (0, 0))
        if len(visited) > 1:
            pygame.draw.lines(screen, LINE_COLOR, False, visited, 5)
        for label, pos in stone_positions.items():
            rect = pygame.Rect(pos[0]-80, pos[1]-50, 160, 100)
            if stone:
                screen.blit(stone, (rect.x, rect.y))
            text = button_font.render(str(label), True, TEXT_COLOR)
            screen.blit(text, text.get_rect(center=pos))
        screen.blit(frog if current_index % 2 == 0 else frog_flipped, frog_rect)
        _draw_buttons(screen, button_font, [
            (goback_rect, goback_txt),
            (instr_rect, instr_txt),
            (submit_rect, submit_txt),
        ])
        pygame.display.update()

    def animate(start, end):
        nonlocal current_index, frog_pos, frog_rect, last_time, game_completed
        steps = 14
        for i in range(1, steps + 1):
            t = i / steps
            frog_pos[0] = (1 - t) * start[0] + t * end[0]
            frog_pos[1] = (1 - t) * start[1] + t * end[1] - 50 * (1 - (2 * t - 1) ** 2)
            frog_rect.center = frog_pos
            draw()
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    return False
            clk.tick(60)
        visited.append(end)
        current_index += 1
        if current_index >= len(correct_seq) - 1:
            game_completed = True
        now = time.time()
        inter_step_times.append(now - last_time)
        last_time = now
        return True

    start_ts = time.time()
    while True:
        if game_completed or (time.time() - last_time >= 300):  # inactivity timeout
            break
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return {
                    "level": level_number, "duration": 0.0,
                    "inter_step_times": [], "wrong_clicks": [],
                    "error_correction_pattern": [], "step_sequence": [],
                    "correct_steps": 0, "accuracy_percent": 0.0
                }
            if e.type == pygame.MOUSEBUTTONDOWN:
                last_time = time.time()
                pos = e.pos
                if submit_rect.collidepoint(pos):
                    game_completed = True
                    break
                if goback_rect.collidepoint(pos) and current_index > 0:
                    current_index -= 1
                    visited.pop()
                    frog_pos = list(stone_positions[correct_seq[current_index]])
                    frog_rect.center = frog_pos
                    draw()
                    continue
                if instr_rect.collidepoint(pos):
                    _play_sound_nonblocking(ASSETS["voice"])
                    continue
                for lbl, posi in stone_positions.items():
                    if pygame.Rect(posi[0]-80, posi[1]-50, 160, 100).collidepoint(pos):
                        expected = correct_seq[current_index+1] if current_index < len(correct_seq) - 1 else None
                        if lbl == expected:
                            if not animate(tuple(frog_pos), posi):
                                break
                        else:
                            wrong_clicks.append((level_number, current_index, lbl, time.time()))
                            if not animate(tuple(frog_pos), stone_positions[lbl]):
                                break
        draw()
        clk.tick(60)

    duration = time.time() - start_ts

    # Accuracy vs expected alternating pattern
    expected_pattern = []
    for i in range(len(correct_seq) // 2 + 1):
        expected_pattern.append(chr(65 + i))        # A,B,C,...
        expected_pattern.append(str(i + 1))         # 1,2,3,...
    expected_pattern = expected_pattern[:len(correct_seq)]

    actual_pattern = correct_seq[:current_index + 1]
    correct_matches = sum(1 for a, b in zip(expected_pattern, actual_pattern) if a == b)
    accuracy_percent = (correct_matches / len(expected_pattern)) * 100 if expected_pattern else 0.0

    return {
        "level": level_number,
        "duration": duration,
        "inter_step_times": inter_step_times,
        "wrong_clicks": wrong_clicks,
        "error_correction_pattern": error_correction,
        "step_sequence": [],  # (kept for compatibility)
        "correct_steps": correct_matches,
        "accuracy_percent": accuracy_percent
    }

# ---------- Public API (pipeline-safe) ----------

def run_ITMT(screen):
    """
    Pipeline-safe entry point. Uses the PROVIDED screen.
    - Does NOT init/quit pygame or mixer
    - No sys.exit
    - No blocking sleeps; event loop always pumped
    Returns dict with ITMT metrics.
    """
    # Fonts & images (after display exists)
    title_font = _load_font(20)
    button_font = _load_font(BUTTON_FONT_SIZE)

    bg = _load_image(ASSETS["bg"], screen, (SCREEN_WIDTH, SCREEN_HEIGHT), alpha=False)
    stone = _load_image(ASSETS["stone"], screen, (190, 120))
    frog = _load_image(ASSETS["frog"], screen, (70, 60))
    frog_flipped = pygame.transform.flip(frog, True, False) if frog else None

    # Minimal asset fallbacks
    if bg is None:
        bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)); bg.fill((0, 0, 0))
    if stone is None:
        stone = pygame.Surface((160, 100), pygame.SRCALPHA); stone.fill((60, 60, 60, 200))
    if frog is None:
        frog = pygame.Surface((70, 60), pygame.SRCALPHA); pygame.draw.circle(frog, (0, 200, 0), (35, 30), 30)
        frog_flipped = frog

    # Instruction screen
    if not _show_instruction_box(screen, title_font):
        return {"ITMT-Total duration": 0.0, "ITMT-Avg inter-step timing": 0.0, "ITMT-Accuracy(%)": 0.0}

    # Package assets
    assets = {"bg": bg, "stone": stone, "frog": frog, "frog_flipped": frog_flipped}

    # Run levels
    level_metrics = []
    for lvl in (1, 2, 3):
        level_metrics.append(_run_level(screen, assets, button_font, lvl))
        _fade_out(screen)

    # Aggregate
    total_duration = sum(l["duration"] for l in level_metrics)
    all_times = [t for l in level_metrics for t in l["inter_step_times"]]
    avg_inter_step = (sum(all_times) / len(all_times)) if all_times else 0.0
    avg_accuracy = float(np.mean([l["accuracy_percent"] for l in level_metrics])) if level_metrics else 0.0

    return {
        "ITMT-Total duration": round(total_duration, 2),
        "ITMT-Avg inter-step timing": round(avg_inter_step, 2),
        "ITMT-Accuracy(%)": round(avg_accuracy, 2)
    }
