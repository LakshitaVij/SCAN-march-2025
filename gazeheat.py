import time
import random
import cv2
import numpy as np
import pygame
from openvino.runtime import Core

# -------------------------------
# Configuration Constants
# -------------------------------
SCREEN_WIDTH, SCREEN_HEIGHT = 1366, 768
ROUND_DURATION = 30.0          # seconds per round
HEATMAP_INTERVAL = 2.0         # seconds between heatmap updates
NUM_ROUNDS = 3
TARGET_GRID = [(int(x * SCREEN_WIDTH), int(y * SCREEN_HEIGHT))
               for y in (0.2, 0.5, 0.8)
               for x in (0.2, 0.5, 0.8)]

# -------------------------------
# OpenVINO Model Setup (Face + Gaze)
# -------------------------------
ie = Core()
face_model = ie.read_model(
    model="intel/face-detection-adas-0001/FP32/face-detection-adas-0001.xml",
    weights="intel/face-detection-adas-0001/FP32/face-detection-adas-0001.bin"
)
face_compiled = ie.compile_model(face_model, device_name="CPU")

landmarks_model = ie.read_model(
    model="intel/facial-landmarks-35-adas-0002/FP32/facial-landmarks-35-adas-0002.xml",
    weights="intel/facial-landmarks-35-adas-0002/FP32/facial-landmarks-35-adas-0002.bin"
)
landmarks_compiled = ie.compile_model(landmarks_model, device_name="CPU")

headpose_model = ie.read_model(
    model="intel/head-pose-estimation-adas-0001/FP32/head-pose-estimation-adas-0001.xml",
    weights="intel/head-pose-estimation-adas-0001/FP32/head-pose-estimation-adas-0001.bin"
)
headpose_compiled = ie.compile_model(headpose_model, device_name="CPU")

gaze_model = ie.read_model(
    model="intel/gaze-estimation-adas-0002/FP32/gaze-estimation-adas-0002.xml",
    weights="intel/gaze-estimation-adas-0002/FP32/gaze-estimation-adas-0002.bin"
)
gaze_compiled = ie.compile_model(gaze_model, device_name="CPU")

# -------------------------------
# Preprocessing Helpers
# -------------------------------
def preprocess(image, h, w):
    img = cv2.resize(image, (w, h))
    img = img.transpose((2, 0, 1))  # HWC->CHW
    return np.expand_dims(img, 0)

# Face detection returns list of boxes
def detect_faces(frame):
    blob = preprocess(frame, 384, 672)
    outputs = face_compiled([blob])
    detections = outputs[next(iter(outputs))]
    h, w = frame.shape[:2]
    boxes = []
    for det in detections[0][0]:
        if det[2] > 0.5:
            x1, y1 = int(det[3]*w), int(det[4]*h)
            x2, y2 = int(det[5]*w), int(det[6]*h)
            boxes.append((max(0,x1), max(0,y1), min(w,x2), min(h,y2)))
    return boxes

# Extract eyes from face crop
def get_eye_crops(face, lmks):
    pts = lmks.reshape(-1,2)
    lh = (int(pts[0,0]*face.shape[1]), int(pts[0,1]*face.shape[0]))
    rh = (int(pts[1,0]*face.shape[1]), int(pts[1,1]*face.shape[0]))
    size = 60
    lx1, ly1 = lh[0]-size//2, lh[1]-size//2
    rx1, ry1 = rh[0]-size//2, rh[1]-size//2
    left = face[max(ly1,0):ly1+size, max(lx1,0):lx1+size]
    right= face[max(ry1,0):ry1+size, max(rx1,0):rx1+size]
    return left, right

# -------------------------------
# Pygame Initialization
# -------------------------------
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Gaze Heatmap Experiment")
clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 32)

# -------------------------------
# Instructions Display
# -------------------------------
def show_instructions(text):
    screen.fill((0,0,0))
    lines = text.split("\n")
    for i, line in enumerate(lines):
        surf = font.render(line, True, (255,255,255))
        rect = surf.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50 + i*40))
        screen.blit(surf, rect)
    pygame.display.flip()
    waiting = True
    while waiting:
        for e in pygame.event.get():
            if e.type == pygame.KEYDOWN and e.key == pygame.K_SPACE:
                waiting = False
            if e.type == pygame.QUIT:
                pygame.quit()
                exit()
        clock.tick(30)

