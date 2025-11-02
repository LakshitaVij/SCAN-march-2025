import pyttsx3

def list_voices():
    engine = pyttsx3.init()
    voices = engine.getProperty('voices')
    for index, voice in enumerate(voices):
        print(f"Voice {index}: {voice.name} - ID: {voice.id}")

def whiskers_voice(text):
    engine = pyttsx3.init()
    engine.setProperty('rate', 110)
    engine.setProperty('volume', 1.0)

    # Set the voice to a male voice (e.g., Microsoft David)
    voices = engine.getProperty('voices')
    for voice in voices:
        if 'david' in voice.name.lower():  # Specifically select Microsoft David
            engine.setProperty('voice', voice.id)
            break

    engine.say(text)
    engine.runAndWait()