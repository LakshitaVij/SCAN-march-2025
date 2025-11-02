# Math_Test.py  — pipeline-safe, optimized
import os, csv, time, random, re, hashlib
import pygame
from pygame import mixer
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Optional TTS (cached); falls back to no audio if not available
try:
    from gtts import gTTS
    HAS_GTTS = True
except Exception:
    HAS_GTTS = False

# ----------------------- Config -----------------------
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
ASSETS = "assets"
VOX_DIR = os.path.join(ASSETS, "Math_test_voices")
DATA_DIR = "data"
PLOTS_DIR = "Plots"
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(PLOTS_DIR, exist_ok=True)
os.makedirs(VOX_DIR, exist_ok=True)

DATA_CSV_PATH = os.path.join(DATA_DIR, "Math_csv.csv")
PLOTS_PATH = os.path.join(PLOTS_DIR, "math_tasks_graph.png")
QUESTION_FILE = "New_Questions.csv"

# --------------- Safe pygame helpers ------------------
def _ensure_pygame():
    """Init pygame subsystems idempotently (no quitting)."""
    if not pygame.get_init(): pygame.init()
    if not pygame.font.get_init(): pygame.font.init()
    if not pygame.display.get_init(): pygame.display.init()
    if not mixer.get_init():
        try:
            mixer.init()
        except Exception:
            pass

def _get_screen():
    """Use existing screen if present; else create a temporary one (and mark it)."""
    screen = pygame.display.get_surface()
    created = False
    if screen is None:
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        created = True
    return screen, created

def _font(path, size):
    try:
        return pygame.font.Font(path, size)
    except Exception:
        return pygame.font.Font(None, size)

def _pump_delay(ms=1500, fps=60):
    """Non-blocking wait that pumps events; returns False on QUIT."""
    clk = pygame.time.Clock()
    elapsed = 0
    while elapsed < ms:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False
        clk.tick(fps)
        elapsed += clk.get_time()
    return True

def _fade_out(screen, dur_ms=500):
    fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade.fill((0,0,0))
    clk = pygame.time.Clock()
    elapsed = 0
    while elapsed < dur_ms:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
        alpha = int(255 * (elapsed / dur_ms))
        fade.set_alpha(alpha)
        screen.blit(fade, (0,0))
        pygame.display.update()
        clk.tick(60)
        elapsed += clk.get_time()

# ----------------- Asset loading ----------------------
def _load_assets():
    # Backgrounds (with fallbacks)
    bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)); bg.fill((235, 238, 245))
    try:
        p = os.path.join(ASSETS, "Math test.png")
        if os.path.exists(p):
            bg = pygame.transform.smoothscale(pygame.image.load(p).convert(), (SCREEN_WIDTH, SCREEN_HEIGHT))
    except Exception: pass

    qa_bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)); qa_bg.fill((245, 247, 252))
    try:
        p = os.path.join(ASSETS, "Q_and_A_background.png")
        if os.path.exists(p):
            qa_bg = pygame.transform.smoothscale(pygame.image.load(p).convert(), (SCREEN_WIDTH, SCREEN_HEIGHT))
    except Exception: pass

    boy = None
    try:
        p = os.path.join(ASSETS, "indian_boy.png")
        if os.path.exists(p):
            boy = pygame.transform.smoothscale(pygame.image.load(p).convert_alpha(), (450, 650))
    except Exception: pass

    # Background music (optional)
    try:
        music = os.path.join(ASSETS, "birds_chirping.mp3")
        if os.path.exists(music) and mixer.get_init():
            if not mixer.music.get_busy():
                mixer.music.load(music); mixer.music.play(-1)
    except Exception: pass

    # Intro voice (optional, played via music channel)
    intro_voice = os.path.join(ASSETS, "math_test_intro.mp3")
    if not os.path.exists(intro_voice):
        intro_voice = None

    return {"bg": bg, "qa_bg": qa_bg, "boy": boy, "intro_voice": intro_voice}

# ------------------ TTS (cached) ----------------------
def _hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]

def tts_cached(text: str) -> str | None:
    """Generate or reuse cached MP3 for the text. Returns path or None."""
    if not HAS_GTTS or not mixer.get_init():
        return None
    fn = f"q_{_hash(text)}.mp3"
    path = os.path.join(VOX_DIR, fn)
    if not os.path.exists(path):
        try:
            gTTS(text=text, lang="en").save(path)
        except Exception:
            return None
    return path

