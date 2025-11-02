import os
import time
import math
import csv
import cv2
import numpy as np
import mediapipe as mp
import pygame
import random
import matplotlib.pyplot as plt

# Initialize pygame modules safely
try:
    pygame.init()
    pygame.mixer.quit()  # Prevent audio conflicts on macOS
    pygame.font.init()
except Exception as e:
    print(f"⚠️ Pygame init error: {e}")

# Screen settings
WIDTH, HEIGHT = 1366, 768
FONT_STYLE = "fonts/Nirmala.ttf"
FONT_MEDIUM = pygame.font.Font(FONT_STYLE, 20) if os.path.exists(FONT_STYLE) else pygame.font.SysFont("Arial", 20)

def show_instruction(screen):
    try:
        instruction_text = [
            "Follow the butterfly!",
            "Try to keep your eyes on it as it moves.",
            "Press SPACE to begin when you're ready."
        ]

        screen.fill((0, 0, 0))
        y_offset = 100
        for line in instruction_text:
            rendered_text = FONT_MEDIUM.render(line, True, (255, 255, 255))
            text_rect = rendered_text.get_rect(center=(WIDTH // 2, y_offset))
            screen.blit(rendered_text, text_rect)
            y_offset += 40

        pygame.display.update()

        while True:
            for event in pygame.event.get():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    return
    except Exception as e:
        print(f"⚠️ Error showing instructions: {e}")

def run_butterfly_gaze_session(
    output_dir='data',
    threshold=30,
    print_interval=1.0,
    total_duration=30.0,
    butterfly_interval=2,
    camera_index=0,
    screen_size=(WIDTH, HEIGHT),
    bg_path='mountains.png',
    bfly_path='btfly.png'
) -> dict:

    os.makedirs(output_dir, exist_ok=True)

    face_mesh = None
    cap = None
    data_dict = {}

    try:
        screen = pygame.display.set_mode(screen_size)
        pygame.display.set_caption("Butterfly Gaze Session")
        show_instruction(screen)

        # Load images
        if not os.path.exists(bg_path) or not os.path.exists(bfly_path):
            raise FileNotFoundError(f"Image not found: {bg_path} or {bfly_path}")
        bg = pygame.image.load(bg_path)
        bg = pygame.transform.scale(bg, screen_size)
        bfly = pygame.image.load(bfly_path)
        bfly = pygame.transform.scale(bfly, (80, 80))

        # MediaPipe setup
        mp_face = mp.solutions.face_mesh
        face_mesh = mp_face.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )

        # Camera setup
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            raise RuntimeError("Camera not accessible.")
        ret, frame = cap.read()
        if not ret:
            raise RuntimeError("Failed to read initial camera frame.")

        # Internal tracking state
        clock = pygame.time.Clock()
        fix_center, fix_start = None, None
        saccade_count = 0
        period_start = overall_start = time.time()
        interval_times, interval_counts = [], []
        fixations, saccadic_velocities = [], []
        bfly_pos = (screen_size[0] // 2, screen_size[1] // 2)
        next_bfly_time = overall_start

        def get_gaze_point(frame):
            try:
                h, w, _ = frame.shape
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                res = face_mesh.process(rgb)
                if not res.multi_face_landmarks:
                    return None
                lm = res.multi_face_landmarks[0]
                pts = [lm.landmark[i] for i, _ in mp_face.FACEMESH_RIGHT_IRIS]
                x = int(np.mean([p.x for p in pts]) * w)
                y = int(np.mean([p.y for p in pts]) * h)
                return (x, y)
            except Exception as e:
                print(f"⚠️ MediaPipe error: {e}")
                return None

        # Tracking loop
        while time.time() - overall_start < total_duration:
            now = time.time()
            if now >= next_bfly_time:
                bfly_pos = (
                    random.randint(0, screen_size[0] - bfly.get_width()),
                    random.randint(0, screen_size[1] - bfly.get_height())
                )
                next_bfly_time += butterfly_interval

            screen.blit(bg, (0, 0))
            screen.blit(bfly, bfly_pos)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    raise KeyboardInterrupt("User quit early.")

            pygame.display.flip()

            ret, frame = cap.read()
            if not ret:
                continue

            gaze = get_gaze_point(frame)
            if gaze:
                if fix_center is None:
                    fix_center = gaze
                    fix_start = now
                else:
                    dx = gaze[0] - fix_center[0]
                    dy = gaze[1] - fix_center[1]
                    dist = math.hypot(dx, dy)
                    if dist > threshold:
                        fix_end = now
                        fixations.append({
                            'start': fix_start,
                            'end': fix_end,
                            'duration': fix_end - fix_start
                        })
                        if len(fixations) > 1:
                            prev = fixations[-2]
                            prev_mid = prev['start'] + prev['duration'] / 2
                            vel = dist / max(0.001, (fix_start - prev_mid))
                            saccadic_velocities.append(vel)
                        saccade_count += 1
                        fix_center, fix_start = gaze, now

            # Periodic interval capture
            if now - period_start >= print_interval:
                interval_times.append(now - overall_start)
                interval_counts.append(saccade_count)
                saccade_count = 0
                period_start = now

            clock.tick(30)

        if fix_center and fix_start:
            fixations.append({
                'start': fix_start,
                'end': time.time(),
                'duration': time.time() - fix_start
            })

    except Exception as e:
        print(f"⚠️ Butterfly session failed: {e}")

    finally:
        try:
            if cap: cap.release()
            if face_mesh: face_mesh.close()
            pygame.quit()
        except Exception as e:
            print(f"⚠️ Cleanup error: {e}")

    # Save whatever we can
    ts = int(time.time())
    try:
        if interval_times:
            with open(f"{output_dir}/sot_{ts}.csv", 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['time', 'saccades'])
                writer.writerows(zip(interval_times, interval_counts))

        if fixations:
            with open(f"{output_dir}/fixations_{ts}.csv", 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['point', 'start', 'end', 'duration', 'saccadic_velocity'])
                for i, fx in enumerate(fixations, start=1):
                    vel = saccadic_velocities[i - 2] if i > 1 and i - 2 < len(saccadic_velocities) else ''
                    writer.writerow([i, fx['start'], fx['end'], fx['duration'], vel])

        if interval_times:
            plt.figure()
            plt.plot(interval_times, interval_counts)
            plt.title("Saccades Over Time")
            plt.xlabel("Time (s)")
            plt.ylabel("Saccades per Interval")
            plt.savefig(f"{output_dir}/sot_{ts}.png")
            plt.close()

        total = len(fixations)
        avg_dur = sum(f['duration'] for f in fixations) / total if total else 0
        avg_vel = sum(saccadic_velocities) / len(saccadic_velocities) if saccadic_velocities else 0

        data_dict = {
            'eye_total_points': total,
            'avg_fixation_duration': avg_dur,
            'avg_saccadic_velocity': avg_vel
        }

        with open(f"{output_dir}/summary_{ts}.csv", 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(data_dict.keys())
            writer.writerow(data_dict.values())

        print("✅ Session summary saved.")

    except Exception as e:
        print(f"⚠️ Post-session saving failed: {e}")

    return data_dict
if __name__ == "__main__":
    run_butterfly_gaze_session()
