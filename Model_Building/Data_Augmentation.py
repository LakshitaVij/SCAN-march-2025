import pandas as pd
import numpy as np
from collections import Counter
from imblearn.over_sampling import SMOTE, ADASYN
from sklearn.model_selection import train_test_split

# Attempt to import CTGANSynthesizer from the expected location.
try:
    from ctgan import CTGANSynthesizer
except ImportError:
    # Fallback: import from an alternative path if the module structure has changed
    from ctgan.synthesizers.ctgan import CTGANSynthesizer

def load_dataset(input_file="preprocessed_dataset.csv"):
    try:
        df = pd.read_csv(input_file)
        print(f"Dataset loaded successfully from {input_file}")
        return df
    except FileNotFoundError:
        print(f"Error: The file {input_file} was not found.")
        exit(1)

def compute_class_distribution(y):
    dist = Counter(y)
    print("Current class distribution:", dist)
    return dist

def perform_smote_adasyn(X, y, minority_classes):
    # SMOTE: Generate synthetic samples and then filter for minority classes.
    smote = SMOTE(random_state=42)
    X_smote, y_smote = smote.fit_resample(X, y)
    synthetic_smote = pd.concat([pd.DataFrame(X_smote, columns=X.columns), pd.Series(y_smote, name="label")], axis=1)
    synthetic_smote_min = synthetic_smote[synthetic_smote["label"].isin(minority_classes)]
    
    # ADASYN: Similarly generate oversampled data and filter for minority classes.
    adasyn = ADASYN(random_state=42)
    X_adasyn, y_adasyn = adasyn.fit_resample(X, y)
    synthetic_adasyn = pd.concat([pd.DataFrame(X_adasyn, columns=X.columns), pd.Series(y_adasyn, name="label")], axis=1)
    synthetic_adasyn_min = synthetic_adasyn[synthetic_adasyn["label"].isin(minority_classes)]
    
    print("After SMOTE, minority classes count:",
          Counter(synthetic_smote_min["label"]))
    print("After ADASYN, minority classes count:",
          Counter(synthetic_adasyn_min["label"]))
    
    return synthetic_smote_min, synthetic_adasyn_min

def perform_ctgan_augmentation(X, y, minority_classes, majority_count, ctgan_epochs=300):
    synthetic_list = []
    synthetic_labels = []
    
    # For each minority class, train CTGAN and generate samples up to the majority count.
    for cls in minority_classes:
        X_minority = X[y == cls]
        current_count = len(X_minority)
        samples_needed = majority_count - current_count
        if samples_needed <= 0:
            print(f"Class {cls} already has enough samples.")
            continue
        print(f"Training CTGAN for class '{cls}': current count={current_count}, generating {samples_needed} synthetic samples.")
        
        # Initialize and train CTGAN. If your minority set has discrete columns,
        # provide a list of those column names.
        ctgan = CTGANSynthesizer(epochs=ctgan_epochs, random_state=42)
        ctgan.fit(X_minority, discrete_columns=[])  # Adjust discrete_columns as needed.
        
        # Generate synthetic samples.
        X_ctgan = ctgan.sample(samples_needed)
        synthetic_list.append(X_ctgan)
        synthetic_labels.extend([cls] * len(X_ctgan))
    
    if synthetic_list:
        X_ctgan_all = pd.concat(synthetic_list, axis=0)
        y_ctgan_all = pd.Series(synthetic_labels, name="label")
        synthetic_ctgan = pd.concat([X_ctgan_all, y_ctgan_all], axis=1)
        print("After CTGAN, generated samples count:",
              Counter(synthetic_ctgan["label"]))
    else:
        synthetic_ctgan = pd.DataFrame(columns=list(X.columns) + ["label"])
    
    return synthetic_ctgan

def ensemble_augmentation(input_file="preprocessed_dataset.csv", output_file="augmented_dataset.csv"):
    # Load data.
    df = load_dataset(input_file)
    X = df.drop("label", axis=1)
    y = df["label"]
    
    # Identify majority and minority classes.
    dist = compute_class_distribution(y)
    majority_class = dist.most_common(1)[0][0]
    minority_classes = [cls for cls in np.unique(y) if cls != majority_class]
    print("Majority class:", majority_class)
    print("Minority classes:", minority_classes)
    
    # Augment using SMOTE and ADASYN.
    synthetic_smote, synthetic_adasyn = perform_smote_adasyn(X, y, minority_classes)
    
    # Use CTGAN to further augment minority classes to match the majority count.
    majority_count = dist[majority_class]
    synthetic_ctgan = perform_ctgan_augmentation(X, y, minority_classes, majority_count, ctgan_epochs=300)
    
    # Combine synthetic samples from all methods.
    ensemble_synthetic = pd.concat([synthetic_smote, synthetic_adasyn, synthetic_ctgan], axis=0)
    # Optionally remove duplicates.
    ensemble_synthetic = ensemble_synthetic.drop_duplicates().reset_index(drop=True)
    
    print("Combined synthetic minority samples distribution:", Counter(ensemble_synthetic["label"]))
    
    # Merge with the original dataset.
    df_augmented = pd.concat([df, ensemble_synthetic], axis=0).reset_index(drop=True)
    print("Augmented dataset class distribution:", Counter(df_augmented["label"]))
    
    # Save the augmented dataset.
    df_augmented.to_csv(output_file, index=False)
    print(f"Augmented dataset saved to {output_file}")

if __name__ == "__main__":
    ensemble_augmentation()
