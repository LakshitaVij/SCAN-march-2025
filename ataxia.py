import cv2
import mediapipe as mp
import numpy as np
import time
import pygame
import sys

WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800

def ataxia():
    def wait_for_music():
        clock = pygame.time.Clock()
        while pygame.mixer.music.get_busy():
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
            clock.tick(30)

    def fade_out(image, screen, duration=500, steps=30):
        delay = duration // steps
        for alpha in np.linspace(0, 255, steps):
            overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
            overlay.fill((0, 0, 0))
            overlay.set_alpha(int(alpha))
            screen.blit(image, (0, 0))
            screen.blit(overlay, (0, 0))
            pygame.display.update()
            pygame.time.delay(delay)

    def cvimage_to_pygame(cv_image):
        rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
        transposed = np.transpose(rgb_image, (1, 0, 2))
        return pygame.surfarray.make_surface(transposed)

    def play_intro_video(screen):
        video_path = "assets/ataxia.mp4"
        audio_path = "ataxia.mp3"
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print("❌ Error loading video.")
            return

        try:
            pygame.mixer.music.load(audio_path)
        except Exception as e:
            print(f"❌ Error loading audio: {e}")
            pygame.quit()
            sys.exit(1)

        pygame.mixer.music.play()
        clock = pygame.time.Clock()
        margin = 20
        avail_width = WINDOW_WIDTH - 2 * margin
        avail_height = WINDOW_HEIGHT - 2 * margin

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame_h, frame_w = frame.shape[:2]
            scale = min(avail_width / frame_w, avail_height / frame_h)
            new_w = int(frame_w * scale)
            new_h = int(frame_h * scale)
            frame_resized = cv2.resize(frame, (new_w, new_h))

            video_surface = cvimage_to_pygame(frame_resized)

            screen.fill((0, 0, 0))
            pos_x = margin + (avail_width - new_w) // 2
            pos_y = margin + (avail_height - new_h) // 2
            screen.blit(video_surface, (pos_x, pos_y))
            pygame.display.update()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    cap.release()
                    pygame.quit()
                    sys.exit()

            clock.tick(30)

        cap.release()
        wait_for_music()
        last_frame = screen.copy()
        fade_out(last_frame, screen, duration=500, steps=30)

    def show_message(win, messages, sub_message="Press SPACE to start"):
        img = np.zeros((480, 640, 3), dtype=np.uint8)
        font = cv2.FONT_HERSHEY_SIMPLEX
        if isinstance(messages, str):
            lines = [messages]
        else:
            lines = messages
        y = 180
        for line in lines:
            cv2.putText(img, line, (30, y), font, 0.7, (0,255,0), 2, cv2.LINE_AA)
            y += 40
        cv2.putText(img, sub_message, (30, y+20), font, 0.6, (0,255,0), 2, cv2.LINE_AA)
        cv2.imshow(win, img)
        while True:
            if cv2.waitKey(1) == 32:  # SPACE
                break

    def euclidean_dist(a, b):
        return np.linalg.norm(np.array(a) - np.array(b))

    # --- Setup ---
    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Ataxia Intro")
    play_intro_video(screen)
    pygame.quit()

    show_message(
        "Ataxia Finger-Nose Test",
        ["Till instructed to stop,", "take your finger to your nose"]
    )

    mp_hands   = mp.solutions.hands
    mp_face    = mp.solutions.face_mesh
    mp_drawing = mp.solutions.drawing_utils

    hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7, min_tracking_confidence=0.7)
    face_mesh = mp_face.FaceMesh(max_num_faces=1, min_detection_confidence=0.7, min_tracking_confidence=0.7)
    cap = cv2.VideoCapture(0)
    all_distances = []

    # --- One round (30 sec) ---
    start = time.time()
    while time.time() - start < 30:
        ret, frame = cap.read()
        if not ret:
            break
        frame = cv2.flip(frame, 1)
        rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        nose = None
        fr = face_mesh.process(rgb)
        if fr.multi_face_landmarks:
            lm = fr.multi_face_landmarks[0].landmark[1]
            h,w,_ = frame.shape
            nose = (int(lm.x*w), int(lm.y*h))
            cv2.circle(frame, nose, 6, (0,0,255), -1)

        finger = None
        hr = hands.process(rgb)
        if hr.multi_hand_landmarks:
            hm = hr.multi_hand_landmarks[0].landmark[8]
            h,w,_ = frame.shape
            finger = (int(hm.x*w), int(hm.y*h))
            mp_drawing.draw_landmarks(frame, hr.multi_hand_landmarks[0], mp_hands.HAND_CONNECTIONS)
            cv2.circle(frame, finger, 6, (255,0,0), -1)

        if nose and finger:
            d = euclidean_dist(nose, finger)
            all_distances.append(d)
            cv2.putText(frame, f"{d:.1f}px", (30,50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

        cv2.putText(frame, "Round 1", (500,50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,0), 2)
        cv2.imshow("Ataxia Finger-Nose Test", frame)
        if cv2.waitKey(1) & 0xFF == 27:
            break

    # --- Final summary ---
    cap.release()
    cv2.destroyAllWindows()

    if all_distances:
        arr = np.array(all_distances)
        mn, mu, sd = arr.min(), arr.mean(), arr.std()
        print(f"Min: {mn:.2f} px, Mean: {mu:.2f} px, Std: {sd:.2f} px")

        result = np.zeros((480,640,3), dtype=np.uint8)
        f = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(result, "Test Results:", (30,140), f, 0.8, (0,255,0), 2)
        cv2.putText(result, f"Min:   {mn:.2f} px", (30,200), f, 0.7, (255,255,255), 2)
        cv2.putText(result, f"Mean:  {mu:.2f} px", (30,250), f, 0.7, (255,255,255), 2)
        cv2.putText(result, f"Shaking: {sd:.2f} px", (30,300), f, 0.7, (255,255,255), 2)
        cv2.putText(result, "Press ESC to exit", (30,360), f, 0.6, (0,255,255), 1)

        cv2.imshow("Ataxia Test Summary", result)
        while cv2.waitKey(1) & 0xFF != 27:
            pass
        cv2.destroyAllWindows()

        return {
            "Ataxia-min distance":   f"{mn:.2f}",
            "Ataxia-mean distance":  f"{mu:.2f}",
            "Ataxia-shaking":        f"{sd:.2f}"
        }
    else:
        print("No distances recorded.")
        return {}

# Run this directly for testing
if __name__ == "__main__":
    print(ataxia())
