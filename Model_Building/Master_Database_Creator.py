#!/usr/bin/env python3
"""
Master Database Creator for Clinical Test Data

This script:
  • Prompts for a folder containing one participant’s CSV files.
  • Prompts for the clinical label (e.g., Healthy, Parkinson, Alzheimer’s).
  • Processes each CSV file with file-specific routines to compute salient, aggregated features.
    (ITMT.csv is processed solely using its numeric columns.)
  • Merges these features into a single feature vector, appends the label, and updates the master CSV.
  • Optionally performs data augmentation using SMOTE.
"""

import os
import argparse
import glob
import logging
import pandas as pd
import numpy as np
import ast
from scipy.fft import fft
from scipy.stats import skew, kurtosis
from imblearn.over_sampling import SMOTE

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')

##############################################################################
# File-Specific Extraction Functions
##############################################################################

def process_average_saccadic_metrics(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features["Saccadic_avg_latency"] = df['avg_latency'].mean()
    features["Saccadic_avg_accuracy"] = df['avg_accuracy'].mean()
    features["Saccadic_avg_velocity"] = df['avg_velocity'].mean()
    return features

def process_bradykinesia(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features["Bradykinesia_tap_count"] = df['tap_count'].iloc[0]
    features["Bradykinesia_avg_min_distance"] = df['average_min_distance'].iloc[0]
    features["Bradykinesia_avg_max_distance"] = df['average_max_distance'].iloc[0]
    return features

def process_FTB(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features["FTB_total_time"] = df["Total Game Time (s)"].iloc[0]
    features["FTB_avg_increment_time"] = df["Avg Increment Step Time (s)"].iloc[0]
    features["FTB_avg_decrement_time"] = df["Avg Decrement Step Time (s)"].iloc[0]
    features["FTB_total_omission_errors"] = df["Total Omission Errors"].iloc[0]
    features["FTB_total_substitution_errors"] = df["Total Substitution Errors"].iloc[0]
    features["FTB_total_reversal_errors"] = df["Total Reversal Errors"].iloc[0]
    features["FTB_increment_accuracy"] = df["Increment Accuracy (%)"].iloc[0]
    features["FTB_decrement_accuracy"] = df["Decrement Accuracy (%)"].iloc[0]
    features["FTB_overall_accuracy"] = df["Overall Accuracy (%)"].iloc[0]
    return features

def process_FTP_metrics(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features["FTP_avg_accuracy"] = df["Accuracy"].mean()
    features["FTP_avg_reaction_time"] = df["Reaction Time"].mean()
    features["FTP_avg_confidence"] = df["Confidence Rating"].mean()
    features["FTP_trial_count"] = df.shape[0]
    if not df["Error Type"].mode().empty:
        features["FTP_error_mode"] = df["Error Type"].mode().iloc[0]
    else:
        features["FTP_error_mode"] = None
    return features

def process_gaze_data(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    for col in ['gaze_x', 'gaze_y']:
        features[f"gaze_{col}_mean"] = df[col].mean()
        features[f"gaze_{col}_std"] = df[col].std()
        features[f"gaze_{col}_min"] = df[col].min()
        features[f"gaze_{col}_max"] = df[col].max()
    return features

def process_glabella(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features["Glabella_BlinkCount"] = df['BlinkCount'].iloc[0]
    return features

def process_hand_tremor(file_path, analysis_depth="advanced"):
    df = pd.read_csv(file_path)
    features = {}
    # Basic stats for X and Y channels
    for col in ['X-Amplitude', 'Y-Amplitude']:
        features[f"{col}_mean"] = df[col].mean()
        features[f"{col}_std"] = df[col].std()
        features[f"{col}_min"] = df[col].min()
        features[f"{col}_max"] = df[col].max()
        features[f"{col}_skew"] = skew(df[col])
        features[f"{col}_kurtosis"] = kurtosis(df[col])
    # Combined amplitude (Euclidean norm)
    df['Combined_Amplitude'] = np.sqrt(df['X-Amplitude']**2 + df['Y-Amplitude']**2)
    features["Combined_Amplitude_mean"] = df['Combined_Amplitude'].mean()
    features["Combined_Amplitude_std"] = df['Combined_Amplitude'].std()
    features["Combined_Amplitude_min"] = df['Combined_Amplitude'].min()
    features["Combined_Amplitude_max"] = df['Combined_Amplitude'].max()
    # Frequency domain analysis (FFT)
    if df.shape[0] > 1:
        dt = np.median(np.diff(df['Timestamp']))
    else:
        dt = 1.0
    n = len(df['Combined_Amplitude'])
    fft_vals = np.abs(fft(df['Combined_Amplitude'].values))
    freqs = np.fft.fftfreq(n, d=dt)
    pos_mask = freqs > 0
    pos_freqs = freqs[pos_mask]
    pos_fft = fft_vals[pos_mask]
    if len(pos_fft) > 0:
        dom_idx = np.argmax(pos_fft)
        features["Combined_Amplitude_dominant_frequency"] = pos_freqs[dom_idx]
        features["Combined_Amplitude_fft_energy"] = np.sum(pos_fft**2)
        power_spec = pos_fft**2
        ps_norm = power_spec / np.sum(power_spec)
        features["Combined_Amplitude_spectral_entropy"] = -np.sum(ps_norm * np.log(ps_norm+1e-12))
    else:
        features["Combined_Amplitude_dominant_frequency"] = np.nan
        features["Combined_Amplitude_fft_energy"] = np.nan
        features["Combined_Amplitude_spectral_entropy"] = np.nan
    # Autocorrelation and trend
    features["Combined_Amplitude_autocorr_lag1"] = df['Combined_Amplitude'].autocorr(lag=1)
    try:
        coeffs = np.polyfit(df['Timestamp'], df['Combined_Amplitude'], 1)
        features["Combined_Amplitude_trend_slope"] = coeffs[0]
    except Exception:
        features["Combined_Amplitude_trend_slope"] = np.nan
    return features

def process_motor_coordination(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features["MotorCoordination_total_time"] = df["TotalTime(s)"].iloc[0]
    features["MotorCoordination_avg_reaction_time"] = df["AvgReactionTime(s)"].iloc[0]
    features["MotorCoordination_accuracy"] = df["Accuracy(%)"].iloc[0]
    return features


def process_ITMT(file_path, analysis_depth="basic"):
    """
    Robust processing of ITMT.csv (Trail Making Test), strictly numeric.
    Calculates average duration and accuracy ratio safely, ignoring non-numeric values.
    """
    df = pd.read_csv(file_path)

    # Ensure numeric conversion, invalid entries become NaN
    df['Level'] = pd.to_numeric(df['Level'], errors='coerce')
    df['Duration'] = pd.to_numeric(df['Duration'], errors='coerce')
    df['Correct Steps'] = pd.to_numeric(df['Correct Steps'], errors='coerce')

    # Drop rows where essential numeric columns are NaN
    initial_row_count = len(df)
    df.dropna(subset=['Level', 'Duration', 'Correct Steps'], inplace=True)
    dropped_row_count = initial_row_count - len(df)

    if dropped_row_count > 0:
        logging.warning(f"Dropped {dropped_row_count} rows from {file_path} due to non-numeric data.")

    features = {}
    expected_correct = {1: 4, 2: 5, 3: 7}

    durations = []
    accuracy_ratios = []

    for idx, row in df.iterrows():
        level = int(row['Level'])
        duration = row['Duration']
        correct_steps = row['Correct Steps']
        
        expected = expected_correct.get(level)
        
        if expected is not None and expected != 0:
            ratio = correct_steps / expected
            durations.append(duration)
            accuracy_ratios.append(ratio)
        else:
            logging.warning(f"Unexpected or invalid level ({level}) at index {idx} in {file_path}. Skipping row.")

    # Safely compute averages, considering empty lists
    features["ITMT_avg_duration"] = np.mean(durations) if durations else np.nan
    features["ITMT_avg_accuracy_ratio"] = np.mean(accuracy_ratios) if accuracy_ratios else np.nan

    return features


def process_math(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features['Math_avg_response_time'] = df['ResponseTime'].mean()
    features['Math_accuracy_rate'] = df['Correct'].mean()  # (True=1, False=0)
    return features

def process_number_sequence(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features['NumberSeq_avg_reaction_time'] = df['ReactionTime'].mean()
    total_trials = df.shape[0]
    correct_trials = (df['OrderCorrectness'] == 'Correct Order').sum()
    features['NumberSeq_accuracy'] = correct_trials / total_trials if total_trials > 0 else np.nan
    return features

def process_pill_rolling_tremor(file_path, analysis_depth="advanced"):
    df = pd.read_csv(file_path)
    features = {}
    features["PillRolling_mean_distance"] = df['Average Thumb-Index Distance'].mean()
    features["PillRolling_std_distance"] = df['Average Thumb-Index Distance'].std()
    features["PillRolling_min_distance"] = df['Average Thumb-Index Distance'].min()
    features["PillRolling_max_distance"] = df['Average Thumb-Index Distance'].max()
    features["PillRolling_skew"] = skew(df['Average Thumb-Index Distance'])
    features["PillRolling_kurtosis"] = kurtosis(df['Average Thumb-Index Distance'])
    if "Timestamp" in df.columns and df.shape[0] > 1:
        try:
            coeffs = np.polyfit(df['Timestamp'], df['Average Thumb-Index Distance'], 1)
            features["PillRolling_trend_slope"] = coeffs[0]
        except Exception:
            features["PillRolling_trend_slope"] = np.nan
    else:
        features["PillRolling_trend_slope"] = np.nan
    if df.shape[0] > 1 and "Timestamp" in df.columns:
        dt = np.median(np.diff(df['Timestamp']))
    else:
        dt = 1.0
    n = len(df['Average Thumb-Index Distance'])
    fft_vals = np.abs(fft(df['Average Thumb-Index Distance'].values))
    freqs = np.fft.fftfreq(n, d=dt)
    pos_mask = freqs > 0
    pos_freqs = freqs[pos_mask]
    pos_fft = fft_vals[pos_mask]
    if len(pos_fft) > 0:
        dom_idx = np.argmax(pos_fft)
        features["PillRolling_dominant_frequency"] = pos_freqs[dom_idx]
        features["PillRolling_fft_energy"] = np.sum(pos_fft**2)
        power_spec = pos_fft**2
        ps_norm = power_spec / np.sum(power_spec)
        features["PillRolling_spectral_entropy"] = -np.sum(ps_norm * np.log(ps_norm+1e-12))
    else:
        features["PillRolling_dominant_frequency"] = np.nan
        features["PillRolling_fft_energy"] = np.nan
        features["PillRolling_spectral_entropy"] = np.nan
    return features

def process_pursuit_task(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    for col in ['target_x', 'target_y', 'gaze_x', 'gaze_y', 'velocity']:
        features[f"pursuit_{col}_mean"] = df[col].mean()
        features[f"pursuit_{col}_std"] = df[col].std()
    features['pursuit_avg_error'] = np.mean(np.abs(df['target_x'] - df['gaze_x']))
    return features

def process_recall_recognition(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    num_correct = (df['Correct'] == 1).sum()
    features['Recall_num_correct'] = num_correct
    features['Recall_avg_response_time'] = df['ResponseTime'].mean()
    features['Recall_accuracy'] = num_correct / df.shape[0] if df.shape[0] > 0 else np.nan
    return features

def process_recognition_test(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features['Recognition_avg_response_time'] = df['ResponseTime'].mean()
    features['Recognition_accuracy_rate'] = df['Correct'].mean()
    features['Recognition_avg_clues_used'] = df['CluesUsed'].mean()
    features['Recognition_response_time_std'] = df['ResponseTime'].std()
    def round_score(row):
        if row['Correct']:
            return 1 / (row['ResponseTime'] * (1 + row['CluesUsed']))
        return 0
    df['RoundScore'] = df.apply(round_score, axis=1)
    features['Recognition_composite_score'] = df['RoundScore'].mean()
    return features

def process_saccadic_task(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features['SaccadicTask_avg_latency'] = df['latency'].mean()
    df['fixation_delay'] = df['fixation_start'] - df['target_onset']
    features['SaccadicTask_avg_fixation_delay'] = df['fixation_delay'].mean()
    features['SaccadicTask_avg_accuracy'] = df['accuracy'].mean()
    return features

def process_VAT(file_path, analysis_depth="basic"):
    df = pd.read_csv(file_path)
    features = {}
    features['VAT_avg_response_time'] = df['ResponseTime'].mean()
    features['VAT_accuracy_rate'] = df['Correct'].mean()
    features['VAT_avg_confidence'] = df['Confidence'].mean()
    def trial_score(row):
        if row['Correct']:
            return row['Confidence'] / row['ResponseTime']
        return 0
    df['VAT_trial_score'] = df.apply(trial_score, axis=1)
    features['VAT_composite_score'] = df['VAT_trial_score'].mean()
    return features

##############################################################################
# Mapping File Names (lowercase) to Their Processing Functions
##############################################################################
FILE_PROCESSORS = {
    'average_saccadic_metrics.csv': process_average_saccadic_metrics,
    'bradykinesia.csv': process_bradykinesia,
    'ftb.csv': process_FTB,
    'ftp_metrics.csv': process_FTP_metrics,
    'gaze_data.csv': process_gaze_data,
    'glabella.csv': process_glabella,
    'hand_tremor.csv': process_hand_tremor,
    'itmt.csv': process_ITMT,  # ITMT is processed using only numeric columns
    'math_csv.csv': process_math,
    'number_sequence.csv': process_number_sequence,
    'pill_rolling_tremor.csv': process_pill_rolling_tremor,
    'pursuit_task.csv': process_pursuit_task,
    'recall_recognition.csv': process_recall_recognition,
    'recognition_test.csv': process_recognition_test,
    'saccadic_task.csv': process_saccadic_task,
    'vat.csv': process_VAT,
    'motor_coordination.csv': process_motor_coordination
}

##############################################################################
# Helper Functions
##############################################################################
def list_csv_files(folder_path):
    pattern = os.path.join(folder_path, '**', '*.csv')
    files = glob.glob(pattern, recursive=True)
    logging.info(f"Found {len(files)} CSV files in {folder_path}.")
    return files

def process_participant_folder(folder_path, analysis_depth="basic"):
    feature_vector = {}
    csv_files = list_csv_files(folder_path)
    for file_path in csv_files:
        file_name = os.path.basename(file_path).lower()
        if file_name in FILE_PROCESSORS:
            logging.info(f"Processing {file_path} as {file_name}.")
            try:
                features = FILE_PROCESSORS[file_name](file_path, analysis_depth)
                feature_vector.update(features)
            except Exception as e:
                logging.error(f"Error processing {file_path}: {e}")
        else:
            logging.warning(f"No processor defined for {file_name}; skipping.")
    return feature_vector

def append_to_master_database(features, master_file="master_dataset.csv"):
    df_new = pd.DataFrame([features])
    if os.path.exists(master_file):
        df_master = pd.read_csv(master_file)
        df_master = pd.concat([df_master, df_new], ignore_index=True)
    else:
        df_master = df_new
    df_master.to_csv(master_file, index=False)
    logging.info(f"Appended features to {master_file}.")

def perform_data_augmentation(master_file="master_dataset.csv", augmented_file="master_dataset_augmented.csv"):
    df_master = pd.read_csv(master_file)
    if 'label' not in df_master.columns:
        logging.warning("No 'label' column found. Skipping augmentation.")
        return
    X = df_master.drop(columns=['label'])
    y = df_master['label']
    smote = SMOTE(random_state=42)
    try:
        X_res, y_res = smote.fit_resample(X, y)
        df_aug = pd.concat([pd.DataFrame(X_res, columns=X.columns), pd.DataFrame({'label': y_res})], axis=1)
        df_aug.to_csv(augmented_file, index=False)
        logging.info(f"Augmented data saved to {augmented_file}.")
    except Exception as e:
        logging.error(f"Error during augmentation: {e}")

##############################################################################
# Main Program
##############################################################################
def main():
    parser = argparse.ArgumentParser(description="Master Database Creator for Clinical Test Data")
    parser.add_argument("--folder", type=str, help="Path to the participant data folder")
    parser.add_argument("--depth", type=str, choices=['basic', 'advanced'], default='advanced', help="Analysis depth")
    parser.add_argument("--augment", action="store_true", help="Perform data augmentation after processing")
    args = parser.parse_args()

    folder_path = args.folder if args.folder else input("Enter the participant folder path: ").strip()
    label = input("Enter the clinical label for this participant (e.g., Healthy, Parkinson, Alzheimer’s): ").strip()

    logging.info(f"Processing folder: {folder_path} with analysis depth '{args.depth}'.")
    features = process_participant_folder(folder_path, analysis_depth=args.depth)
    features['label'] = label

    append_to_master_database(features)

    if args.augment:
        perform_data_augmentation()

if __name__ == "__main__":
    main()
