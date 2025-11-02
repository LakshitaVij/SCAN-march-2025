import os
from PIL import Image
import numpy as np
from collections import deque

import pygame
import cv2
import random
import time
import matplotlib.pyplot as plt
from pygame.locals import *

pygame.init()

# ==============================================================================
# 1. Image Preprocessing: Remove white background from images using flood fill
# ==============================================================================

def remove_white_background(image_path):
    """
    Removes the white background (and near white pixels) from an image using
    a flood fill from the edges. Overwrites the file with a PNG that supports
    transparency.
    """
    img = Image.open(image_path)
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    
    img_array = np.array(img)
    height, width, _ = img_array.shape
    mask = np.zeros((height, width), dtype=bool)
    
    # Define a tolerance for white (adjust if needed)
    def is_white(pixel):
        return pixel[0] > 240 and pixel[1] > 240 and pixel[2] > 240
    
    queue = deque()
    
    # Flood fill from the edges: top, bottom, left, right.
    for x in range(width):
        if is_white(img_array[0, x]):
            queue.append((0, x))
            mask[0, x] = True
        if is_white(img_array[height - 1, x]):
            queue.append((height - 1, x))
            mask[height - 1, x] = True
    for y in range(height):
        if is_white(img_array[y, 0]):
            queue.append((y, 0))
            mask[y, 0] = True
        if is_white(img_array[y, width - 1]):
            queue.append((y, width - 1))
            mask[y, width - 1] = True
    
    directions = [(-1, 0), (0, 1), (1, 0), (0, -1)]
    while queue:
        y, x = queue.popleft()
        for dy, dx in directions:
            ny, nx = y + dy, x + dx
            if 0 <= ny < height and 0 <= nx < width and not mask[ny, nx]:
                if is_white(img_array[ny, nx]):
                    mask[ny, nx] = True
                    queue.append((ny, nx))
    
    result_array = img_array.copy()
    result_array[mask, 3] = 0  # Make background pixels transparent
    result_img = Image.fromarray(result_array)
    result_img.save(image_path)
    print(f"Processed (white removed): {image_path}")

def preprocess_image(image_path):
    """
    If the image is JPEG, convert it to PNG (for transparency support).
    Then, remove its white background.
    Returns the final (PNG) path.
    """
    ext = os.path.splitext(image_path)[1].lower()
    if ext in ['.jpg', '.jpeg']:
        img = Image.open(image_path).convert('RGBA')
        png_path = os.path.splitext(image_path)[0] + '.png'
        img.save(png_path)
        os.remove(image_path)
        image_path = png_path
        print(f"Converted to PNG: {png_path}")
    
    remove_white_background(image_path)
    return image_path

def preprocess_all_images(image_sets):
    """
    Iterates over all image paths in image_sets (under the key "fragmented_images")
    and preprocesses each image (removes white background, converts to PNG).
    """
    for image_set in image_sets:
        for i, img_path in enumerate(image_set["fragmented_images"]):
            final_path = preprocess_image(img_path)
            # Update the image path in the image_set in case it changed (e.g., JPG -> PNG)
            image_set["fragmented_images"][i] = final_path

# ==============================================================================
# 2. Pygame Setup: Full Screen, Wooden Background, Coordinates for Image/Video
# ==============================================================================

# Get full screen dimensions
infoObject = pygame.display.Info()
SCREEN_WIDTH, SCREEN_HEIGHT = infoObject.current_w, infoObject.current_h

# Colors and Constants
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
BLUE = (100, 149, 237)
TIMER_LIMIT = 30  # seconds
FONT = pygame.font.Font(None, 36)

# Bounding box for puzzle image and video
IMAGE_SIZE = (500, 400)         # (width, height)
IMAGE_POSITION = (50, 100)      # Top-left corner
OPTIONS_START_X = 800
OPTIONS_START_Y = 300
OPTION_HEIGHT = 50
OPTION_WIDTH = 250

