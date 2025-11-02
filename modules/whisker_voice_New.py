import os
import time
from gtts import gTTS
from googletrans import Translator
import keyboard
import pygame

def list_voices():
    # Legacy function; not needed for gTTS but kept for consistency
    pass

def whiskers_voice(text, language_choice):
    translator = Translator()

    # Choose language and corresponding folder based on user selection
    if language_choice == '1':
        lang = 'en'
        folder = 'english_voice'
        translated_text = text  # No translation needed for English
    elif language_choice == '2':
        lang = 'hi'  # Hindi language code
        folder = 'hindi_voice'
        translated_text = translator.translate(text, src='en', dest='hi').text
    else:
        print("Invalid choice. Defaulting to English.")
        lang = 'en'
        folder = 'english_voice'
        translated_text = text

    # Create the folder if it doesn't exist
    if not os.path.exists(folder):
        os.makedirs(folder)

    # Generate the speech audio file using gTTS and save it
    tts = gTTS(text=translated_text, lang=lang, slow=False)
    file_name = os.path.abspath(f"{folder}/voice_output.mp3")
    tts.save(file_name)

    # Verify the file exists and play it using pygame
    if os.path.exists(file_name):
        print(f"Playing audio from: {file_name}")
        time.sleep(0.5)  # Short delay to ensure the file is ready
        play_audio(file_name)
    else:
        print(f"Audio file was not created: {file_name}")

def play_audio(file_path):
    # Initialize the pygame mixer for playback
    pygame.mixer.init()
    try:
        pygame.mixer.music.load(file_path)
        pygame.mixer.music.play()
        # Loop until the audio playback is finished
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
    except Exception as e:
        print(f"An error occurred while playing the audio: {e}")
    finally:
        pygame.mixer.quit()

def prompt_user_for_language():
    # Attempt to play the pre-generated audio files (if available)
    try:
        play_audio("English.mp3")
    except Exception as e:
        print(f"An error occurred while trying to play the English audio: {e}")

    try:
        play_audio("Hindi.mp3")
    except Exception as e:
        print(f"An error occurred while trying to play the Hindi audio: {e}")

    print("Press 1 for English voice")
    print("Press 2 for Hindi voice")

    # Wait for the user to press '1' or '2'
    while True:
        if keyboard.is_pressed('1'):
            return '1'
        elif keyboard.is_pressed('2'):
            return '2'

# Example usage
if __name__ == "__main__":
    user_choice = prompt_user_for_language()
    text_to_speak = (
        "This is designed to understand the cognitive abilities. "
        "The frog is sitting at A. Your goal is to make frog jump in the pattern 1 to B, "
        "B to 2 and so on. Click on the stone to make frog jump. You can click on Go Back to correct your mistake. "
        "Click on Submit to finish the test. Let's start?"
    )
    whiskers_voice(text_to_speak, user_choice)
