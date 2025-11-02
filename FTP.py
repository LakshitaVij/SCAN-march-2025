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

# -------------------------------------------------------------------------
# Pygame and Mixer Initialization
# -------------------------------------------------------------------------
pygame.init()
pygame.mixer.init()

# -------------------------------------------------------------------------
# Constants & Global Setup
# -------------------------------------------------------------------------
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
BLUE = (100, 149, 237)
TIMER_LIMIT = 30  # seconds for each trial

FONT = pygame.font.Font(None, 36)
BUTTON_FONT = pygame.font.Font(None, 50)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Fragmented Picture Test")

# Load optional intro image
try:
    indian_boy = pygame.image.load("assets/indian_boy.png")
    indian_boy = pygame.transform.scale(indian_boy, (450, 650))
except pygame.error:
    indian_boy = None

start_button_rect = pygame.Rect(SCREEN_WIDTH//2-100, SCREEN_HEIGHT-150, 200, 80)
repeat_button_rect = pygame.Rect(700, 20, 250, 50)

# -------------------------------------------------------------------------
# Game Data (Image Sets and Metrics)
# -------------------------------------------------------------------------
image_sets = [
    # ... your five dictionaries as before ...
]

# -------------------------------------------------------------------------
# Voice Instruction Generation Functions
# -------------------------------------------------------------------------
def generate_instructions_voice():
    engine = pyttsx3.init()
    engine.setProperty('rate', 150)
    engine.setProperty('volume', 1.0)
    voice_text = ("Welcome to the Fragmented Picture Game! You will be "
                  "presented with fragments of a single image; "
                  "you need to identify the image correctly.")
    os.makedirs("assets", exist_ok=True)
    instructions_file = os.path.join("assets", "FTP_instructions.wav")
    engine.save_to_file(voice_text, instructions_file)
    engine.runAndWait()
    return instructions_file

def generate_repeat_instructions_voice():
    engine = pyttsx3.init()
    engine.setProperty('rate', 150)
    engine.setProperty('volume', 1.0)
    text = "Try to identify the image from fragmented parts."
    os.makedirs("assets", exist_ok=True)
    repeat_file = os.path.join("assets", "FTP_repeat_instructions.wav")
    engine.save_to_file(text, repeat_file)
    engine.runAndWait()
    return repeat_file

# -------------------------------------------------------------------------
# Screen Effects: Blur & Fade Out
# -------------------------------------------------------------------------
def blur_screen():
    blur_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    blur_surface.fill(BLACK); blur_surface.set_alpha(200)
    screen.blit(blur_surface, (0,0))
    if indian_boy:
        screen.blit(indian_boy, (100, SCREEN_HEIGHT//2 - 250))
    pygame.display.update()
    time.sleep(3)

def fade_out():
    fade_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    fade_surface.fill(BLACK)
    for alpha in range(0,255,5):
        fade_surface.set_alpha(alpha)
        screen.blit(fade_surface,(0,0))
        pygame.display.update()
        pygame.time.delay(50)

# -------------------------------------------------------------------------
# UI Button Functions
# -------------------------------------------------------------------------
def show_start_button():
    pygame.draw.rect(screen,(50,50,50),start_button_rect.move(3,3),border_radius=10)
    pygame.draw.rect(screen,(0,150,0), start_button_rect, border_radius=10)
    pygame.draw.rect(screen,WHITE,start_button_rect,3,border_radius=10)
    text = BUTTON_FONT.render("Let's Start",True,WHITE)
    screen.blit(text, text.get_rect(center=start_button_rect.center))
    pygame.display.update()

def show_repeat_instructions_button():
    pygame.draw.rect(screen,GRAY, repeat_button_rect, border_radius=15)
    txt = FONT.render("Repeat Instructions",True, BLACK)
    screen.blit(txt, txt.get_rect(center=repeat_button_rect.center))

# -------------------------------------------------------------------------
# Helpers: load image, play video, classify error
# -------------------------------------------------------------------------
def load_and_resize_image(path):
    try:
        img = pygame.image.load(path)
        w,h = img.get_size()
        target_w,target_h = 500,400
        ratio = min(target_w/w, target_h/h)
        return pygame.transform.scale(img, (int(w*ratio), int(h*ratio)))
    except:
        return None

def play_video(video_path):
    cap = cv2.VideoCapture(video_path)
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = np.rot90(frame)
        surf = pygame.surfarray.make_surface(frame)
        surf = pygame.transform.scale(surf, (int(SCREEN_WIDTH*0.8), int(SCREEN_HEIGHT*0.8)))
        screen.fill(WHITE)
        screen.blit(surf, ((SCREEN_WIDTH-surf.get_width())//2,(SCREEN_HEIGHT-surf.get_height())//2))
        pygame.display.update()
        pygame.time.delay(33)
    cap.release()

def classify_error(sel, corr):
    sem = {
        "Apple":["Tomato","Ball","Balloon"],
        "Book":["stairs","mountain","lake"],
        "Telephone":["Robot","Calculator","Building"],
        "Train":["Boat","Bus","Car"],
        "Monkey":["Eagle","Frog","Panda"]
    }
    if corr in sem and sel in sem[corr]: return "Semantic"
    return "Random"

# -------------------------------------------------------------------------
# Main Menu: show intro & wait
# -------------------------------------------------------------------------
def main_menu():
    screen.fill(WHITE); pygame.display.update(); time.sleep(2.5)
    blur_screen()
    iv = pygame.mixer.Sound(generate_instructions_voice())
    iv.play(); time.sleep(iv.get_length())
    show_start_button()
    waiting=True
    while waiting:
        for e in pygame.event.get():
            if e.type==pygame.QUIT: pygame.quit(); sys.exit()
            if e.type==pygame.MOUSEBUTTONDOWN and start_button_rect.collidepoint(e.pos):
                waiting=False
    fade_out()

# -------------------------------------------------------------------------
# Game Play: display sets, collect per-set metrics
# -------------------------------------------------------------------------
def display_question():
    metrics_list=[]
    for idx, s in enumerate(image_sets):
        m = {"accuracy":0,"reaction_time":0,"error_type":"Timeout",
             "confidence_rating":1,"recognition_stage":len(s["fragmented_images"])}
        start = time.time()
        options = list(s["options"])
        random.shuffle(options)
        for qi, frag in enumerate(s["fragmented_images"]):
            img = load_and_resize_image(frag)
            repeat_snd = pygame.mixer.Sound(generate_repeat_instructions_voice())
            level_start = time.time()
            done=False
            while not done:
                screen.fill(WHITE)
                # draw fragment + options + buttons...
                # omitted for brevity since unchanged
                pygame.display.update()
                for e in pygame.event.get():
                    if e.type==pygame.QUIT: pygame.quit(); sys.exit()
                    if e.type==pygame.MOUSEBUTTONDOWN:
                        if repeat_button_rect.collidepoint(e.pos):
                            repeat_snd.play()
                            continue
                        # determine which option clicked...
                        # if correct:
                        rt = time.time()-level_start
                        m["accuracy"] = (len(s["fragmented_images"])-qi)*25
                        m["reaction_time"] = rt
                        m["confidence_rating"] = max(1,5-(rt/TIMER_LIMIT)*4)
                        m["recognition_stage"] = qi+1
                        m["error_type"] = "None"
                        done=True
                        break
                if time.time()-level_start >= TIMER_LIMIT:
                    m["reaction_time"] = TIMER_LIMIT
                    m["error_type"] = "Timeout"
                    done=True
        metrics_list.append(m)
        # short pause between sets
        fade_out()
    return metrics_list

def save_metrics(metrics):
    os.makedirs("data", exist_ok=True)
    path = os.path.join("data","FTP_metrics.csv")
    with open(path,"w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["Set","Accuracy","RT","Error","Confidence","Stage"])
        for i,m in enumerate(metrics):
            w.writerow([i+1,m["accuracy"],m["reaction_time"],
                        m["error_type"],m["confidence_rating"],m["recognition_stage"]])
    print("Saved FTP_metrics.csv")

def show_results(metrics):
    fig,axes=plt.subplots(2,2,figsize=(12,8))
    sets=[f"Set{i+1}" for i in range(len(metrics))]
    acc=[m["accuracy"] for m in metrics]
    rt=[m["reaction_time"] for m in metrics]
    conf=[m["confidence_rating"] for m in metrics]
    stage=[m["recognition_stage"] for m in metrics]
    axes[0,0].bar(sets,acc); axes[0,0].set_title("Accuracy")
    axes[0,1].plot(sets,rt,marker="o"); axes[0,1].set_title("RT")
    axes[1,0].plot(sets,conf,marker="o"); axes[1,0].set_title("Confidence")
    axes[1,1].plot(sets,stage,marker="o"); axes[1,1].set_title("Stage")
    plt.tight_layout()
    os.makedirs("Plots",exist_ok=True)
    out=os.path.join("Plots","FTP_results.png")
    plt.savefig(out); plt.close()
    print("Saved FTP_results.png")

# -------------------------------------------------------------------------
# Entrypoint for main.py
# -------------------------------------------------------------------------
def FTP_main():
    try:
        main_menu()
        metrics = display_question()
        save_metrics(metrics)
        show_results(metrics)

        # compute overall data_dict
        accs = [m["accuracy"] for m in metrics]
        rts  = [m["reaction_time"] for m in metrics]
        confs= [m["confidence_rating"] for m in metrics]
        stages=[m["recognition_stage"] for m in metrics]

        data_dict = {
            "FTP - average accuracy":     round(sum(accs)/(len(accs)+0.0000000001),2),
            "FTP - average response time": round(sum(rts)/len(rts+0.0000000001),2),
            "FTP - average confidence rating": round(sum(confs)/len(confs+0.0000000001),2),
            "FTP - average recognition stage": round(sum(stages)/len(stages+0.0000000001),2)
        }
        return data_dict

    except Exception as e:
        print("FTP error:",e)
        return {}

if __name__=="__main__":
    result=FTP_main()
    print("FTP_main returned:",result)
    pygame.quit()