# Create full-screen window
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Fragmented Picture Test")

# Load and scale wooden background image
try:
    background = pygame.image.load("image.png")
    background = pygame.transform.scale(background, (SCREEN_WIDTH, SCREEN_HEIGHT))
except pygame.error:
    print("Error loading background image. Using plain white instead.")
    background = None

# ==============================================================================
# 3. Game Data: Image Sets & Metrics
# ==============================================================================

image_sets = [
    {
        "fragmented_images": ["Apple_abstract_1.png", "Apple_abstract_2.png", "Apple_abstract_3.png", "Apple_abstract_4.png"],
        "transition_videos": ["Apple_Transition-1.mp4", "Apple_Transition-2.mp4", "Apple_Transition-3.mp4"],
        "options": ["Tomato", "Apple", "Ball", "Balloon", "Moon", "Stone"],
        "correct_answer": "Apple"
    },
    {
        "fragmented_images": ["Book_abstract_1.png", "Book_abstract_2.png", "Book_abstract_3.png", "Book_abstract_4.png"],
        "transition_videos": ["Book_Transition-1.mp4", "Book_Transition-2.mp4", "Book_Transition-3.mp4"],
        "options": ["forehead", "Book", "stairs", "mountain", "lake", "shirt"],
        "correct_answer": "Book"
    },
    {
        "fragmented_images": ["Phone_abstract-1.png", "Phone_abstract-2.png", "Phone_abstract-3.png", "Phone_abstract-4.png"],
        "transition_videos": ["Phone_Transition-1.mp4", "Phone_Transition-2.mp4", "Phone_Transition-3.mp4"],
        "options": ["Robot", "Calculator", "Building", "Telephone", "Vacuum Cleaner", "Television"],
        "correct_answer": "Telephone"
    },
    {
        "fragmented_images": ["Train_abstract_1.png", "Train_abstract_2.png", "Train_abstract_3.png", "Train_abstract_4.png"],
        "transition_videos": ["Train_Transition-1.mp4", "Train_Transition-2.mp4", "Train_Transition-3.mp4"],
        "options": ["Boat", "Train", "Bus", "Car", "Helicopter", "Camera"],
        "correct_answer": "Train"
    },
    {
        "fragmented_images": ["Monkey_abstract-1.png", "Monkey_abstract-2.png", "Monkey_abstract-3.png", "Monkey_abstract-4.png"],
        "transition_videos": ["Monkey_Transition-1.mp4", "Monkey_Transition-2.mp4", "Monkey_Transition-3.mp4"],
        "options": ["Monkey", "Eagle", "Frog", "Panda", "Bear", "Tree"],
        "correct_answer": "Monkey"
    }
]

# Metrics dictionaries
accuracy = {}
reaction_times = {}
errors = {}
confidence_ratings = {}
recognition_stages = {}

for i in range(len(image_sets)):
    accuracy[i] = []
    reaction_times[i] = []
    errors[i] = {"Random": 0, "Semantic": 0}
    confidence_ratings[i] = []
    recognition_stages[i] = []

# ==============================================================================
# 4. Image & Video Handling Functions
# ==============================================================================

def load_and_resize_image(path):
    """
    Loads the preprocessed image from disk and resizes it to fit within
    IMAGE_SIZE while preserving aspect ratio.
    """
    try:
        img = pygame.image.load(path).convert_alpha()
        img_rect = img.get_rect()
        img_ratio = img_rect.width / img_rect.height
        target_ratio = IMAGE_SIZE[0] / IMAGE_SIZE[1]
        if img_ratio > target_ratio:
            new_width = IMAGE_SIZE[0]
            new_height = int(new_width / img_ratio)
        else:
            new_height = IMAGE_SIZE[1]
            new_width = int(new_height * img_ratio)
        img = pygame.transform.scale(img, (new_width, new_height))
        return img
    except pygame.error:
        print(f"Error loading image: {path}")
        return None

