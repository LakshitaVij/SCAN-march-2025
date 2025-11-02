import os
import csv
import ast
import pandas as pd
import numpy as np
from datetime import datetime

# Folder paths – assume that most CSVs are in the "data" folder in the current directory,
# except for FTP metrics, which are in the parent folder relative to where FTP.py is placed.
DATA_FOLDER = "data"
MASTER_DB = "Master_database.csv"

# ----------------------------
# ITMT Aggregator
# ----------------------------
def aggregate_ITMT():
    file_path = os.path.join(DATA_FOLDER, "ITMT.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    total_duration = df["Duration"].sum()
    all_interstep_times = []
    accuracies = []
    for idx, row in df.iterrows():
        try:
            inter_steps = ast.literal_eval(row["Inter-step Times"])
        except Exception:
            inter_steps = []
        if inter_steps:
            all_interstep_times.extend(inter_steps)
        try:
            step_seq = ast.literal_eval(row["Step Sequence"])
        except Exception:
            step_seq = str(row["Step Sequence"]).split(',')
        total_steps = len(step_seq) if step_seq else 0
        correct_steps = row["Correct Steps"]
        if total_steps > 0:
            acc = (correct_steps / total_steps) * 100
            accuracies.append(acc)
    avg_interstep_time = np.mean(all_interstep_times) if all_interstep_times else None
    overall_accuracy = np.mean(accuracies) if accuracies else None
    return {
        "ITMT_total_duration": round(total_duration, 2),
        "ITMT_avg_interstep_time": round(avg_interstep_time, 2) if avg_interstep_time is not None else "",
        "ITMT_accuracy": round(overall_accuracy, 2) if overall_accuracy is not None else ""
    }

# ----------------------------
# Math Test Aggregator
# ----------------------------
def aggregate_Math():
    file_path = os.path.join(DATA_FOLDER, "Math_csv.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    df["Correct_bool"] = df["Correct"].apply(lambda x: True if str(x).lower() in ["true", "1"] else False)
    avg_response = df["ResponseTime"].mean()
    accuracy = (df["Correct_bool"].sum() / len(df)) * 100
    return {
        "Math_avg_response_time": round(avg_response, 2),
        "Math_accuracy": round(accuracy, 2)
    }

# ----------------------------
# Number Sequence Aggregator
# ----------------------------
def aggregate_NumberSequence():
    file_path = os.path.join(DATA_FOLDER, "Number_Sequence.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    avg_reaction = df["ReactionTime"].mean()
    total_time = df["ReactionTime"].sum()
    correct_trials = df["OrderCorrectness"].apply(lambda x: 1 if str(x).strip().lower() == "correct order" else 0)
    accuracy = (correct_trials.sum() / len(df)) * 100
    return {
        "NumberSequence_avg_reaction_time": round(avg_reaction, 2),
        "NumberSequence_total_time": round(total_time, 2),
        "NumberSequence_accuracy": round(accuracy, 2)
    }

# ----------------------------
# PRT (Pill Rolling & Hand Tremor) Aggregator
# ----------------------------
def aggregate_PRT():
    result = {}
    hand_file = os.path.join(DATA_FOLDER, "Hand_Tremor.csv")
    if os.path.exists(hand_file):
        df_hand = pd.read_csv(hand_file)
        if not df_hand.empty:
            avg_x = df_hand["X-Amplitude"].mean()
            avg_y = df_hand["Y-Amplitude"].mean()
            result["PRT_hand_tremor_x_amplitude"] = round(avg_x, 4)
            result["PRT_hand_tremor_y_amplitude"] = round(avg_y, 4)
    pill_file = os.path.join(DATA_FOLDER, "Pill_Rolling_Tremor.csv")
    if os.path.exists(pill_file):
        df_pill = pd.read_csv(pill_file)
        if not df_pill.empty:
            avg_thumb = df_pill["Average Thumb-Index Distance"].mean()
            result["PRT_pill_rolling_avg_thumb_index_distance"] = round(avg_thumb, 4)
    return result

# ----------------------------
# Recall & Recognition Aggregator
# ----------------------------
def aggregate_RecallRecognition():
    file_path = os.path.join(DATA_FOLDER, "Recall_Recognition.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    total_time = df["ResponseTime"].sum()
    df["Correct_bool"] = df["Correct"].apply(lambda x: True if str(x).lower() in ["true", "1"] else False)
    accuracy = (df["Correct_bool"].sum() / len(df)) * 100
    return {
        "RecallRecognition_total_time": round(total_time, 2),
        "RecallRecognition_accuracy": round(accuracy, 2)
    }

# ----------------------------
# Recognition Test Aggregator
# ----------------------------
def aggregate_RecognitionTest():
    file_path = os.path.join(DATA_FOLDER, "Recognition_Test.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    total_time = df["ResponseTime"].sum()
    df["Correct_bool"] = df["Correct"].apply(lambda x: True if str(x).lower() in ["true", "1"] else False)
    accuracy = (df["Correct_bool"].sum() / len(df)) * 100
    return {
        "Recognition_total_time": round(total_time, 2),
        "Recognition_accuracy": round(accuracy, 2)
    }

# ----------------------------
# VAT Aggregator
# ----------------------------
def aggregate_VAT():
    file_path = os.path.join(DATA_FOLDER, "VAT.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    avg_response = df["ResponseTime"].mean()
    total_time = df["ResponseTime"].sum()
    df["Correct_numeric"] = df["Correct"].apply(lambda x: 1 if str(x).lower() in ["true", "1"] else 0)
    total_trials = len(df)
    weighted_accuracy = (df["Correct_numeric"] * df["Confidence"]).sum() / total_trials * 100
    return {
        "VAT_avg_response_time": round(avg_response, 2),
        "VAT_total_time": round(total_time, 2),
        "VAT_weighted_accuracy": round(weighted_accuracy, 2)
    }

# ----------------------------
# Bradykinesia Aggregator
# ----------------------------
def aggregate_Bradykinesia():
    file_path = os.path.join(DATA_FOLDER, "Bradykinesia.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    row = df.iloc[0]
    return {
        "Bradykinesia_tap_count": row["tap_count"],
        "Bradykinesia_avg_min_distance": row["average_min_distance"],
        "Bradykinesia_avg_max_distance": row["average_max_distance"]
    }

# ----------------------------
# Glabella Aggregator
# ----------------------------
def aggregate_Glabella():
    file_path = os.path.join(DATA_FOLDER, "Glabella.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    blink_count = df.iloc[0]["BlinkCount"]
    return {"Glabella_blink_count": blink_count}

# ----------------------------
# Spiral Aggregator
# ----------------------------
def aggregate_Spiral():
    file_path = os.path.join(DATA_FOLDER, "Spiral_Test.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    row = df.iloc[0]
    return {
        "Spiral_cosine_similarity": round(row["Cosine Similarity"], 3),
        "Spiral_classification": row["Classification"],
        "Spiral_discontinuities": row["Discontinuities"]
    }

# ----------------------------
# Saccadic Aggregator
# ----------------------------
def aggregate_Saccadic():
    file_path = os.path.join(DATA_FOLDER, "average_Saccadic_metrics.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    avg_latency = df["avg_latency"].mean()
    avg_accuracy = df["avg_accuracy"].mean()
    avg_velocity = df["avg_velocity"].mean()
    return {
        "Saccadic_avg_latency": round(avg_latency, 2),
        "Saccadic_avg_accuracy": round(avg_accuracy, 2),
        "Saccadic_avg_velocity": round(avg_velocity, 2)
    }

# ----------------------------
# Motor Coordination Aggregator
# ----------------------------
def aggregate_MotorCoordination():
    file_path = os.path.join(DATA_FOLDER, "Motor_Coordination.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    # Extract the single row of data
    row = df.iloc[0]
    total_time = row["TotalTime(s)"]
    avg_reaction = row["AvgReactionTime(s)"]
    accuracy = row["Accuracy(%)"]
    return {
        "MotorCoordination_avg_reaction_time": round(avg_reaction, 2),
        "MotorCoordination_accuracy": round(accuracy, 2)
    }

# ----------------------------
# FTP Aggregator (Fragmented Picture Test)
# ----------------------------
def aggregate_FTP():
    # The FTP metrics file is stored in the parent directory of the FTP folder.
    file_path = os.path.join("..", "data", "FTP_metrics.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    total_reaction_time = 0
    accuracies = []
    for idx, row in df.iterrows():
        try:
            rt = ast.literal_eval(row["Reaction Time"])
            if isinstance(rt, list):
                total_reaction_time += sum(rt)
            else:
                total_reaction_time += float(rt)
        except Exception:
            try:
                total_reaction_time += float(row["Reaction Time"])
            except:
                pass
        try:
            acc = float(row["Accuracy"])
            accuracies.append(acc)
        except Exception:
            pass
    overall_accuracy = np.mean(accuracies) if accuracies else None
    return {
        "FTP_total_reaction_time": round(total_reaction_time, 2),
        "FTP_overall_accuracy": round(overall_accuracy, 2) if overall_accuracy is not None else ""
    }

# ----------------------------
# _FTB Aggregator
# ----------------------------
def aggregate_FTB():
    file_path = os.path.join(DATA_FOLDER, "FTB.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    row = df.iloc[0]
    return {
        "FTB_total_game_time": row["Total Game Time (s)"],
        "FTB_avg_increment_time": row["Avg Increment Step Time (s)"],
        "FTB_avg_decrement_time": row["Avg Decrement Step Time (s)"],
        "FTB_accuracy": row["Overall Accuracy (%)"]  # new field
    }

# ----------------------------
# Speech Test Aggregator
# ----------------------------
def aggregate_SpeechTest():
    """
    Aggregates speech test metrics from speech_test.csv.
    Expected CSV columns:
      "Timestamp", "Duration(sec)", "PitchMean(Hz)", "PitchStd(Hz)",
      "WordCount", "SpeechRate(WPM)", "PauseCount", "Transcription",
      "QuestionAccuracy(%)", "AvgResponseTime(sec)"
    This function computes the average values for:
      - PitchMean(Hz), PitchStd(Hz), SpeechRate(WPM),
      - QuestionAccuracy(%), and AvgResponseTime(sec).
    """
    file_path = os.path.join(DATA_FOLDER, "speech_test.csv")
    if not os.path.exists(file_path):
        return {}
    df = pd.read_csv(file_path)
    if df.empty:
        return {}
    pitch_mean = df["PitchMean(Hz)"].mean()
    pitch_std = df["PitchStd(Hz)"].mean()
    speech_rate = df["SpeechRate(WPM)"].mean()
    question_accuracy = df["QuestionAccuracy(%)"].mean()
    avg_response_time = df["AvgResponseTime(sec)"].mean()
    return {
        "SpeechTest_pitch_mean": round(pitch_mean, 2),
        "SpeechTest_pitch_std": round(pitch_std, 2),
        "SpeechTest_speech_rate": round(speech_rate, 2),
        "SpeechTest_question_accuracy": round(question_accuracy, 2),
        "SpeechTest_avg_response_time": round(avg_response_time, 2)
    }

# ----------------------------
# Master Aggregation Function
# ----------------------------
def update_master_database():
    # Collect metrics from each test
    metrics_dict = {}
    metrics_dict.update(aggregate_ITMT())
    metrics_dict.update(aggregate_Math())
    metrics_dict.update(aggregate_NumberSequence())
    metrics_dict.update(aggregate_PRT())
    metrics_dict.update(aggregate_RecallRecognition())
    metrics_dict.update(aggregate_RecognitionTest())
    metrics_dict.update(aggregate_VAT())
    metrics_dict.update(aggregate_Bradykinesia())
    metrics_dict.update(aggregate_Glabella())
    metrics_dict.update(aggregate_Spiral())
    metrics_dict.update(aggregate_Saccadic())
    metrics_dict.update(aggregate_MotorCoordination())  # Updated to include Motor Coordination
    metrics_dict.update(aggregate_FTP())
    metrics_dict.update(aggregate_FTB())
    metrics_dict.update(aggregate_SpeechTest())

    # Add a timestamp/session ID for this master record
    metrics_dict["SessionTimestamp"] = datetime.now().isoformat()

    # Define the master CSV columns (fixed order)
    master_columns = [
        "SessionTimestamp",
        "ITMT_total_duration", "ITMT_avg_interstep_time", "ITMT_accuracy",
        "Math_avg_response_time", "Math_accuracy",
        "NumberSequence_avg_reaction_time", "NumberSequence_total_time", "NumberSequence_accuracy",
        "PRT_hand_tremor_x_amplitude", "PRT_hand_tremor_y_amplitude", "PRT_pill_rolling_avg_thumb_index_distance",
        "RecallRecognition_total_time", "RecallRecognition_accuracy",
        "Recognition_total_time", "Recognition_accuracy",
        "VAT_avg_response_time", "VAT_total_time", "VAT_weighted_accuracy",
        "Bradykinesia_tap_count", "Bradykinesia_avg_min_distance", "Bradykinesia_avg_max_distance",
        "Glabella_blink_count",
        "Spiral_cosine_similarity", "Spiral_classification", "Spiral_discontinuities",
        "Saccadic_avg_latency", "Saccadic_avg_accuracy", "Saccadic_avg_velocity",
        "MotorCoordination_avg_reaction_time", "MotorCoordination_accuracy",
        "FTP_total_reaction_time",
        "FTB_total_game_time", "FTB_avg_increment_time", "FTB_avg_decrement_time", "FTB_accuracy",
        "SpeechTest_pitch_mean", "SpeechTest_pitch_std", "SpeechTest_speech_rate",
        "SpeechTest_question_accuracy", "SpeechTest_avg_response_time"
    ]

    # Build a row with all values (if a metric is missing, put an empty string)
    row = {col: metrics_dict.get(col, "") for col in master_columns}

    # Append to existing master CSV or create new one
        # Append to existing master CSV or create new one
    if os.path.exists(MASTER_DB):
        master_df = pd.read_csv(MASTER_DB)
        # Instead of master_df.append(row, ignore_index=True)
        master_df = pd.concat([master_df, pd.DataFrame([row])], ignore_index=True)
    else:
        master_df = pd.DataFrame([row], columns=master_columns)


    master_df.to_csv(MASTER_DB, index=False)
    print(f"Master database updated successfully at '{MASTER_DB}'")
    return master_df

# ----------------------------
# Main Entry Point
# ----------------------------
if __name__ == "__main__":
    update_master_database()
