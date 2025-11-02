import pygame
import time
import os
import csv
import random
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from gtts import gTTS
from pygame import mixer
import seaborn as sns

# Pygame Initialization
pygame.init()
mixer.init()

SESSION_ID = str(int(time.time()))
print(f"Current SESSION_ID: {SESSION_ID}")

# Screen Setup
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Visual Association Test")

# Load Assets
background = pygame.image.load("assets/VAT_background.png")
background = pygame.transform.scale(background, (SCREEN_WIDTH, SCREEN_HEIGHT))
blur_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
blur_surface.fill((0, 0, 0))
blur_surface.set_alpha(200)
indian_boy = pygame.image.load("assets/indian_boy.png")
indian_boy = pygame.transform.scale(indian_boy, (450, 650))

# Data Paths
DATA_CSV_PATH = "data/VAT.csv"
PLOTS_PATH = "Plots/VAT_metrics.png"

# Stimuli and responses
images1 = ['VAT/bicycle_helmet.png', 'VAT/chair_clock.png', 'VAT/child_ballon.png', 'VAT/dog_ball.png', 'VAT/nest_egg.png', 'VAT/shoes_hat.png']
images2 = ['VAT/bicycle.png', 'VAT/chair.png', 'VAT/child.png', 'VAT/dog.png', 'VAT/nest.png', 'VAT/shoes.png']
answers = {'VAT/bicycle.png':'helmet','VAT/chair.png':'clock','VAT/child.png':'balloon','VAT/dog.png':'ball','VAT/nest.png':'egg','VAT/shoes.png':'hat'}
options_dict = {
    'helmet':['helmet','cap','knee pad','phone'],
    'clock':['clock','watch','timer','chair'],
    'balloon':['balloon','kite','bubble','bottle'],
    'ball':['ball','frisbee','bat','cat'],
    'egg':['egg','omelet','shell','book'],
    'hat':['hat','cap','helmet','pen']
}
categories = {'helmet':'Objects','clock':'Landmarks','balloon':'Objects','ball':'Animals','egg':'Objects','hat':'Objects'}

# Metrics storage
correct_count = 0
trial_count = 0
response_times = []
trial_categories = []

# Ensure directories
os.makedirs("data", exist_ok=True)
os.makedirs("Plots", exist_ok=True)

# Speech helper

def generate_voice(text, filename):
    path = f"assets/{filename}.mp3"
    if not os.path.exists(path):
        tts = gTTS(text=text, lang='en', tld='co.in')
        tts.save(path)
    return path

# Logging

def log_response(trial, correct, rt, category):
    global trial_count
    trial_count += 1
    response_times.append(rt)
    trial_categories.append(category)
    mode = 'w' if trial_count == 1 else 'a'
    with open(DATA_CSV_PATH, mode, newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if mode == 'w':
            writer.writerow(['SessionID','Trial','Correct','ResponseTime','Category'])
        writer.writerow([SESSION_ID,trial,correct,rt,category])

# Intro screen

def play_intro():
    screen.blit(background,(0,0));pygame.display.update();time.sleep(2.5)
    screen.blit(blur_surface,(0,0));screen.blit(indian_boy,(SCREEN_WIDTH-450,SCREEN_HEIGHT//2-250));pygame.display.update()
    intro_mp3 = generate_voice('Welcome to VAT. Observe and recall.','VAT_intro')
    mixer.music.load(intro_mp3);mixer.music.play()
    while mixer.music.get_busy():pygame.time.wait(100)
    btn = pygame.Rect(SCREEN_WIDTH//2-100,SCREEN_HEIGHT-150,240,80)
    pygame.draw.rect(screen,(0,150,0),btn,border_radius=10)
    font = pygame.font.Font(None,50)
    txt = font.render("Let's Start",True,(255,255,255))
    screen.blit(txt,(SCREEN_WIDTH//2-60,SCREEN_HEIGHT-130));pygame.display.update()
    waiting=True
    while waiting:
        for e in pygame.event.get():
            if e.type==pygame.QUIT: return False
            if e.type==pygame.MOUSEBUTTONDOWN and btn.collidepoint(e.pos): waiting=False
    return True

# Display functions

def fade_out():
    overlay = pygame.Surface((SCREEN_WIDTH,SCREEN_HEIGHT));overlay.fill((0,0,0))
    for a in range(0,255,15):overlay.set_alpha(a);screen.blit(overlay,(0,0));pygame.display.update();pygame.time.delay(50)

def show_image(img_path, voice=None):
    img=pygame.image.load(f"assets/{img_path}");img=pygame.transform.scale(img,(420,420))
    screen.blit(background,(0,0));screen.blit(img,(690,80));pygame.display.update()
    if voice:
        mp3=generate_voice(voice,'VAT_instr');mixer.music.load(mp3);mixer.music.play()
        while mixer.music.get_busy():pygame.time.wait(100)
    time.sleep(5)

def show_mcq(img_path, correct_ans, first=False):
    img=pygame.image.load(f"assets/{img_path}");img=pygame.transform.scale(img,(400,300))
    screen.blit(background,(0,0));screen.blit(img,(600,200))
    instr_mp3=generate_voice('Select the missing item','VAT_mcq')
    if first: mixer.music.load(instr_mp3);mixer.music.play();
    buttons=[]
    opts=options_dict[correct_ans][:]
    random.shuffle(opts)
    font=pygame.font.Font('fonts/Nirmala.ttf',24)
    for i,opt in enumerate(opts):
        r=pygame.Rect(1000,150+i*80,200,60)
        pygame.draw.rect(screen,(255,255,255),r,border_radius=10)
        txt=font.render(opt,True,(0,0,0));screen.blit(txt,txt.get_rect(center=r.center))
        buttons.append((r,opt))
    pygame.display.update()
    start=time.time();attempts=0
    while True:
        for e in pygame.event.get():
            if e.type==pygame.QUIT: return False
            if e.type==pygame.MOUSEBUTTONDOWN:
                for r,opt in buttons:
                    if r.collidepoint(e.pos):
                        rt=time.time()-start
                        correct=1 if opt==correct_ans else 0
                        log_response(attempts+1,correct,rt,categories[correct_ans])
                        return True
        pygame.time.delay(50)

# VAT main

def VAT_main():
    global correct_count, trial_count
    if not play_intro(): return {}
    # Phase1
    for i,img in enumerate(images1):
        fade_out(); show_image(img,'Observe carefully' if i==0 else None)
    # Phase2
    for i,img in enumerate(images2):
        fade_out(); show_mcq(img,answers[img],first=(i==0))
    # Generate graphs
    df=pd.read_csv(DATA_CSV_PATH)
    # ... plotting code as before ...
    plt.tight_layout();plt.savefig(PLOTS_PATH);plt.close()
    # Summary metrics
    total=trial_count
    avg_corr=correct_count/total*100 if total else 0
    avg_rt=np.mean(response_times) if response_times else 0
    data_dict={
        'VAT-average correct':round(avg_corr,2),
        'VAT-average response time':round(avg_rt,2)
    }
    return data_dict

if __name__=='__main__':
    result=VAT_main()
    print('VAT_main returned:',result)
