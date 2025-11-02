import cv2
import mediapipe as mp
import csv
import os
import time
import numpy as np
import pygame
import sys

WINDOW_WIDTH, WINDOW_HEIGHT = 1280, 720
ROUND_DURATION = 30
csv_file = "romberg_test_coordinates.csv"
CHANGE_THRESHOLD = 0.02

def rombergtest():
    def play_romberg_intro():
        video_path = "assets/romberg.mp4"
        audio_path = "romberg.mp3"
        pygame.init()
        pygame.mixer.init()
        screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Romberg Instruction")

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print("Error opening intro video.")
            return

        try:
            pygame.mixer.music.load(audio_path)
            pygame.mixer.music.play()
        except Exception as e:
            print(f"Audio error: {e}")

        clock = pygame.time.Clock()
        margin = 30
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.resize(frame, (WINDOW_WIDTH - 2 * margin, WINDOW_HEIGHT - 2 * margin))
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            surface = pygame.surfarray.make_surface(np.rot90(frame))
            screen.fill((0, 0, 0))
            screen.blit(surface, (margin, margin))
            pygame.display.update()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    cap.release()
                    pygame.quit()
                    sys.exit()
            clock.tick(30)

        cap.release()
        while pygame.mixer.music.get_busy():
            pygame.time.wait(100)
        pygame.quit()

    def show_message(win, message, sub_message="Press SPACE to start"):
        img = np.zeros((480, 640, 3), dtype=np.uint8)
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(img, message, (30, 200), font, 0.6, (0,255,0), 2, cv2.LINE_AA)
        cv2.putText(img, sub_message, (30, 250), font, 0.5, (0,255,0), 2, cv2.LINE_AA)
        cv2.imshow(win, img)
        while True:
            if cv2.waitKey(1) == 32:  # SPACE
                break

    def calculate_percentage_change(old, new):
        if old == 0:
            return float('inf')
        return abs(new - old) / abs(old)

    # CSV Header setup
    header = [
        "Timestamp",
        "Left Ear Coord", "Right Ear Coord",
        "Left Shoulder Coord", "Right Shoulder Coord",
        "Left Hip Coord", "Right Hip Coord",
        "Left Knee Coord", "Right Knee Coord",
        "Left Ear Coord Change", "Right Ear Coord Change",
        "Left Shoulder Coord Change", "Right Shoulder Coord Change",
        "Left Hip Coord Change", "Right Hip Coord Change",
        "Left Knee Coord Change", "Right Knee Coord Change"
    ]
    if os.path.exists(csv_file):
        os.remove(csv_file)
    with open(csv_file, 'w', newline='') as f:
        csv.writer(f).writerow(header)

    # Intro video
    play_romberg_intro()

    cap = cv2.VideoCapture(0)
    mp_pose = mp.solutions.pose
    pose = mp_pose.Pose()
    previous_coords = {k: None for k in [
        "Left Ear", "Right Ear",
        "Left Shoulder", "Right Shoulder",
        "Left Hip", "Right Hip",
        "Left Knee", "Right Knee"
    ]}
    unstable_count = 0

    show_message("Romberg Test", "Stand straight with your arms crossed and eyes closed")
    start_time = time.time()

    while time.time() - start_time < ROUND_DURATION:
        ret, frame = cap.read()
        if not ret:
            break
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = pose.process(rgb)

        coords = {}
        if results.pose_landmarks:
            lm = results.pose_landmarks.landmark
            key_list = [
                ("Left Ear", mp_pose.PoseLandmark.LEFT_EAR),
                ("Right Ear", mp_pose.PoseLandmark.RIGHT_EAR),
                ("Left Shoulder", mp_pose.PoseLandmark.LEFT_SHOULDER),
                ("Right Shoulder", mp_pose.PoseLandmark.RIGHT_SHOULDER),
                ("Left Hip", mp_pose.PoseLandmark.LEFT_HIP),
                ("Right Hip", mp_pose.PoseLandmark.RIGHT_HIP),
                ("Left Knee", mp_pose.PoseLandmark.LEFT_KNEE),
                ("Right Knee", mp_pose.PoseLandmark.RIGHT_KNEE)
            ]
            h, w, _ = frame.shape
            for name, lid in key_list:
                pt = lm[lid]
                if pt.visibility > 0.5:
                    x, y = round(pt.x, 2), round(pt.y, 2)
                    coords[name] = (x, y)
                    cx, cy = int(x * w), int(y * h)
                    cv2.circle(frame, (cx, cy), 5, (0, 255, 0), -1)
                else:
                    coords[name] = "not in picture"

            ts = time.strftime('%Y-%m-%d %H:%M:%S')
            row = [ts]
            changes = []
            for name, _ in key_list:
                val = coords[name]
                if val == "not in picture":
                    row.append(val)
                    changes.append(val)
                else:
                    row.append(f"({val[0]:.2f}, {val[1]:.2f})")
                    prev = previous_coords[name]
                    if prev is None:
                        changes.append("no previous data")
                    else:
                        cx = calculate_percentage_change(prev[0], val[0])
                        cy = calculate_percentage_change(prev[1], val[1])
                        if cx > CHANGE_THRESHOLD or cy > CHANGE_THRESHOLD:
                            if cx > CHANGE_THRESHOLD:
                                changes.append(f"{name} x-change >2%")
                            if cy > CHANGE_THRESHOLD:
                                changes.append(f"{name} y-change >2%")
                            unstable_count += 1
                        else:
                            changes.append("change <2%")
                    previous_coords[name] = val
            row.extend(changes)

            with open(csv_file, 'a', newline='') as f:
                csv.writer(f).writerow(row)

        cv2.putText(frame, "Romberg Test", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
        cv2.imshow("Romberg Test", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    pygame.mixer.init()
    try:
        pygame.mixer.music.load("assets/rombergstop.mp3")
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.wait(100)
    except Exception as e:
        print(f"End audio failed: {e}")

    print(f"✅ Unstable count: {unstable_count}")
    print(f"✅ Coordinates saved to {csv_file}")

    return {
        "Romberg-# of times they are unstable": unstable_count
    }

# Optional direct run
if __name__ == "__main__":
    print(rombergtest())
