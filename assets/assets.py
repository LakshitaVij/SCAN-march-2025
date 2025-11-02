import os
import wave
import struct
import math
import pygame
import random

def generate_assets():
    pygame.init()  # Initialize Pygame
    pygame.font.init()  # Initialize Pygame font module

    assets_dir = os.path.join(os.path.dirname(__file__), 'assets')
    os.makedirs(assets_dir, exist_ok=True)

    # Generate background music similar to prologue
    music_file = os.path.join(assets_dir, 'chapter1_music.wav')
    if not os.path.exists(music_file):
        sample_rate = 44100
        duration = 5
        freq = 440.0
        amplitude = 16000
        with wave.open(music_file, 'w') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            for i in range(int(sample_rate * duration)):
                value = int(amplitude * math.sin(2 * math.pi * freq * i / sample_rate))
                wf.writeframes(struct.pack('h', value))

    # Generate background similar to prologue
    background_path = os.path.join(assets_dir, 'background.png')
    if not os.path.exists(background_path):
        surface = pygame.Surface((1280, 720))
        for y in range(720):
            color = (135 - y // 10, 206 - y // 6, 250 - y // 3)
            pygame.draw.line(surface, color, (0, y), (1280, y))

        sun_center = (200, 100)
        for radius in range(60, 100, 5):
            pygame.draw.circle(surface, (255, 223, 0), sun_center, radius)

        for _ in range(6):
            x, y = random.randint(200, 1000), random.randint(50, 200)
            pygame.draw.circle(surface, (255, 255, 255), (x, y), 50)
            pygame.draw.circle(surface, (200, 200, 200), (x+15, y+10), 45)
            pygame.draw.circle(surface, (255, 255, 255), (x + 30, y - 10), 40)
            pygame.draw.circle(surface, (220, 220, 220), (x - 10, y + 20), 35)

        pygame.image.save(surface, background_path)

    # Generate boatman image similar to prologue
    boatman_path = os.path.join(assets_dir, 'boatman.png')
    if not os.path.exists(boatman_path):
        surface = pygame.Surface((200, 400))
        surface.fill((173, 216, 230))
        pygame.draw.circle(surface, (255, 228, 196), (100, 60), 40)
        pygame.draw.rect(surface, (0, 0, 139), (85, 100, 30, 100))
        pygame.draw.polygon(surface, (139, 69, 19), [(100, 20), (80, 60), (120, 60)])
        pygame.image.save(surface, boatman_path)

    # Generate scroll image
    scroll_path = os.path.join(assets_dir, 'scroll.png')
    if not os.path.exists(scroll_path):
        surface = pygame.Surface((160, 60))
        surface.fill((255, 215, 0))
        font = pygame.font.Font(None, 40)
        text_surface = font.render("Scroll", True, (0, 0, 0))
        surface.blit(text_surface, (50, 10))
        pygame.image.save(surface, scroll_path)

    print("Assets generated successfully.")

generate_assets()