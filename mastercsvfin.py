# mastercsv.py
import os
import csv
import time
import random
import string

# Generate a unique file name for this session
session_id = time.strftime("%Y%m%d-%H%M%S")
master_file = os.path.join("data", f"master_results_{session_id}.csv")

# List of master CSV column headers
master_columns = [
    "ParticipantID", "Timestamp",

    "Phonemic Fluency - Number of Words",

    "Proportion Target Hit (>12%)",
    "SaccadicSlowTargets-Avg fixation duration of thresholded targets",
    "Average Velocity of Saccades in meter/second",

    "Motor coordination - Avg reaction time (ms)",
    "Motor coordination - Avg targets hit (%)",
    "Motor coordination - Avg correct categorisation",

    "Glabella-blink rate",

    "ITMT-Total duration",
    "ITMT-Avg inter-step timing",
    "ITMT-Accuracy(%)",

    "FTB-Time taken",
    "FTB-Accuracy(%)",

    "Math-Avg correct answers",
    "Math-Avg response time (ms)",

    "Number sequence-Avg correct answers",
    "Number sequence-Avg response time (ms)",
    "Number sequence - Length of sequence reached",

    "Paragraph Analysis-PitchMean(Hz)",
    "Paragraph Analysis-PitchStd(Hz)",
    "Paragraph Analysis-Duration(sec)",
    "Paragraph Analysis-WordCount",
    "Paragraph Analysis-SpeechRate(WPM)",
    "Paragraph Analysis-PauseCount",
    "Paragraph Analysis-ComprehensionAcc(%)",
    "Paragraph Analysis-GroupingScore",
    "Paragraph Analysis-CategoryAcc(%)",
    "Paragraph Analysis-Transcription",
    "Paragraph Analysis-Grouping Score",
    "Paragraph Analysis-Categorisation of pairs (%)",

    "Months-% months in listed",

    "Spell backwards-Avg correct answers",
    "Spell backwards-Avg response time (ms)",

    "Pill Rolling - Avg thumb-finger distance",

    "Romberg-# of times they are unstable",

    "Bradykinesia-Avg min distance",
    "Bradykinesia-Avg max distance",
    "Bradykinesia-Tap count",

    "Spiral- cosine similarity score",
    "Clock- cosine similarity score",

    "VAT-average correct",
    "VAT-average response time",

    "Recall+Recognition-Avg correct answers",
    "Recall+Recognition-Avg response time ",
    "Recall+Recognition-clues used",

    "FTP - average accuracy",
    "FTP - average response time",
    "FTP - average confidence rating",
    "FTP - average recognition stage",

    "Ataxia-mean distance",
    "Ataxia-min distance",
    "Ataxia-shaking"
]

# Global participant ID and timestamp (same for whole session!)
participant_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

print(f"🆕 Session file will be: {master_file}")
print(f"🆔 New participant session: {participant_id} at {timestamp}")

def append_test_data(data_dict):
    """
    Appends test data to the master CSV (unique per session).
    - data_dict: Dictionary of test data (only relevant fields for that test).
    """
    # Check if the master file already exists
    file_exists = os.path.exists(master_file)

    # Prepare the row with participant ID and timestamp
    row = [participant_id, timestamp]

    # Fill the rest of the columns in order
    for col in master_columns[2:]:
        row.append(data_dict.get(col, ""))

    # Append the data to the master CSV
    with open(master_file, 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(master_columns)  # Write header only once
        writer.writerow(row)

    print(f"✅ Appended to session CSV: {data_dict.keys()}")
