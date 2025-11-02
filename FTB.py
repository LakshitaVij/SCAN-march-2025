import tkinter as tk
import random
from tkinter import messagebox
from PIL import Image, ImageTk
import pyttsx3
import time
import threading

def generate_random_question(phase="increment"):
    num1 = random.randint(10, 50)
    num2 = random.randint(1, 10)
    if phase == "increment":
        correct_answer = num1 + num2
        question = f"{num1} + {num2}"
    else:
        correct_answer = num1 - num2
        question = f"{num1} - {num2}"
    
    def speak_question():
        time.sleep(1.5)
        engine.say(question)
        engine.runAndWait()
    
    threading.Thread(target=speak_question, daemon=True).start()
    wrong_answer1 = correct_answer + random.randint(1, 5)
    wrong_answer2 = correct_answer - random.randint(1, 5) if correct_answer > 5 else correct_answer + 6
    options = [correct_answer, wrong_answer1, wrong_answer2]
    random.shuffle(options)
    return question, correct_answer, options

def check_answer(selected_answer, correct_answer):
    global score, question_count
    if selected_answer == correct_answer:
        score += 1
        custom_messagebox("Correct!", "Great job! That's correct!", "green")
    else:
        custom_messagebox("Wrong Answer!", "Oops! That's incorrect!", "red")

def custom_messagebox(title, message, color):
    custom_window = tk.Toplevel(root)
    custom_window.title(title)
    custom_window.configure(bg=color)

    message_label = tk.Label(custom_window, text=message, font=("Arial", 20, "bold"), fg="white", bg=color)
    message_label.pack(padx=20, pady=20)

    def close_and_next():
        custom_window.destroy()
        if question_count >= 5 and phase == "decrement":
            root.quit()
        else:
            next_question()
    
    ok_button = tk.Button(custom_window, text="OK", font=("Arial", 16, "bold"), bg="yellow", fg="black", command=close_and_next)
    ok_button.pack(pady=10)

def next_question():
    global question_label, option_buttons, current_question, question_count, phase
    if question_count < 5:
        question, correct_answer, options = generate_random_question(phase)
        current_question = correct_answer
        question_label.config(text=question, fg="yellow")
        for i, btn in enumerate(option_buttons):
            btn.config(text=str(options[i]), fg="cyan", font=("Arial", 24, "bold"), command=lambda ans=options[i]: check_answer(ans, correct_answer))
        question_count += 1
    else:
        if phase == "increment":
            custom_messagebox("Phase Complete", f"Increment Phase Over! Your Score: {score}/5. Now starting Decrement Phase.", "blue")
            start_decrement_phase()
        else:
            custom_messagebox("Game Over", f"Game Over! Your Total Score: {score}/10", "purple")

def start_decrement_phase():
    global phase, question_count
    phase = "decrement"
    question_count = 0
    next_question()

root = tk.Tk()
root.title("The Enchanted River Memory Game")
root.attributes("-fullscreen", True)  # Ensures full-screen mode
root.configure(bg="black")

bg_image = Image.open("FTB_background.png")
screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()
bg_image = bg_image.resize((screen_width, screen_height), Image.LANCZOS)
bg_photo = ImageTk.PhotoImage(bg_image)

canvas = tk.Canvas(root, width=screen_width, height=screen_height)
canvas.create_image(0, 0, anchor="nw", image=bg_photo)
canvas.pack(fill="both", expand=True)

question_label = tk.Label(canvas, text="", font=("Arial", 48, "bold"), fg="yellow", bg="black")
canvas.create_window(screen_width//2, int(screen_height*0.1), window=question_label)

option_buttons = []
coordinates = [(int(screen_width*0.2), int(screen_height*0.65)),
               (int(screen_width*0.5), int(screen_height*0.65)),
               (int(screen_width*0.8), int(screen_height*0.65))]
for x, y in coordinates:
    btn = tk.Button(canvas, text="", font=("Arial", 24, "bold"), fg="white", bg="black", borderwidth=2, relief="solid")
    canvas.create_window(x, y, window=btn)
    option_buttons.append(btn)

score = 0
question_count = 0
phase = "increment"
current_question = None
engine = pyttsx3.init()
next_question()

root.mainloop()
