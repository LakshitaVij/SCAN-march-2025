# audio_utils.py
import io
import pygame
from pydub import AudioSegment
import subprocess
import sys

# Init mixer once in a compatible format
pygame.mixer.init(frequency=22050, size=-16, channels=2)

def _ensure_pcm_wav(raw_bytes: bytes) -> io.BytesIO:
    audio = AudioSegment.from_file(io.BytesIO(raw_bytes))
    pcm16 = audio.set_frame_rate(22050).set_sample_width(2).set_channels(2)
    buf = io.BytesIO()
    pcm16.export(buf, format="wav")
    buf.seek(0)
    return buf

def play_file(path: str):
    with open(path, "rb") as f:
        wav_io = _ensure_pcm_wav(f.read())
    sound = pygame.mixer.Sound(wav_io)
    sound.play()

def tts_to_file(text: str, out_path: str):
    """
    Use macOS 'say' to generate a proper 16-bit PCM WAV.
    """
    if sys.platform != "darwin":
        raise RuntimeError("tts_to_file: only supported on macOS via 'say'")
    # -o writes to file, default format is LEI16 (little-endian 16-bit)
    subprocess.run([
        "say",
        "-o", out_path,
        "--data-format=LEI16@22050",
        text
    ], check=True)
    return out_path

def speak(text: str):
    """
    Generate a temp WAV via `say` and play it.
    """
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tts_to_file(text, tmp.name)
        play_file(tmp.name)