def play_video(video_path):
    """
    Plays the transition video and displays each frame in the same bounding box
    as the puzzle image (centered in IMAGE_POSITION/IMAGE_SIZE).
    """
    cap = cv2.VideoCapture(video_path)
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        # Resize frame to fit into IMAGE_SIZE while preserving aspect ratio
        frame_height, frame_width = frame.shape[:2]
        frame_ratio = frame_width / frame_height
        target_ratio = IMAGE_SIZE[0] / IMAGE_SIZE[1]
        if frame_ratio > target_ratio:
            new_width = IMAGE_SIZE[0]
            new_height = int(new_width / frame_ratio)
        else:
            new_height = IMAGE_SIZE[1]
            new_width = int(new_height * frame_ratio)
        frame = cv2.resize(frame, (new_width, new_height))
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame = np.rot90(frame)
        frame_surface = pygame.surfarray.make_surface(frame)
        
        if background:
            screen.blit(background, (0, 0))
        else:
            screen.fill(WHITE)
        
        x_pos = IMAGE_POSITION[0] + (IMAGE_SIZE[0] - new_width) // 2
        y_pos = IMAGE_POSITION[1] + (IMAGE_SIZE[1] - new_height) // 2
        screen.blit(frame_surface, (x_pos, y_pos))
        
        pygame.display.update()
        pygame.time.delay(33)
    cap.release()

def classify_error(selected_option, correct_answer, all_options):
    semantic_relationships = {
        "Apple": ["Tomato", "Ball", "Balloon"],
        "Book": ["stairs", "mountain", "lake"],
        "Telephone": ["Robot", "Calculator", "Building"],
        "Train": ["Boat", "Bus", "Car"],
        "Monkey": ["Eagle", "Frog", "Panda"],
    }
    if correct_answer in semantic_relationships:
        if selected_option in semantic_relationships[correct_answer]:
            return "Semantic"
    return "Random"

# ==============================================================================
# 5. Main Game Functions
# ==============================================================================

