import os
# Use dummy audio driver for SDL to avoid conflicts with PyAudio
os.environ["SDL_AUDIODRIVER"] = "dummy"
import pygame
import sys
import time
import csv
import threading
import wave
import numpy as np
import matplotlib.pyplot as plt
import pyttsx3
import pyaudio
import speech_recognition as sr
import parselmouth
import librosa
from pygame.locals import QUIT, MOUSEBUTTONDOWN, KEYDOWN, K_RETURN, K_BACKSPACE

# -------------------------------------------------------------------------
# Global Setup
# -------------------------------------------------------------------------
def check_quit():
    for event in pygame.event.get():
        if event.type == QUIT:
            pygame.quit()
            sys.exit()
        yield event

pygame.display.init()
pygame.font.init()
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Neuro Speech Reading Test")
button_font = pygame.font.Font(None, 40)
small_font = pygame.font.Font(None, 36)
WHITE, GRAY, DARK_GRAY = (255,255,255), (60,60,60), (40,40,40)
BACKGROUND_COLOR = (100,150,200)
os.makedirs("data", exist_ok=True)
os.makedirs("Plots", exist_ok=True)

# -------------------------------------------------------------------------
# Utility: Speak
# -------------------------------------------------------------------------
def speak(text):
    engine = pyttsx3.init()
    engine.setProperty('rate', 120)
    engine.say(text)
    engine.runAndWait()

# -------------------------------------------------------------------------
# Audio Recording with clickable Done
# -------------------------------------------------------------------------
def audio_record_thread(stop_event, frames, stream, CHUNK):
    while not stop_event.is_set():
        try:
            frames.append(stream.read(CHUNK))
        except Exception:
            break

