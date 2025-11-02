import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from pytorch_tabnet.tab_model import TabNetClassifier  # this comes from pytorch-tabnet
from sklearn.metrics import classification_report

# 1. Load & reshape
df = pd.read_csv("SCAN comprehensive data.csv", encoding="ISO-8859-1")
df_clean = df.iloc[:, [0] + list(range(5, 15))]
df_clean.set_index(df_clean.columns[0], inplace=True)
df_final = df_clean.transpose()

# 2. Add labels (0=healthy,1=Parkinson’s,2=Alzheimer’s—replace with your real labels)
df_final["label"] = [0, 0, 0, 0, 0, 0, 0, 0, 0, 2]

# 3. Stack features
speech = [
    "Speech pitch mean (Hz)", "Speech pitch Std (Hz)", "Speech Word Count",
    "Speech Rate (WPM)", "speech question accuracy", "speech avg response time"
]
memory = [
    "VAT % correct responses", "VAT avg response time", "avg correct recognition",
    "avg response time recog", "avg incorrect clicks recog", "avg clues used recog",
    "avg time out", "avg correct RR", "avg incorrect RR", "avg response time RR",
    "NS avg RT", "NS % order correctness", "NS % comission errors",
    "NS % position errors", "math avg correct %", "math avg rt",
    "itmt avg inter-step timings", "itmt avg time taken", "FTP avg accuracy %",
    "FTP avg RT", "avg confidence rating", "avg recognition stage",
    "FTB total game time", "FTB avg increment step time", "FTB avg decrement step time",
    "FTB total omission errors", "FTB total subsitition errors",
    "FTB total reversal errors", "FTB increment accuracy", "FTB decrement accuracy",
    "FTB overall Accuracy"
]
motor = [
    "motor coordination avgRT", "accuracy motor coord %",
    "glabella blink count", "bradykinesia tap count",
    "brady average min distance", "brady average max distance"
]
eye = ["saccadic avg_velocity"]

X = pd.concat([df_final[speech],
               df_final[memory],
               df_final[motor],
               df_final[eye]], axis=1)
y = df_final["label"].values

# 4. Train-test split
X_train, X_test, y_train, y_test = train_test_split(
    X.values, y, test_size=0.2, stratify=y, random_state=42
)

# 5. Initialize TabNet
clf = TabNetClassifier(
    n_d=8, n_a=8, n_steps=3,
    optimizer_params={"lr":2e-2},
    scheduler_params={"step_size":10, "gamma":0.9},
    mask_type="entmax",
    cat_dims=[],
    cat_emb_dim=[]
)

# 6. Fit
clf.fit(
    X_train=X_train, y_train=y_train,
    eval_set=[(X_train, y_train), (X_test, y_test)],
    eval_name=["train","test"],
    eval_metric=["accuracy"],
    max_epochs=50,
    patience=10,
    batch_size=16,
    virtual_batch_size=8,
    num_workers=0,
    drop_last=False
)

# 7. Predict probabilities
proba = clf.predict_proba(X_test)
preds = clf.predict(X_test)

# 8. Review
print("Test classification report:\n", classification_report(y_test, preds))
print("Sample probabilities:\n", proba[:5])