def display_question():
    global accuracy, reaction_times, errors, confidence_ratings, recognition_stages
    try:
        print("Starting game with", len(image_sets), "image sets")
        for set_index, image_set in enumerate(image_sets):
            print(f"\nStarting Image Set {set_index + 1}")
            question_index = 0
            level_complete = False
            level_start_time = time.time()
            
            while question_index < len(image_set["fragmented_images"]) and not level_complete:
                print(f"  Loading image {question_index + 1}: {image_set['fragmented_images'][question_index]}")
                image = load_and_resize_image(image_set["fragmented_images"][question_index])
                if image is None:
                    question_index += 1
                    continue
                
                shuffled_options = random.sample(image_set["options"], len(image_set["options"]))
                
                running = True
                while running:
                    if background:
                        screen.blit(background, (0, 0))
                    else:
                        screen.fill(WHITE)
                    
                    elapsed_time = time.time() - level_start_time
                    remaining_time = max(0, TIMER_LIMIT - elapsed_time)
                    
                    level_text = FONT.render(f"Image Set {set_index + 1} of {len(image_sets)}", True, BLUE)
                    screen.blit(level_text, (50, 20))
                    
                    stage_text = FONT.render(f"Stage {question_index + 1}/4", True, BLUE)
                    screen.blit(stage_text, (300, 20))
                    
                    pygame.draw.rect(screen, GRAY, (*IMAGE_POSITION, *IMAGE_SIZE), 2)
                    
                    img_rect = image.get_rect()
                    x_pos = IMAGE_POSITION[0] + (IMAGE_SIZE[0] - img_rect.width) // 2
                    y_pos = IMAGE_POSITION[1] + (IMAGE_SIZE[1] - img_rect.height) // 2
                    screen.blit(image, (x_pos, y_pos))
                    
                    timer_text = FONT.render(f"Time Left: {remaining_time:.1f}s", True, BLUE)
                    screen.blit(timer_text, (SCREEN_WIDTH - 200, 20))
                    
                    y_opt = OPTIONS_START_Y
                    for option in shuffled_options:
                        button_rect = pygame.Rect(OPTIONS_START_X, y_opt, OPTION_WIDTH, OPTION_HEIGHT)
                        pygame.draw.rect(screen, GRAY, button_rect, border_radius=15)
                        button_text = FONT.render(option, True, BLACK)
                        text_rect = button_text.get_rect(center=button_rect.center)
                        screen.blit(button_text, text_rect)
                        y_opt += OPTION_HEIGHT + 10
                    
                    pygame.display.update()
                    
                    for event in pygame.event.get():
                        if event.type == QUIT:
                            raise SystemExit
                        elif event.type == KEYDOWN and event.key == K_ESCAPE:
                            pygame.quit()
                            raise SystemExit
                        elif event.type == MOUSEBUTTONDOWN:
                            x, y = event.pos
                            if OPTIONS_START_X <= x <= OPTIONS_START_X + OPTION_WIDTH:
                                option_index = (y - OPTIONS_START_Y) // (OPTION_HEIGHT + 10)
                                if 0 <= option_index < len(shuffled_options):
                                    selected_option = shuffled_options[option_index]
                                    response_time = elapsed_time
                                    reaction_times[set_index].append(response_time)
                                    confidence = max(1, 5 - (response_time / TIMER_LIMIT) * 4)
                                    confidence_ratings[set_index].append(confidence)
                                    recognition_stages[set_index].append(question_index + 1)
                                    print(f"  Selected: {selected_option}, Correct: {image_set['correct_answer']}")
                                    
                                    if selected_option == image_set["correct_answer"]:
                                        stage_accuracy = (4 - question_index) * 25
                                        accuracy[set_index].append(stage_accuracy)
                                        print(f"  Correct! Accuracy: {stage_accuracy}%")
                                        show_success_message(stage_accuracy, response_time, confidence)
                                        level_complete = True
                                        running = False
                                    else:
                                        error_type = classify_error(selected_option, image_set["correct_answer"], image_set["options"])
                                        errors[set_index][error_type] += 1
                                        print(f"  Wrong! Error type: {error_type}")
                                        question_index += 1
                                        if question_index < len(image_set["fragmented_images"]):
                                            vid_idx = min(question_index - 1, len(image_set["transition_videos"]) - 1)
                                            play_video(image_set["transition_videos"][vid_idx])
                                        running = False
                    
                    if elapsed_time >= TIMER_LIMIT:
                        print("  Time's up!")
                        question_index += 1
                        running = False
            
            print(f"Completed Image Set {set_index + 1}")
            if set_index < len(image_sets) - 1:
                if background:
                    screen.blit(background, (0, 0))
                else:
                    screen.fill(WHITE)
                next_set_text = FONT.render(f"Preparing Image Set {set_index + 2}", True, BLUE)
                text_rect = next_set_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
                screen.blit(next_set_text, text_rect)
                pygame.display.update()
                pygame.time.delay(1500)
        print("\nGame completed!")
        
    except Exception as e:
        print(f"Game ended with error: {str(e)}")
    finally:
        print("\nShowing results...")
        show_results()
        pygame.quit()

def show_success_message(accuracy_val, reaction_time, confidence):
    if background:
        screen.blit(background, (0, 0))
    else:
        screen.fill(WHITE)
    messages = [
        "Correct! Well done!",
        f"Accuracy: {accuracy_val}%",
        f"Reaction Time: {reaction_time:.2f}s",
        f"Confidence Rating: {confidence:.1f}/5"
    ]
    y_pos = SCREEN_HEIGHT // 3
    for message in messages:
        text = FONT.render(message, True, BLACK)
        text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, y_pos))
        screen.blit(text, text_rect)
        y_pos += 50
    pygame.display.update()
    pygame.time.delay(1500)