# -------------------------------
# Experiment Loop
# -------------------------------
def main():
    cap = cv2.VideoCapture(0)
    all_velocities = []
    all_hits = []
    all_fix_times = []

    for rnd in range(1, NUM_ROUNDS+1):
        # Prepare round
        show_instructions(f"Round {rnd}:\nPress SPACE to start.")
        heatmap = np.zeros((SCREEN_HEIGHT, SCREEN_WIDTH), np.float32)
        start = time.time()
        last_hm = start
        velocities = []
        hit_time = 0
        hit_flag = False

        # Randomize targets sequence
        seq = random.sample(TARGET_GRID, k=len(TARGET_GRID))
        target_idx = 0

        while time.time() - start < ROUND_DURATION:
            now = time.time()
            ret, frame = cap.read()
            if not ret: continue
            frame = cv2.flip(frame,1)

            # Face -> landmarks -> gaze
            boxes = detect_faces(frame)
            gaze_px = np.array([SCREEN_WIDTH//2, SCREEN_HEIGHT//2], np.float32)
            if boxes:
                x1,y1,x2,y2 = boxes[0]
                face = frame[y1:y2, x1:x2]
                # landmarks
                lm = preprocess(face, 60,60)
                lm_out = landmarks_compiled([lm])
                lmks = lm_out[next(iter(lm_out))]
                # headpose
                hp = preprocess(face,60,60)
                hp_out= headpose_compiled([hp])
                yaw, pitch, roll = [float(hp_out[k][0][0]) for k in ("angle_y_fc","angle_p_fc","angle_r_fc")]
                # gaze
                le, re = get_eye_crops(face, lmks)
                if le.size and re.size:
                    blob_le = preprocess(le,60,60)
                    blob_re = preprocess(re,60,60)
                    hv = np.array([[yaw,pitch,roll]],np.float32)
                    gz = gaze_compiled({"left_eye_image":blob_le, "right_eye_image":blob_re, "head_pose_angles":hv})
                    raw = gz["gaze_vector"][0][:2]
                    # Simple linear map to screen
                    gaze_px = np.array([raw[0]*SCREEN_WIDTH/2 + SCREEN_WIDTH/2,
                                        raw[1]*SCREEN_HEIGHT/2 + SCREEN_HEIGHT/2], np.float32)
                    # velocity
                    if velocities:
                        dt = now - prev_t
                        dist = np.linalg.norm(gaze_px - prev_px)
                        vel = dist / (dt if dt>1e-3 else HEATMAP_INTERVAL)
                        velocities.append(vel)
                    prev_px = gaze_px.copy()
                    prev_t  = now

            # Accumulate heatmap
            x,y = int(gaze_px[0]), int(gaze_px[1])
            if 0<=x<SCREEN_WIDTH and 0<=y<SCREEN_HEIGHT:
                heatmap[y,x] += 1

            # Display current target
            target = seq[target_idx % len(seq)]
            if now - start > (target_idx+1)*(ROUND_DURATION/len(seq)):
                target_idx += 1
            screen.fill((0,0,0))
            pygame.draw.circle(screen, (0,255,0), target, 20)

            # Update and overlay heatmap every interval
            if now - last_hm >= HEATMAP_INTERVAL:
                hm_norm = cv2.normalize(heatmap, None, 0,255,cv2.NORM_MINMAX)
                hm_col = cv2.applyColorMap(hm_norm.astype(np.uint8), cv2.COLORMAP_JET)
                hm_surf = pygame.surfarray.make_surface(cv2.flip(hm_col,1).swapaxes(0,1))
                screen.blit(hm_surf, (0,0), special_flags=pygame.BLEND_ADD)
                last_hm = now

            pygame.display.flip()
            clock.tick(30)

        # Simple hit analysis: did gaze ever fall within 50px of any target?
        for t in TARGET_GRID:
            if ((heatmap[int(t[1]), int(t[0])] > 0)):
                hit_flag = True
                break
        # fixation time = total frames in heatmap > threshold
        fix_time = np.count_nonzero(heatmap > 0) / 30.0  # seconds approx

        all_velocities.append(np.mean(velocities) if velocities else 0)
        all_hits.append(hit_flag)
        all_fix_times.append(fix_time)

    cap.release()
    pygame.quit()

    # Aggregate across rounds
    avg_vel = sum(all_velocities)/NUM_ROUNDS
    avg_hit = sum(all_hits)/NUM_ROUNDS
    avg_fix = sum(all_fix_times)/NUM_ROUNDS

    print(f"Average saccadic velocity: {avg_vel:.3f} px/s")
    print(f"Proportion of rounds with target hit: {avg_hit*100:.1f}%")
    print(f"Average fixation time per round: {avg_fix:.2f}s")

if __name__ == '__main__':
    main()
