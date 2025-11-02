import pygame
import speech_recognition as sr
from gtts import gTTS
import subprocess
import time
import os

# -------------------------------
# Constants
# -------------------------------
AUDIO_TEXTS = {
    "instructions": "When instructed, please list out as many words as you can, starting from the letter F. Press SPACE to stop.",
    "start": "Please start",
    "final": "Thank you, good job"
}
WIDTH, HEIGHT = 800, 600
WHITE, BLACK = (255, 255, 255), (0, 0, 0)

# -------------------------------
# Audio Setup
# -------------------------------
def prepare_audio():
    for label, text in AUDIO_TEXTS.items():
        if not os.path.exists(f"{label}.mp3"):
            gTTS(text=text, lang='en', slow=False).save(f"{label}.mp3")

# -------------------------------
# UI Drawing
# -------------------------------
def draw_text(screen, font, text, y_offset=0):
    screen.fill(WHITE)
    lines = text.split("\n")
    for i, line in enumerate(lines):
        rendered = font.render(line, True, BLACK)
        rect = rendered.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y_offset + i * 40))
        screen.blit(rendered, rect)
    pygame.display.update()

# -------------------------------
# Recording Logic
# -------------------------------
def capture_and_score(screen, font):
    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True

    draw_text(screen, font, "Listening... Press SPACE to stop.")
    subprocess.call(["afplay", "start.mp3"])

    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source)
        stream = source.stream
        frames = []

        start_time = time.time()
        stop = False

        while not stop:
            # Check keyboard input
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    os._exit(0)
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    stop = True
                    break

            try:
                frame = stream.read(source.CHUNK, exception_on_overflow=False)
                frames.append(frame)
            except Exception:
                break

            if time.time() - start_time > 30:  # Timeout fallback
                break

            pygame.time.delay(5)  # Allows event loop to breathe

        if not frames:
            return 0

        audio = sr.AudioData(b''.join(frames), source.SAMPLE_RATE, source.SAMPLE_WIDTH)

    draw_text(screen, font, "Processing...")
    pygame.display.update()

    try:
        transcript = recognizer.recognize_google(audio)
        words = transcript.lower().split()
        score = sum(1 for word in words if word.startswith("f"))
    except:
        score = 0

    subprocess.call(["afplay", "final.mp3"])
    return score

# -------------------------------
# Main Function
# -------------------------------
def run_phonemic_fluency():
    prepare_audio()
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Phonemic Fluency")
    font = pygame.font.SysFont('Arial', 28)

    draw_text(screen, font, AUDIO_TEXTS["instructions"])
    subprocess.call(["afplay", "instructions.mp3"])
    time.sleep(5)

    score = capture_and_score(screen, font)
    time.sleep(2)

    pygame.quit()
    return {"phonemic fluency words": score}

# -------------------------------
# Run standalone
# -------------------------------
if __name__ == "__main__":
    print(run_phonemic_fluency())