def show_results():
    plt.style.use('ggplot')
    fig = plt.figure(figsize=(15, 10))
    gs = plt.GridSpec(2, 3, figure=fig)
    stage_colors = ['blue', 'red', 'green', 'purple', 'orange']
    stage_labels = [f'Set {i+1}' for i in range(len(image_sets))]
    
    ax1 = fig.add_subplot(gs[0, 0])
    for set_idx in range(len(image_sets)):
        if accuracy[set_idx]:
            stages = range(1, len(accuracy[set_idx]) + 1)
            ax1.plot(stages, accuracy[set_idx], marker='o',
                     color=stage_colors[set_idx], linestyle='-',
                     label=stage_labels[set_idx])
    ax1.legend()
    ax1.set_xlabel('Trial Number')
    ax1.set_ylabel('Accuracy (%)')
    ax1.set_title('Recognition Accuracy by Set')
    ax1.set_ylim(0, 100)
    
    ax2 = fig.add_subplot(gs[0, 1])
    box_data = [reaction_times[set_idx] for set_idx in reaction_times if reaction_times[set_idx]]
    if box_data:
        ax2.boxplot(box_data, labels=[f'Set {i+1}' for i in range(len(box_data))])
    ax2.set_ylabel('Reaction Time (Seconds)')
    ax2.set_title('Reaction Time Distribution')
    ax2.grid(True)
    
    ax3 = fig.add_subplot(gs[0, 2])
    for set_idx in confidence_ratings:
        if confidence_ratings[set_idx] and reaction_times[set_idx]:
            ax3.scatter(reaction_times[set_idx],
                        confidence_ratings[set_idx],
                        color=stage_colors[set_idx],
                        label=stage_labels[set_idx],
                        alpha=0.6)
            if len(reaction_times[set_idx]) > 1:
                z = np.polyfit(reaction_times[set_idx], confidence_ratings[set_idx], 1)
                p = np.poly1d(z)
                x_trend = np.linspace(min(reaction_times[set_idx]),
                                      max(reaction_times[set_idx]),
                                      100)
                ax3.plot(x_trend, p(x_trend),
                         color=stage_colors[set_idx],
                         linestyle='--',
                         alpha=0.8)
    ax3.legend()
    ax3.set_xlabel('Reaction Time (seconds)')
    ax3.set_ylabel('Confidence Rating')
    ax3.set_title('Confidence vs Reaction Time')
    ax3.grid(True)
    
    ax4 = fig.add_subplot(gs[1, 0:2])
    x = np.arange(len(stage_labels))
    width = 0.35
    random_errors = [errors[set_idx]["Random"] for set_idx in errors]
    semantic_errors = [errors[set_idx]["Semantic"] for set_idx in errors]
    ax4.bar(x - width/2, random_errors, width, label='Random Errors', color='lightcoral')
    ax4.bar(x + width/2, semantic_errors, width, label='Semantic Errors', color='orange')
    ax4.set_ylabel('Number of Errors')
    ax4.set_title('Error Types by Set')
    ax4.set_xticks(x)
    ax4.set_xticklabels(stage_labels)
    ax4.legend()
    ax4.grid(True, axis='y')
    
    ax5 = fig.add_subplot(gs[1, 2])
    for set_idx in range(len(image_sets)):
        if recognition_stages[set_idx]:
            trials = range(1, len(recognition_stages[set_idx]) + 1)
            ax5.plot(trials, recognition_stages[set_idx], marker='o',
                     color=stage_colors[set_idx], linestyle='--',
                     label=stage_labels[set_idx])
    ax5.legend()
    ax5.set_xlabel('Trial Number')
    ax5.set_ylabel('Recognition Stage')
    ax5.set_title('Recognition Stage Progression')
    ax5.grid(True)
    
    plt.tight_layout()
    plt.show()

def main():
    # Preprocess all images first to remove white backgrounds
    print("Preprocessing images to remove white backgrounds...")
    preprocess_all_images(image_sets)
    print("Preprocessing complete. Starting game...\n")
    display_question()

main()