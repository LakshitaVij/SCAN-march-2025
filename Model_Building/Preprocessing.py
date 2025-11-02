import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler

def remove_low_variability_columns(df, threshold=2, exclude_columns=None):
    """
    Drop columns that have threshold or fewer unique values.
    Columns listed in exclude_columns will not be dropped even if they have low variability.
    """
    if exclude_columns is None:
        exclude_columns = []
        
    unique_counts = df.nunique()
    # Identify columns that meet the low variability criterion but are not in the exclusion list.
    low_var_cols = unique_counts[(unique_counts <= threshold) & (~unique_counts.index.isin(exclude_columns))].index
    print("Dropping low-variability columns (excluding ", exclude_columns, "):", list(low_var_cols))
    return df.drop(columns=low_var_cols)

def impute_missing_values(df):
    """
    Impute missing values:
      - Numeric columns: median imputation.
      - Categorical columns: mode imputation.
    """
    numeric_cols = df.select_dtypes(include=["float64", "int64"]).columns
    categorical_cols = df.select_dtypes(include=["object"]).columns

    df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].median())
    
    for col in categorical_cols:
        if df[col].isnull().any():
            mode_value = df[col].mode()[0]
            df[col] = df[col].fillna(mode_value)
    
    return df

def clip_outliers(df, quantile_lower=0.01, quantile_upper=0.99):
    """
    Clip numeric columns to the specified quantile range to mitigate extreme outliers.
    """
    numeric_cols = df.select_dtypes(include=["float64", "int64"]).columns
    for col in numeric_cols:
        lower_bound = df[col].quantile(quantile_lower)
        upper_bound = df[col].quantile(quantile_upper)
        df[col] = np.clip(df[col], lower_bound, upper_bound)
    return df

def scale_numeric_data(df):
    """
    Scale numeric columns using StandardScaler (zero mean, unit variance).
    """
    numeric_cols = df.select_dtypes(include=["float64", "int64"]).columns
    scaler = StandardScaler()
    df[numeric_cols] = scaler.fit_transform(df[numeric_cols])
    return df

def encode_categorical_data(df, drop_first=False):
    """
    Encode categorical variables using one-hot encoding.
    By default, drop_first is set to False so that no category is lost;
    in particular, this preserves all labels (e.g., 'Healthy', 'Parkinson', 'Alzheimer\'s').
    """
    categorical_cols = df.select_dtypes(include=["object"]).columns
    if len(categorical_cols) > 0:
        df = pd.get_dummies(df, columns=categorical_cols, drop_first=drop_first)
    return df

def preprocess_dataset(input_file="master_dataset.csv", output_file="preprocessed_dataset.csv"):
    # Load the dataset
    try:
        df = pd.read_csv(input_file)
        print(f"Dataset loaded successfully from {input_file}")
    except FileNotFoundError:
        print(f"Error: The file {input_file} was not found.")
        return

    # Specify the target/label column to exclude from dropping due to low variability.
    target_columns = ["label"]

    # Step 1: Remove columns with low variability (excluding the target column)
    df = remove_low_variability_columns(df, threshold=2, exclude_columns=target_columns)

    # Step 2: Impute missing values for numeric and categorical columns
    df = impute_missing_values(df)

    # Step 3: Clip outliers in numeric columns using quantile clipping
    df = clip_outliers(df, quantile_lower=0.01, quantile_upper=0.99)

    # Step 4: Scale numeric columns
    df = scale_numeric_data(df)

    # Step 5: Encode categorical variables.
    # For all categorical columns, we leave drop_first as False so that all labels (e.g., Alzheimer’s) are preserved.
    df = encode_categorical_data(df, drop_first=False)

    # Save the preprocessed dataset to CSV
    df.to_csv(output_file, index=False)
    print(f"Preprocessed dataset saved to {output_file}")

if __name__ == "__main__":
    preprocess_dataset()
