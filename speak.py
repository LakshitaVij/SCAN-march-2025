from gtts import gTTS

# --- Your instruction text ---
instruction = "Please draw a spiral in this way. There will be two rounds, and the first one is a practise"

# --- Convert to speech ---
tts = gTTS(text=instruction, lang='en')

# --- Save as MP3 ---
tts.save("spiral.mp3")

print("✅ MP3")