def record_audio(prompt_text, filename, time_limit=100):
    CHUNK, FORMAT, CHANNELS, RATE = 1024, pyaudio.paInt16, 1, 16000
    pa = pyaudio.PyAudio()
    stream = pa.open(format=FORMAT, channels=CHANNELS, rate=RATE,
                     input=True, frames_per_buffer=CHUNK)
    frames, stop_event = [], threading.Event()
    thread = threading.Thread(target=audio_record_thread,
                              args=(stop_event, frames, stream, CHUNK),
                              daemon=True)
    thread.start()

    btn = pygame.Rect(SCREEN_WIDTH//2-75, SCREEN_HEIGHT-100, 150, 50)
    start_time = time.time()
    done = False
    while not done:
        screen.fill(BACKGROUND_COLOR)

        lines, cur = [], ''
        for word in prompt_text.split():
            test = cur + word + ' '
            if small_font.render(test, True, WHITE).get_width() > SCREEN_WIDTH-100:
                lines.append(cur)
                cur = word + ' '
            else:
                cur = test
        lines.append(cur)
        y = 100
        for ln in lines:
            screen.blit(small_font.render(ln, True, WHITE), (50, y))
            y += 30
        pygame.draw.rect(screen, DARK_GRAY, btn, border_radius=5)
        screen.blit(button_font.render("Done", True, WHITE), btn.center)
        pygame.display.flip()

        for ev in check_quit():
            if ev.type == MOUSEBUTTONDOWN and btn.collidepoint(ev.pos):
                done = True
            if ev.type == KEYDOWN and ev.key == K_RETURN:
                done = True
        if time.time() - start_time >= time_limit:
            done = True
        pygame.time.delay(100)

    stop_event.set()
    thread.join()
    stream.stop_stream()
    stream.close()
    pa.terminate()

    duration = time.time() - start_time
    filepath = os.path.join("data", filename)
    with wave.open(filepath, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(pa.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b''.join(frames))
    print(f"Audio saved to {filepath} ({duration:.2f}s)")
    return filepath, duration

# -------------------------------------------------------------------------
# Speech Analysis
# -------------------------------------------------------------------------
def transcribe(wav):
    r = sr.Recognizer()
    try:
        with sr.AudioFile(wav) as src:
            audio = r.record(src)
        return r.recognize_google(audio).lower()
    except:
        return ''


def analyze_speech(wav):
    snd = parselmouth.Sound(wav)
    dur = snd.get_total_duration()
    pitches = snd.to_pitch().selected_array['frequency']
    voiced = pitches[pitches > 0]
    mean_p = float(np.mean(voiced)) if voiced.size else 0.0
    std_p = float(np.std(voiced)) if voiced.size else 0.0
    transcription = transcribe("data/cat_reading.wav")
    wc = len(transcription.split())
    rate = (wc / dur * 60) if dur > 0 else 0.0
    y, _ = librosa.load(wav, sr=None)
    intervals = librosa.effects.split(y, top_db=20)
    pauses = max(0, len(intervals) - 1)
    return {"duration": dur, "pitch_mean": mean_p,
            "pitch_std": std_p, "word_count": wc,
            "speech_rate": rate, "pauses": pauses}

# -------------------------------------------------------------------------
# Plot Metrics
# -------------------------------------------------------------------------
def plot_metrics(m):
    fig, ax = plt.subplots(1, 3, figsize=(12, 4))
    ax[0].bar(["Mean P", "Std P"], [m["pitch_mean"], m["pitch_std"]]); ax[0].set_title("Pitch")
    ax[1].bar(["WPM"], [m["speech_rate"]]); ax[1].set_title("Rate")
    ax[2].bar(["Pauses"], [m["pauses"]]); ax[2].set_title("Pauses")
    plt.tight_layout()
    out = os.path.join("Plots", "speech_results.png")
    plt.savefig(out); plt.close()
    print(f"Plots saved to {out}")

# -------------------------------------------------------------------------
# Text Input
# -------------------------------------------------------------------------
def ask_input(q):
    box = pygame.Rect(100, SCREEN_HEIGHT//2, SCREEN_WIDTH-200, 50)
    txt = ''
    while True:
        screen.fill((120, 180, 220))
        screen.blit(small_font.render(q, True, WHITE), (100, SCREEN_HEIGHT//2-60))
        pygame.draw.rect(screen, WHITE, box, 2)
        screen.blit(small_font.render(txt, True, DARK_GRAY), (box.x+5, box.y+5))
        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == KEYDOWN:
                if e.key == K_RETURN: return txt.lower()
                if e.key == K_BACKSPACE: txt = txt[:-1]
                elif len(txt) < 50: txt += e.unicode

# -------------------------------------------------------------------------
# Cat Flow
# -------------------------------------------------------------------------
def cat_flow():
    para = "Once upon a time, a curious cat wandered into a forest with tall trees and hidden waterfalls. After a light rain, they saw a rainbow by the river. The cat met a friendly fox and they became friends."
    speak("Read this paragraph aloud and click Done when finished.")
    path, _ = record_audio(para, "cat_reading.wav")
    qs = ["Who was the main character?", "What location was mentioned?", "What did they see after rain?"]
    exp = [["cat"], ["forest"], ["rainbow"]]
    corr = 0
    for i, q in enumerate(qs):
        ans = ask_input(q)
        if any(e in ans for e in exp[i]): corr += 1
    acc = corr / len(qs) * 100
    mets = analyze_speech(path)
    return mets, acc

# -------------------------------------------------------------------------
# Grouping Test
# -------------------------------------------------------------------------
def grouping_test():
    items = ["Bananas", "Oranges", "Carrots", "Cabbage", "Tea", "Coffee"]
    groups = [set(items[:2]), set(items[2:4]), set(items[4:6])]
    btns = [pygame.Rect(50 + (i % 3) * 200, 200 + (i // 3) * 100, 180, 50) for i in range(len(items))]
    grouping_score = 0
    # Phase 1: Pair selection
    for idx, prompt in enumerate(["Select first pair and press enter", "Select second pair and press enter.", "Select third pai and press enter."]):
        selected = set()
        done = False
        while not done:
            screen.fill(BACKGROUND_COLOR)
            screen.blit(small_font.render(prompt, True, WHITE), (50, 100))
            for i, name in enumerate(items):
                color = DARK_GRAY if name in selected else GRAY
                pygame.draw.rect(screen, color, btns[i], border_radius=5)
                screen.blit(small_font.render(name, True, WHITE), btns[i].center)
            pygame.display.flip()
            for e in pygame.event.get():
                if e.type == MOUSEBUTTONDOWN:
                    for j, r in enumerate(btns):
                        if r.collidepoint(e.pos):
                            itm = items[j]
                            if itm in selected:
                                selected.remove(itm)
                            elif len(selected) < 2:
                                selected.add(itm)
                if e.type == KEYDOWN and e.key == K_RETURN:
                    done = True
        if selected == groups[idx]:
            grouping_score += 1
    
    # Phase 2: Category naming
    cat_prompts = [
        "Name the category of Bananas & Oranges.",
        "Name the category of Carrots & Cabbage.",
        "Name the category of Tea & Coffee."
    ]
    valid_sets = [
        {"fruit", "fruits"},
        {"vegetable", "vegetables"},
        {"drink", "drinks", "beverage", "beverages"}
    ]
    category_score = 0
    for idx, cp in enumerate(cat_prompts):
        speak(cp)
        wav_name = f"category_{idx}.wav"
        path, _ = record_audio(cp, wav_name)
        resp = transcribe(path)
        if any(w in resp for w in valid_sets[idx]):
            category_score += 1
    category_accuracy = (category_score / len(cat_prompts)) * 100
    return grouping_score, category_accuracy

# -------------------------------------------------------------------------
# Saving Results
# -------------------------------------------------------------------------
def save_all(metrics, comp_accuracy, transcription, participant_id=None):
    if participant_id is None:
        # Generate a unique file name with timestamp if no participant ID is provided
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        filename = f"cat_speech_test_{timestamp}.csv"
    else:
        filename = f"cat_speech_test_{participant_id}.csv"
    
    path = os.path.join("data", filename)
    
    # Create and write CSV file for the new participant
    with open(path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            "Timestamp", "PitchMean(Hz)", "PitchStd(Hz)", "Duration(sec)",
            "WordCount", "SpeechRate(WPM)", "PauseCount",
            "ComprehensionAcc(%)", "Transcription"
        ])
        writer.writerow([
            time.strftime("%Y-%m-%d %H:%M:%S"),
            metrics["pitch_mean"], metrics["pitch_std"], metrics["duration"],
            metrics["word_count"], metrics["speech_rate"], metrics["pauses"],
            comp_accuracy, transcription
        ])
    print(f"Results saved to {path}")


def save_all_ram(grouping_score, category_accuracy, filename="ram.csv"):
    path = os.path.join("data", filename)
    first = not os.path.isfile(path)

    with open(path, 'a', newline='') as f:
        writer = csv.writer(f)

        if first:
            writer.writerow([
                "Timestamp", "GroupingScore", "CategoryAccuracy"
            ])

        writer.writerow([
            time.strftime("%Y-%m-%d %H:%M:%S"),
            grouping_score,
            category_accuracy
        ])

    print(f"Results saved to {path}")

# -------------------------------------------------------------------------
# Main Execution
# -------------------------------------------------------------------------
def run_app():
    # 1) Cat paragraph flow
    cat_m, cat_acc = cat_flow()
    plot_metrics(cat_m)
    transcription = transcribe("data/cat_reading.wav")
    save_all(cat_m, cat_acc, transcription)

    # 2) Ram paragraph reading
    ram_para = ("Ram was going shopping and his mother told him to get "
                "bananas, oranges, carrots and cabbage, and tea and coffee.")
    speak("Now read the Ram paragraph aloud and click Done when finished.")
    ram_path, ram_dur = record_audio(ram_para, "ram_reading.wav")
    ram_metrics = analyze_speech(ram_path)

    # 3) Grouping challenge and category naming
    grouping_score, category_accuracy = grouping_test()

    # 4) Save Ram results
    save_all_ram(grouping_score, category_accuracy)

    # 5) Build data_dict for master CSV
    # Calculate categorisation percentage (pairs correct out of 3)
    categorisation_pct = (grouping_score / 3.0) * 100

    data_dict = {
        "Paragraph Analysis-PitchMean(Hz)":        round(cat_m["pitch_mean"], 2),
        "Paragraph Analysis-PitchStd(Hz)":         round(cat_m["pitch_std"], 2),
        "Paragraph Analysis-Duration(sec)":        round(cat_m["duration"], 2),
        "Paragraph Analysis-WordCount":            cat_m["word_count"],
        "Paragraph Analysis-SpeechRate(WPM)":      round(cat_m["speech_rate"], 2),
        "Paragraph Analysis-PauseCount":           cat_m["pauses"],
        "Paragraph Analysis-ComprehensionAcc(%)":   round(cat_acc, 2),
        "Paragraph Analysis-GroupingScore":        grouping_score,
        "Paragraph Analysis-CategoryAcc(%)":       round(category_accuracy, 2),
        "Paragraph Analysis-Transcription":        transcription,
        "Paragraph Analysis-Grouping Score":       grouping_score,           # duplicate field
        "Paragraph Analysis-Categorisation of pairs (%)": round(categorisation_pct, 2)
    }

    # 6) Clean up and return
    return data_dict

# -------------------------------------------------------------------------
# Entry Point: Run FTP and extract data
# -------------------------------------------------------------------------
if __name__ == "__main__":
    try:
        result = run_app()
        print("run_app returned data_dict:", result)
    except SystemExit:
        print("Application exited.")
    except Exception as e:
        print(f"Unhandled error: {e}")

