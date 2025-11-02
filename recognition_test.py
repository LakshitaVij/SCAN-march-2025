# recog_pipeline_safe.py  (rename to your module if needed)

import os, csv, time, random
import pygame
from pygame import mixer

# Optional TTS (do NOT run at import time)
try:
    from gtts import gTTS
    HAS_GTTS = True
except Exception:
    HAS_GTTS = False

SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
FRUITS = ["apple", "banana", "grapes", "blueberry"]

# ---------- small helpers (non-blocking) ----------
def _font(path, size):
    try:
        return pygame.font.Font(path, size)
    except Exception:
        return pygame.font.Font(None, size)

def _pump_delay(ms=1000, fps=60):
    clk = pygame.time.Clock()
    elapsed = 0
    while elapsed < ms:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False
        clk.tick(fps)
        elapsed += clk.get_time()
    return True

def _draw_button(screen, rect, text_surface):
    pygame.draw.rect(screen, (50,50,50), rect.move(3,3), border_radius=8)
    pygame.draw.rect(screen, (0,120,220), rect, border_radius=8)
    pygame.draw.rect(screen, (255,255,255), rect, 2, border_radius=8)
    screen.blit(text_surface, text_surface.get_rect(center=rect.center))

def _play(sound):
    try:
        if mixer.get_init() and sound: sound.play()
    except Exception:
        pass

