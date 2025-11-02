import os
# Suppress MediaPipe's internal logs
os.environ["GLOG_minloglevel"] = "3"

import pygame
import cv2
import mediapipe as mp
import numpy as np

# Force Matplotlib to use non-interactive backend
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from collections import deque
import time
import csv
import sys

# --- GLOBAL WINDOW SETTINGS ---
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800

# --- HELPER FUNCTIONS ---

def wait_for_music():
    clock = pygame.time.Clock()
    while pygame.mixer.music.get_busy():
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        clock.tick(30)


def fade_out(surface, screen, duration=500, steps=30):
    delay = duration // steps
    for alpha in np.linspace(0, 255, steps):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(int(alpha))
        screen.blit(surface, (0, 0))
        screen.blit(overlay, (0, 0))
        pygame.display.update()
        pygame.time.delay(delay)


def cvimage_to_pygame(cv_image):
    rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)
    transposed = np.transpose(rgb_image, (1, 0, 2))
    return pygame.surfarray.make_surface(transposed)


def matplotlib_to_pygame(fig, size):
    fig.canvas.draw()
    w, h = fig.canvas.get_width_height()
    buf = np.frombuffer(fig.canvas.tostring_argb(), dtype=np.uint8).reshape((h, w, 4))
    rgb_image = buf[:, :, 1:4]
    resized = cv2.resize(rgb_image, size)
    bgr = cv2.cvtColor(resized, cv2.COLOR_RGB2BGR)
    return cvimage_to_pygame(bgr)


def log_blink_data(session_id, blink_count):
    path = os.path.join("data", "Glabella.csv")
    os.makedirs("data", exist_ok=True)
    exists = os.path.isfile(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not exists:
            writer.writerow(["SessionID", "BlinkCount"]);
        writer.writerow([session_id, blink_count])
    print(f"[DEBUG] Logged blink data: {session_id} - {blink_count}")


def calculate_ear(eye):
    A = np.linalg.norm(np.array(eye[1]) - np.array(eye[5]))
    B = np.linalg.norm(np.array(eye[2]) - np.array(eye[4]))
    C = np.linalg.norm(np.array(eye[0]) - np.array(eye[3]))
    return (A + B) / (2.0 * C)

class FaceMeshDetector:
    def __init__(self, max_num_faces=1):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=max_num_faces,
            refine_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        print("[DEBUG] MediaPipe FaceMesh initialized")

    def get_landmarks(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb)
        if results.multi_face_landmarks:
            return results.multi_face_landmarks[0].landmark
        return None

# --- INTRO PHASE ---
def play_intro_video(screen):
    video = "assets/Glabella.mp4"
    audio = "assets/Glabella.mp3"
    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        print(f"[ERROR] Cannot open video {video}")
        return
    try:
        pygame.mixer.music.load(audio)
    except Exception as e:
        print(f"[ERROR] Audio load failed: {e}")
        sys.exit(1)
    pygame.mixer.music.play()
    clock = pygame.time.Clock()
    m = 20; w = WINDOW_WIDTH - 2*m; h = WINDOW_HEIGHT - 2*m
    while True:
        ret, frame = cap.read()
        if not ret: break
        fh, fw = frame.shape[:2]
        sf = min(w/fw, h/fh)
        new = cv2.resize(frame, (int(fw*sf), int(fh*sf)))
        surf = cvimage_to_pygame(new)
        screen.fill((0,0,0))
        px = m + (w - new.shape[1])//2; py = m + (h - new.shape[0])//2
        screen.blit(surf, (px, py)); pygame.display.update()
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: cap.release(); pygame.quit(); sys.exit()
        clock.tick(30)
    cap.release(); wait_for_music(); fade_out(screen.copy(), screen)
    print("[DEBUG] Intro done")

# --- BLINK LOOP ---
def blink_detection_game_loop(duration, screen):
    LEFT = [362,385,387,263,373,380]
    RIGHT= [33,160,158,133,153,144]
    detector = FaceMeshDetector()
    cap = cv2.VideoCapture(0)
    if not cap.isOpened(): cap = cv2.VideoCapture(1)
    if not cap.isOpened(): print("[ERROR] Webcam not found"); sys.exit(1)
    blink_count=0; closed=0; thr=1; base=None; start=time.time()
    sess = str(int(start))
    fig, ax = plt.subplots(figsize=(5,4))
    tdata=[]; bdata=[]
    CAMERA=(550,400); GRAPH=(550,400); G=50
    clock=pygame.time.Clock()
    while True:
        ret, frame = cap.read();
        if not ret or time.time()-start>=duration: break
        frame=cv2.flip(frame,1)
        lm=detector.get_landmarks(frame)
        if lm:
            h,w,_=frame.shape
            l=[(int(lm[i].x*w),int(lm[i].y*h)) for i in LEFT]
            r=[(int(lm[i].x*w),int(lm[i].y*h)) for i in RIGHT]
            ear=(calculate_ear(l)+calculate_ear(r))/2
            if base is None: base=ear*0.8; print(f"[DEBUG] Baseline {base:.4f}")
            if ear<base: closed+=1
            else:
                if closed>=thr: blink_count+=1; print(f"[DEBUG] Blink {blink_count}")
                closed=0
        curr=time.time()-start; tdata.append(curr); bdata.append(blink_count)
        ax.clear(); ax.plot(tdata,bdata,'-o'); ax.set(xlabel="Time(s)",ylabel="Blinks")
        fig.canvas.draw(); graph=matplotlib_to_pygame(fig,GRAPH)
        cv2.putText(frame,f"Blinks: {blink_count}",(30,50),cv2.FONT_HERSHEY_SIMPLEX,1,(0,255,0),2)
        try: cam= cvimage_to_pygame(cv2.resize(frame,CAMERA))
        except: continue
        comp=pygame.Surface((CAMERA[0]+GRAPH[0]+G, max(CAMERA[1],GRAPH[1]))); comp.fill((255,255,255))
        comp.blit(cam,(0,0)); comp.blit(graph,(CAMERA[0]+G,0))
        screen.fill((0,0,0)); screen.blit(comp,(((WINDOW_WIDTH-comp.get_width())//2),((WINDOW_HEIGHT-comp.get_height())//2)))
        pygame.display.update()
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: cap.release(); plt.close(fig); pygame.quit(); sys.exit()
        clock.tick(30)
    cap.release(); plt.close(fig)
    print(f"[INFO] Final blinks: {blink_count}")
    log_blink_data(sess, blink_count)
    data_dict={"Glabella-Blinks":blink_count}
    return data_dict

# --- MAIN ---
def main():
    pygame.init(); pygame.mixer.init();
    scr=pygame.display.set_mode((WINDOW_WIDTH,WINDOW_HEIGHT)); pygame.display.set_caption("Blink Detection")
    play_intro_video(scr)
    result=blink_detection_game_loop(duration=30, screen=scr)
    print("Done. Data:",result)
    return result

if __name__=="__main__":
    main()