# ---------------- UI helpers / drawing ----------------
def _wrap(text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = w if not cur else cur + " " + w
        if font.size(test)[0] <= max_w: cur = test
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def _draw_multiline(screen, text, font, color, x, y, max_w, line_spacing=6):
    yoff = 0
    for line in _wrap(text, font, max_w):
        surf = font.render(line, True, color)
        screen.blit(surf, (x, y + yoff))
        yoff += surf.get_height() + line_spacing

def _button(screen, rect, label_surf):
    pygame.draw.rect(screen, (50,50,50), rect.move(3,3), border_radius=10)
    pygame.draw.rect(screen, (0,140,90), rect, border_radius=10)
    pygame.draw.rect(screen, (255,255,255), rect, 2, border_radius=10)
    screen.blit(label_surf, label_surf.get_rect(center=rect.center))

def _primary_button(screen, rect, label_surf):
    pygame.draw.rect(screen, (50,50,50), rect.move(3,3), border_radius=12)
    pygame.draw.rect(screen, (0,120,220), rect, border_radius=12)
    pygame.draw.rect(screen, (255,255,255), rect, 2, border_radius=12)
    screen.blit(label_surf, label_surf.get_rect(center=rect.center))

# ---------------- Option helpers ----------------------
def strip_mc_label(s: str) -> str:
    return re.sub(r"^\s*\([A-Z]\)\s*", "", str(s)).strip()

def sum_coins(option_text):
    matches = re.findall(r"₹?\s*(\d+(?:\.\d+)?)", option_text)
    if not matches: return None
    try:
        return sum(float(m) for m in matches)
    except Exception:
        return None

def parse_pct_expr(text):
    m = re.match(r"^\s*(\d+(?:\.\d+)?)%\s*(increase|decrease)?\s*$", str(text), re.I)
    return (float(m.group(1)), (m.group(2) or "").lower()) if m else None

def generate_textual_variants(correct_text, count=3):
    pattern = r"(\d+(?:\.\d+)?%?)"
    found = re.findall(pattern, correct_text)
    variants = []
    for _ in range(count):
        new_text = correct_text
        if found:
            for num_str in found:
                if num_str.endswith("%"):
                    val = max(0.0, round(float(num_str[:-1]) + random.uniform(-3, 3), 1))
                    repl = f"{val}%"
                else:
                    val = round(float(num_str) * (1 + random.uniform(-0.2, 0.2)), 2)
                    repl = str(val)
                new_text = re.sub(re.escape(num_str), repl, new_text, count=1)
        else:
            new_text += " (alt)"
        if new_text.strip().lower() == correct_text.strip().lower():
            new_text += " (v)"
        variants.append(new_text)
    return variants

def generate_similar_distractor(correct_answer):
    coin_val = sum_coins(correct_answer)
    if coin_val is not None:
        variant = round(coin_val * (1 + np.random.uniform(-0.2, 0.2)), 2)
        return f"₹{variant}" if "₹" in correct_answer else str(variant)
    pct = parse_pct_expr(correct_answer)
    if pct:
        val, direction = pct
        new_val = max(0.0, round(val + random.uniform(-3, 3), 1))
        if direction:
            alt = random.choice([direction, "increase" if direction == "decrease" else "decrease"])
            return f"{new_val}% {alt}"
        return f"{new_val}%"
    return generate_textual_variants(correct_answer, 1)[0]

def filter_duplicate_sums(options, correct_str):
    csum = sum_coins(correct_str)
    if csum is None: return options
    out = []
    for opt in options:
        if opt.strip().lower() == correct_str.lower():
            out.append(opt); continue
        s = sum_coins(opt)
        if s is not None and abs(s - csum) < 1e-9:
            continue
        out.append(opt)
    return out

def get_options(row):
    correct = strip_mc_label(str(row["correct_answer"]))
    if pd.isna(row.get("options")) or str(row.get("options")).strip().lower() in ["", "nan"]:
        opts = [correct] + [generate_similar_distractor(correct) for _ in range(3)]
    else:
        raw = [o for o in str(row["options"]).split(";") if o.strip()]
        opts = [strip_mc_label(o) for o in raw]
        # ensure exactly one correct present
        found = any(o.lower() == correct.lower() for o in opts)
        if not found: opts.append(correct)
    opts = filter_duplicate_sums(opts, correct)
    while len(opts) < 4:
        d = generate_similar_distractor(correct)
        if d not in opts: opts.append(d)
    random.shuffle(opts)
    return opts

# ---------------- CSV + Graphs ------------------------
def _ensure_header(path, header):
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerow(header)

def update_csv_data(session_time, question_data):
    header = ["SessionID", "Correct", "ResponseTime", "QuestionNature", "Category"]
    _ensure_header(DATA_CSV_PATH, header)
    with open(DATA_CSV_PATH, "a", newline="", encoding="utf-8-sig") as f:
        wr = csv.writer(f)
        for row in question_data:
            wr.writerow([session_time, row["correct"], row["response_time"],
                         row["question_nature"], row["category"]])

def generate_session_graphs(session_time):
    if not os.path.isfile(DATA_CSV_PATH): return
    df = pd.read_csv(DATA_CSV_PATH, encoding="utf-8-sig", dtype={"SessionID": str})
    sdf = df[df["SessionID"] == str(session_time)].copy()
    if sdf.empty: return
    sdf["CorrectBinary"] = sdf["Correct"].astype(int)
    acc = sdf["CorrectBinary"].mean() * 100
    rt = sdf["ResponseTime"].mean()

    plt.figure(figsize=(12, 8))

    plt.subplot(2,2,1)
    plt.title("Overall Accuracy & Response Time")
    plt.bar(["Accuracy (%)"], [acc], label="Accuracy")
    plt.bar(["Response Time (s)"], [rt], label="Response Time")
    plt.legend()

    plt.subplot(2,2,2)
    plt.title("Response Time per Question")
    x = range(1, len(sdf)+1)
    plt.scatter(x, sdf["ResponseTime"], c=sdf["CorrectBinary"])
    plt.xlabel("Question Index"); plt.ylabel("Response Time (s)")

    plt.subplot(2,2,3)
    plt.title("Performance by Question Nature")
    if "QuestionNature" in sdf.columns:
        grp = sdf.groupby("QuestionNature")["CorrectBinary"].mean()*100
        if len(grp)>0:
            grp.plot(kind="bar")
            plt.ylabel("Accuracy (%)"); plt.xticks(rotation=0)
        else:
            plt.text(0.5,0.5,"No data", ha="center", va="center")
    else:
        plt.text(0.5,0.5,"No 'QuestionNature' column", ha="center", va="center")

    plt.subplot(2,2,4)
    plt.title("Cumulative Accuracy Progression")
    sdf = sdf.reset_index(drop=True)
    sdf["CumAcc"] = sdf["CorrectBinary"].cumsum() / (sdf.index + 1) * 100
    plt.plot(sdf.index + 1, sdf["CumAcc"], marker="o")
    plt.xlabel("Question #"); plt.ylabel("Cumulative Accuracy (%)")

    plt.tight_layout()
    plt.savefig(PLOTS_PATH)
    plt.close()

# ---------------- Screens / flows ---------------------
def _draw_start(screen, assets, fonts):
    screen.blit(assets["bg"], (0,0))
    # blurred overlay & boy
    blur = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)); blur.fill((0,0,0)); blur.set_alpha(180)
    screen.blit(blur, (0,0))
    if assets["boy"]: screen.blit(assets["boy"], (SCREEN_WIDTH - 450, SCREEN_HEIGHT//2 - 250))
    # button
    btn = pygame.Rect(SCREEN_WIDTH//2 - 120, SCREEN_HEIGHT - 150, 240, 80)
    _primary_button(screen, btn, fonts["button"].render("Let's Start", True, (255,255,255)))
    pygame.display.update()
    return btn

def _play_intro(assets):
    if not mixer.get_init() or not assets["intro_voice"]: return
    try:
        mixer.music.load(assets["intro_voice"]); mixer.music.play()
        # pump while playing
        clk = pygame.time.Clock()
        while mixer.music.get_busy():
            for e in pygame.event.get():
                if e.type == pygame.QUIT: return
            clk.tick(60)
    except Exception:
        pass

def _show_question(screen, qa_bg, fonts, question, options):
    screen.blit(qa_bg, (0,0))
    _draw_multiline(screen, question, fonts["question"], (10,10,10), 100, 90, SCREEN_WIDTH-200)

    buttons = []
    btn_w, btn_h, gap = 560, 64, 18
    top = 320; cx = SCREEN_WIDTH//2
    for i, opt in enumerate(options):
        rect = pygame.Rect(cx - btn_w//2, top + i*(btn_h+gap), btn_w, btn_h)
        _button(screen, rect, fonts["option"].render(opt, True, (255,255,255)))
        buttons.append((rect, opt))

    rpt = pygame.Rect(SCREEN_WIDTH - 330, SCREEN_HEIGHT - 90, 280, 60)
    _primary_button(screen, rpt, fonts["option"].render("Repeat Question", True, (255,255,255)))
    pygame.display.update()
    return buttons, rpt

# --------------- Core test routine -------------------
def run_test(session_time, screen, fonts):
    if not os.path.isfile(QUESTION_FILE):
        print(f"Question file '{QUESTION_FILE}' not found.")
        return False

    try:
        qdf = pd.read_csv(QUESTION_FILE, encoding="utf-8-sig", on_bad_lines='skip')
    except Exception as e:
        print(f"Error reading CSV: {e}"); return False

    qdf.dropna(subset=["question_text", "correct_answer"], inplace=True)
    qdf = qdf[(qdf["question_text"].str.strip()!="") & (qdf["correct_answer"].str.strip()!="")]

    if "question_nature" not in qdf.columns: qdf["question_nature"] = "unknown"
    qdf["question_nature"] = qdf["question_nature"].fillna("unknown")

    categories = ["Adding numbers", "Percentages", "Number Sequences", "Multiplication"]
    # Difficulty grid allowed: 0.8, 1.2, 1.6 (floats in CSV). Start at 1.2
    cat_diff = {c: 1.2 for c in categories}

    N = 5
    question_data = []
    for _ in range(N):
        cat = random.choice(categories)
        cur = cat_diff[cat]
        cand = qdf[(qdf["type"]==cat) & (qdf["difficulty"]==cur)]
        if cand.empty:
            cat_any = qdf[qdf["type"]==cat]
            if cat_any.empty: continue
            # nearest difficulty
            cand = cat_any.iloc[(cat_any["difficulty"] - cur).abs().argsort()[:1]]
        row = cand.sample(1).iloc[0]
        qdf.drop(row.name, inplace=True)

        question = str(row["question_text"])
        q_nature = str(row["question_nature"])
        correct_answer = strip_mc_label(str(row["correct_answer"]))
        options = get_options(row)

        # TTS (cached)
        vpath = tts_cached(question)
        if vpath and mixer.get_init():
            try:
                mixer.music.load(vpath); mixer.music.play()
            except Exception: pass

        buttons, rpt = _show_question(screen, _load_assets()["qa_bg"], fonts, question, options)

        rt_start = time.time()
        answered, is_correct, rt, timeout = False, False, 0.0, False
        clk = pygame.time.Clock()

        while True:
            # timeout (90s)
            if (time.time() - rt_start) >= 90:
                timeout = True; rt = 90.0; break

            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    return False
                if e.type == pygame.MOUSEBUTTONDOWN:
                    if rpt.collidepoint(e.pos):
                        if vpath and mixer.get_init():
                            try:
                                mixer.music.stop(); mixer.music.load(vpath); mixer.music.play()
                            except Exception: pass
                    else:
                        for rect, opt in buttons:
                            if rect.collidepoint(e.pos):
                                answered = True
                                rt = round(time.time() - rt_start, 3)
                                is_correct = (opt.strip().lower() == correct_answer.strip().lower())
                                break
            if answered: break
            clk.tick(60)

        # update difficulty
        if is_correct and cat_diff[cat] < 1.6: cat_diff[cat] += 0.4
        if (not is_correct or timeout) and cat_diff[cat] > 0.8: cat_diff[cat] -= 0.4

        question_data.append({
            "correct": is_correct,
            "response_time": rt,
            "question_nature": q_nature,
            "category": cat
        })
        _fade_out(screen, 350)

    update_csv_data(str(session_time), question_data)
    generate_session_graphs(str(session_time))

    total = len(question_data)
    if total == 0: return {"Math-Avg correct answers":"0%","Math-Avg response time (ms)":"0 ms"}
    acc = sum(1 for q in question_data if q["correct"]) / total * 100
    avg_rt_ms = np.mean([q["response_time"] for q in question_data]) * 1000.0
    return {
        "Math-Avg correct answers": f"{acc:.2f}%",
        "Math-Avg response time (ms)": f"{avg_rt_ms:.2f} ms"
    }

# ---------------- Public entrypoint -------------------
def Math_test_main(session_time):
    """
    Pipeline-safe entrypoint.
    - Uses existing pygame display if available; otherwise creates a temporary one.
    - Does NOT quit pygame or exit the process.
    - Returns a dict with Math metrics.
    """
    _ensure_pygame()
    screen, created = _get_screen()
    assets = _load_assets()
    fonts = {
        "button": _font("fonts/Nirmala.ttf", 50),
        "question": _font("fonts/Nirmala.ttf", 38),
        "option": _font("fonts/Nirmala.ttf", 36),
        "small": _font("fonts/Nirmala.ttf", 22),
    }

    # Intro panel
    screen.blit(assets["bg"], (0,0)); pygame.display.update()
    if not _pump_delay(1500): return {}
    btn = _draw_start(screen, assets, fonts)
    # Play intro VO (non-blocking with event pump)
    _play_intro(assets)

    # Wait for click on "Let's Start"
    clk = pygame.time.Clock()
    waiting = True
    while waiting:
        for e in pygame.event.get():
            if e.type == pygame.QUIT: return {}
            if e.type == pygame.MOUSEBUTTONDOWN and btn.collidepoint(e.pos):
                waiting = False
        clk.tick(60)

    _fade_out(screen, 450)

    # Short explainer (if you have your whiskers helper, call it here safely)
    # from modules.whisker_helper import whiskers_explains
    # try:
    #     whiskers_explains("Welcome to the Math Game! You have 50 seconds per question. Use 'Repeat Question' anytime.", None, screen)
    # except Exception:
    #     pass
    _pump_delay(300)

    result = run_test(session_time, screen, fonts)
    # Do not pygame.quit() here. Let the main orchestrator manage lifecycle.
    return result