# ---------- assets (loaded after display exists) ----------
def _load_assets(screen):
    # background
    bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)); bg.fill((140,180,100))
    bg_path = "assets/orchard_background.png"
    if os.path.exists(bg_path):
        try:
            bg = pygame.image.load(bg_path).convert()
            bg = pygame.transform.scale(bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
        except Exception:
            pass

    # boy image
    boy = None
    bi = "assets/indian_boy.png"
    if os.path.exists(bi):
        try:
            boy = pygame.image.load(bi).convert_alpha()
            boy = pygame.transform.smoothscale(boy, (450,650))
        except Exception:
            boy = None

    # bg music (optional)
    music = "assets/birds_chirping.mp3"
    if os.path.exists(music) and mixer.get_init():
        try:
            mixer.music.load(music)
            mixer.music.play(-1)
        except Exception:
            pass

    # voice over (optional)
    voice_over = None
    vi = "assets/Intro_Recog.mp3"
    if os.path.exists(vi) and mixer.get_init():
        try:
            voice_over = mixer.Sound(vi)
        except Exception:
            voice_over = None

    # fruit images or placeholders
    def _img_or_placeholder(name):
        p = f"assets/fruit_{name}.png"
        if os.path.exists(p):
            try:
                im = pygame.image.load(p).convert_alpha()
                return pygame.transform.smoothscale(im, (60,60))
            except Exception:
                pass
        s = pygame.Surface((60,60), pygame.SRCALPHA)
        s.fill((random.randint(60,230), random.randint(60,230), random.randint(60,230), 255))
        return s

    fruit_images = {f: _img_or_placeholder(f) for f in FRUITS}

    # positions
    apples = [(220,260), (240,220), (260,120), (150,120), (50,100)]
    bananas = [(520,185), (540,250), (640,200), (560,210), (530,150)]
    grapes  = [(1250,350),(1200,380),(1120,360),(1350,390),(1110,420)]
    blues   = [(30,370), (150,420), (190,380), (70,400), (90,420)]
    tree_positions = {"apple": apples, "banana": bananas, "grapes": grapes, "blueberry": blues}

    # clues
    clues_text = {
        "apple":   {1:"click on the apple",   2:"It is typically round.",          3:"It is red in colour."},
        "banana":  {1:"click on the banana.", 2:"It is long and curved.",          3:"It is yellow in color."},
        "grapes":  {1:"click on the grapes.", 2:"They grow in bunches.",           3:"They are violet in colour."},
        "blueberry":{1:"click on blueberry.", 2:"It belongs to the berry family.", 3:"It is blue in color."},
    }

    # pre-generated audio load (do NOT generate here)
    clues_audio = {f:{} for f in FRUITS}
    for f in FRUITS:
        for lvl in (1,2,3):
            path = os.path.join("assets", "clues", f"{f}_clue{lvl}.mp3")
            if os.path.exists(path) and mixer.get_init():
                try:
                    clues_audio[f][lvl] = mixer.Sound(path)
                except Exception:
                    clues_audio[f][lvl] = None
            else:
                clues_audio[f][lvl] = None

    return {
        "bg": bg, "boy": boy, "voice_over": voice_over,
        "fruit_images": fruit_images, "tree_positions": tree_positions,
        "clues_text": clues_text, "clues_audio": clues_audio
    }

# ---------- UI screens ----------
def _show_instruction_box(screen, font):
    lines = [
        "Welcome to the Fruit Recognition Game!",
        "Listen to the clue and click the correct fruit.",
        "Use “Provide Clue” for more hints (up to 3) or “Repeat Instructions”.",
        "Press SPACE to start."
    ]
    screen.fill((0,0,0))
    y = 150
    for l in lines:
        surf = font.render(l, True, (255,255,255))
        screen.blit(surf, surf.get_rect(center=(SCREEN_WIDTH//2, y)))
        y += 50
    pygame.display.update()

    clk = pygame.time.Clock()
    waiting = True
    while waiting:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                waiting = False
        clk.tick(60)
    return True

def _blur_intro(screen, bg, boy):
    screen.blit(bg, (0,0))
    pygame.display.update()
    if _pump_delay(2500) is False:
        return False
    # blur layer
    blur = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    blur.fill((0,0,0)); blur.set_alpha(200)
    screen.blit(blur, (0,0))
    if boy: screen.blit(boy, (100, SCREEN_HEIGHT//2 - 250))
    pygame.display.update()
    return True

def _fade_out(screen):
    fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade.fill((0,0,0))
    clk = pygame.time.Clock()
    for a in range(0,255,10):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
        fade.set_alpha(a)
        screen.blit(fade, (0,0))
        pygame.display.update()
        clk.tick(1000//30)

# ---------- round logic ----------
def _run_round(screen, assets, button_font, font, round_num, fruit, time_limit=50):
    bg = assets["bg"]
    tree_positions = assets["tree_positions"]
    fruit_images = assets["fruit_images"]
    clues_text = assets["clues_text"]
    clues_audio = assets["clues_audio"]

    clue_btn = pygame.Rect(50, SCREEN_HEIGHT-70, 200, 60)
    repeat_btn = pygame.Rect(SCREEN_WIDTH-300, SCREEN_HEIGHT-70, 280, 60)
    clue_txt = button_font.render("Provide Clue", True, (255,255,255))
    repeat_txt = button_font.render("Repeat Instructions", True, (255,255,255))

    # first clue
    current_clue_text = clues_text[fruit][1]
    _play(clues_audio[fruit].get(1))

    clue_level = 1
    clues_used = 0
    incorrect_clicks = 0
    attempt_count = 0
    correct = False
    time_out = False
    response_time = 0.0
    err_msg = ""
    err_since = 0.0

    start_ts = time.time()
    clk = pygame.time.Clock()

    while True:
        elapsed = time.time() - start_ts
        if elapsed >= time_limit:
            time_out = True
            response_time = round(time_limit, 3)
            break

        # draw scene
        screen.blit(bg, (0,0))
        for f in FRUITS:
            for pos in tree_positions[f]:
                screen.blit(fruit_images[f], fruit_images[f].get_rect(center=pos))

        _draw_button(screen, clue_btn, clue_txt)
        _draw_button(screen, repeat_btn, repeat_txt)

        # show clue text
        if current_clue_text:
            c = font.render(current_clue_text, True, (255,255,255))
            screen.blit(c, c.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT-300)))

        # errors
        if err_msg and (time.time()-err_since < 2.0):
            m = font.render(err_msg, True, (255,0,0))
            screen.blit(m, m.get_rect(center=(SCREEN_WIDTH//2, 60)))
        else:
            err_msg = ""

        pygame.display.update()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return None
            if e.type == pygame.MOUSEBUTTONDOWN:
                mx, my = e.pos
                if clue_btn.collidepoint((mx,my)):
                    if clue_level < 3:
                        clue_level += 1
                        clues_used += 1
                        _play(clues_audio[fruit].get(clue_level))
                        current_clue_text = clues_text[fruit][clue_level]
                elif repeat_btn.collidepoint((mx,my)):
                    _play(clues_audio[fruit].get(clue_level))
                else:
                    attempt_count += 1
                    # correct?
                    hit = False
                    for pos in tree_positions[fruit]:
                        if fruit_images[fruit].get_rect(center=pos).collidepoint((mx,my)):
                            correct = True; hit = True
                            response_time = round(time.time()-start_ts, 3)
                            break
                    if not hit:
                        # clicked a different fruit
                        for other in FRUITS:
                            if other==fruit: continue
                            for pos in tree_positions[other]:
                                if fruit_images[other].get_rect(center=pos).collidepoint((mx,my)):
                                    incorrect_clicks += 1
                                    err_msg = "Try again or click 'Provide Clue'!"
                                    err_since = time.time()
                                    break
                if correct or attempt_count >= 5:
                    break
        if correct or attempt_count >= 5:
            break

        clk.tick(60)

    return {
        "round_num": round_num,
        "fruit": fruit,
        "clue_level": clue_level if correct else (0 if time_out else clue_level),
        "correct": correct,
        "response_time": response_time,
        "incorrect_clicks": incorrect_clicks,
        "clues_used": clues_used,
        "time_out": time_out,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }

# ---------- public entry ----------
def recog_test_main(screen):
    """
    Pipeline-safe entry point.
    Uses PROVIDED screen; does not init/quit pygame; never sys.exit; non-blocking.
    Returns dict of metrics.
    """
    # Fonts AFTER display exists
    font = _font("fonts/Nirmala.ttf", 40)
    button_font = _font("fonts/Nirmala.ttf", 45)

    assets = _load_assets(screen)

    # Intro overlay
    if not _show_instruction_box(screen, _font("fonts/Nirmala.ttf", 20)):
        return {}
    if not _blur_intro(screen, assets["bg"], assets["boy"]):
        return {}

    # Optional voice-over
    _play(assets["voice_over"])
    _pump_delay( int(1000 * getattr(assets["voice_over"], "get_length", lambda:0)()) )

    # Game rounds
    order = FRUITS[:]
    random.shuffle(order)
    attempts = []
    for i, f in enumerate(order, start=1):
        r = _run_round(screen, assets, button_font, font, i, f, time_limit=50)
        if r is None: return {}
        attempts.append(r)
        _fade_out(screen)

    # Save CSV (append)
    os.makedirs("data", exist_ok=True)
    path = os.path.join("data","Recognition_Test.csv")
    header = ["Round","Fruit","ClueLevelSuccess","Correct","ResponseTime",
              "IncorrectClicks","CluesUsed","TimeOut","Timestamp"]
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        wr = csv.writer(f)
        if new: wr.writerow(header)
        for a in attempts:
            wr.writerow([a["round_num"], a["fruit"], a["clue_level"], a["correct"],
                         a["response_time"], a["incorrect_clicks"], a["clues_used"],
                         a["time_out"], a["timestamp"]])

    # Aggregate
    total = len(attempts)
    acc = sum(1 for a in attempts if a["correct"]) / total * 100 if total else 0.0
    times = [a["response_time"] for a in attempts if not a["time_out"]]
    avg_rt = sum(times)/len(times) if times else 0.0

    return {
        "Recognition - Avg Accuracy (%)": round(acc, 2),
        "Recognition - Avg Response Time (s)": round(avg_rt, 2),
    }

# Standalone (debug) — optional
if __name__ == "__main__":
    pygame.init(); pygame.display.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    print(recog_test_main(screen))
    pygame.quit()
