import os
import glob
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler
from pytorch_tabnet.tab_model import TabNetClassifier
from sklearn.metrics import classification_report

#  Find the latest master CSV in the data folder
data_dir = "data"
master_files = sorted(glob.glob(os.path.join(data_dir, "master_results_*.csv")), reverse=True)

if not master_files:
    raise FileNotFoundError("No master_results_*.csv files found in 'data' folder.")

latest_master_csv = master_files[0]
print(f" Using latest master CSV file: {latest_master_csv}")

#  Load the master CSV
df = pd.read_csv(latest_master_csv)
print("Loaded final master CSV shape:", df.shape)

#  Drop non-numeric columns
df_clean = df.drop(columns=["ParticipantID", "Timestamp"])
print("Columns after dropping ID and Timestamp:", df_clean.columns.tolist())

#  Normalize numeric columns
scaler = MinMaxScaler()
df_scaled = pd.DataFrame(scaler.fit_transform(df_clean), columns=df_clean.columns)
print(" Data normalized using MinMaxScaler (0-1 range)")

#  Add dummy labels (replace this with real labels in practice!)
# For demonstration: first half 0, second half 1
num_rows = len(df_scaled)
half = num_rows // 2
labels = [0]*half + [1]*(num_rows - half)
df_scaled["label"] = labels

#  Separate features and labels
X = df_scaled.drop(columns=["label"]).values
y = df_scaled["label"].values

#  Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

#  Initialize TabNet
clf = TabNetClassifier(
    n_d=8, n_a=8, n_steps=3,
    optimizer_params={"lr": 2e-2},
    scheduler_params={"step_size": 10, "gamma": 0.9},
    mask_type="entmax",
    cat_dims=[],
    cat_emb_dim=[]
)

#  Fit the model
clf.fit(
    X_train=X_train, y_train=y_train,
    eval_set=[(X_train, y_train), (X_test, y_test)],
    eval_name=["train", "test"],
    eval_metric=["accuracy"],
    max_epochs=50,
    patience=10,
    batch_size=16,
    virtual_batch_size=8,
    num_workers=0,
    drop_last=False
)

#  Predict & evaluate
proba = clf.predict_proba(X_test)
preds = clf.predict(X_test)

print("\n Test classification report:\n", classification_report(y_test, preds))
print(" Sample probabilities:\n", proba[:5])

# Save the normalized data for reference
normalized_csv = os.path.join(data_dir, "normalized_" + os.path.basename(latest_master_csv))
df_scaled.to_csv(normalized_csv, index=False)
print(f" Normalized master results saved to {normalized_csv}")
