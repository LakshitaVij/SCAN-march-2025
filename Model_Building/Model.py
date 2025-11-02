import os
import pandas as pd
import numpy as np
from collections import Counter
import matplotlib.pyplot as plt
import seaborn as sns
import warnings
warnings.filterwarnings("ignore")

# scikit-learn components
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (classification_report, confusion_matrix, accuracy_score, 
                             precision_score, recall_score, f1_score,
                             silhouette_score, adjusted_rand_score, normalized_mutual_info_score)
from sklearn.linear_model import LogisticRegression
from sklearn.cluster import KMeans
from sklearn.manifold import TSNE
from scipy.stats import entropy

# PyTorch components
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader

# CTGAN for GAN-based augmentation
from ctgan import CTGAN

# For TabNet
from pytorch_tabnet.tab_model import TabNetClassifier

# For SHAP (install with: pip install shap)
import shap
import torch.nn.functional as F

##############################################
# Utility: Merge One-Hot Target Columns if Needed
##############################################
def merge_target_columns(df):
    target_columns = ["label_Alzheimer's", "label_Healthy", "label_Parkinson"]
    if all(col in df.columns for col in target_columns):
        def get_label(row):
            values = row[target_columns].values
            idx = np.argmax(values)
            return ["Alzheimer's", "Healthy", "Parkinson"][idx]
        df["Label"] = df.apply(get_label, axis=1)
        df = df.drop(columns=target_columns)
    return df

##############################################
# STEP 0. Data Loading & Preprocessing
##############################################
def load_dataset(target_col="Label"):
    df = pd.read_csv("preprocessed_dataset.csv")
    if target_col not in df.columns:
        df = merge_target_columns(df)
    if target_col not in df.columns:
        raise KeyError(f"Target column '{target_col}' not found. Available columns: {df.columns.tolist()}")
    df[target_col] = df[target_col].astype(str).str.strip()
    df = df[~df[target_col].str.lower().isin(["nan", ""])]
    for col in df.drop(target_col, axis=1).columns:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(df[col].mean())
    print("Final dataset shape:", df.shape)
    print("Original dataset class distribution:", Counter(df[target_col]))
    return df

##############################################
# STEP A. Manual Fill for Minority Classes (to at least 16 points)
##############################################
def manual_fill_minority(df, min_count=16, target_col="Label"):
    augmented = []
    features = df.drop(target_col, axis=1).columns
    for cls in df[target_col].unique():
        subset = df[df[target_col] == cls].copy()
        if len(subset) < min_count:
            needed = min_count - len(subset)
            mean_vals = subset[features].mean() if len(subset) > 0 else df[features].mean()
            new_rows = pd.DataFrame([mean_vals + np.random.normal(0, 0.001, size=len(mean_vals)) for _ in range(needed)], columns=features)
            new_rows[target_col] = cls
            subset = pd.concat([subset, new_rows], ignore_index=True)
        augmented.append(subset)
    result = pd.concat(augmented, ignore_index=True)
    print("After manual fill, class distribution:", Counter(result[target_col]))
    return result

##############################################
# STEP B. Statistical Augmentation (Gaussian)
##############################################
def augmentation_gaussian(df, class_label, target_count, target_col="Label"):
    subset = df[df[target_col] == class_label].drop(target_col, axis=1)
    X = subset.values.astype(float)
    n_samples, n_features = X.shape
    try:
        if n_samples > 1:
            cov = np.cov(X, rowvar=False) + np.eye(n_features)*1e-6
            mean = np.mean(X, axis=0)
            synth = np.random.multivariate_normal(mean, cov, size=target_count)
        else:
            synth = np.array([np.random.normal(X[0,i], 1e-3) for i in range(n_features)]).reshape(1,-1)
            synth = np.repeat(synth, target_count, axis=0)
    except Exception as e:
        print(f"Gaussian augmentation error for {class_label}: {e}")
        synth = np.repeat(np.mean(X, axis=0).reshape(1,-1), target_count, axis=0)
    df_syn = pd.DataFrame(synth, columns=subset.columns)
    df_syn[target_col] = class_label
    return df_syn

def statistical_augmentation_for_each_class(df, num_points=100, target_col="Label"):
    aug = [augmentation_gaussian(df, cls, num_points, target_col) for cls in df[target_col].unique()]
    return pd.concat(aug, ignore_index=True)

##############################################
# STEP C. GAN Augmentation for Each Class
##############################################
def gan_augmentation_for_each_class(df, num_points=500, target_col="Label"):
    aug = []
    for cls in df[target_col].unique():
        subset = df[df[target_col] == cls].drop(target_col, axis=1)
        if subset.shape[0] < 2:
            continue
        model = CTGAN(epochs=300)
        model.fit(subset)
        gan_samples = model.sample(num_points)
        gan_samples[target_col] = cls
        aug.append(gan_samples)
    return pd.concat(aug, ignore_index=True) if aug else pd.DataFrame(columns=df.columns)

##############################################
# STEP D. Final Augmentation Pipeline
##############################################
def build_final_augmented_dataset_custom(df, target_col="Label"):
    df_manual = manual_fill_minority(df, min_count=16, target_col=target_col)
    df_stat = statistical_augmentation_for_each_class(df_manual, num_points=100, target_col=target_col)
    df_gan = gan_augmentation_for_each_class(df_manual, num_points=500, target_col=target_col)
    df_final = pd.concat([df_manual, df_stat, df_gan], ignore_index=True)
    print("Final augmented dataset shape:", df_final.shape)
    print("Final augmented dataset class distribution:", Counter(df_final[target_col]))
    df_final.to_csv("final_augmented_dataset_custom.csv", index=False)
    return df_final

##############################################
# STEP E. K-Fold CV for Augmentation Quality
##############################################
def evaluate_augmented_cv(df_aug, n_splits=5, target_col="Label"):
    features = [col for col in df_aug.columns if col != target_col]
    X = df_aug[features].values.astype(float)
    y = df_aug[target_col].values
    X_scaled = StandardScaler().fit_transform(X)
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
    scores = []
    for C in [0.01, 0.1, 1, 10, 100]:
        fold_scores = []
        for train_idx, test_idx in skf.split(X_scaled, y):
            clf = LogisticRegression(max_iter=1000, C=C, random_state=42)
            clf.fit(X_scaled[train_idx], y[train_idx])
            fold_scores.append(clf.score(X_scaled[test_idx], y[test_idx]))
        scores.append(np.mean(fold_scores))
    best_score = np.max(scores)
    best_C = [0.01, 0.1, 1, 10, 100][np.argmax(scores)]
    print(f"Best CV score {best_score:.4f} obtained with C={best_C}")
    return best_score

##############################################
# STEP F. Data Splitting & Scaling
##############################################
def split_and_scale_data(df, test_size=0.3, random_state=42, target_col="Label"):
    X = df.drop(target_col, axis=1)
    y = df[target_col]
    X_scaled = StandardScaler().fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, stratify=y, test_size=test_size, random_state=random_state)
    print("Train set class distribution:", Counter(y_train))
    print("Test set class distribution:", Counter(y_test))
    return X_train, X_test, y_train, y_test, X.columns.tolist()

##############################################
# STEP G. PyTorch Dataset Definition
##############################################
class TabularDataset(Dataset):
    def __init__(self, X, y):
        self.X = torch.tensor(X, dtype=torch.float32)
        unique_labels = np.unique(y)
        self.label_map = {label: idx for idx, label in enumerate(unique_labels)}
        self.y = torch.tensor([self.label_map[label] for label in y], dtype=torch.long)
    def __len__(self):
        return len(self.X)
    def __getitem__(self, idx):
        return self.X[idx], self.y[idx]

##############################################
# STEP H. Model Definitions: FT-Transformer and TabNet
##############################################
class FTTransformerModule(nn.Module):
    def __init__(self, input_dim, embed_dim=64, num_heads=4, num_layers=3, num_classes=3, dropout=0.2):
        super(FTTransformerModule, self).__init__()
        self.embedding_layer = nn.Linear(1, embed_dim)
        self.positional_embeddings = nn.Parameter(torch.zeros(1, input_dim, embed_dim))
        self.dropout = nn.Dropout(dropout)
        encoder_layer = nn.TransformerEncoderLayer(d_model=embed_dim, nhead=num_heads, dropout=dropout, activation="gelu")
        self.transformer_encoder = nn.TransformerEncoder(encoder_layer, num_layers=num_layers)
        self.classifier = nn.Sequential(nn.LayerNorm(embed_dim), nn.Linear(embed_dim, num_classes))
    def forward(self, x):
        x = x.unsqueeze(-1)
        x = self.embedding_layer(x)
        x = x + self.positional_embeddings
        x = self.dropout(x)
        x = x.permute(1, 0, 2)
        x = self.transformer_encoder(x)
        x = x.permute(1, 0, 2).mean(dim=1)
        x = self.dropout(x)
        logits = self.classifier(x)
        return logits

def build_tabnet_model(input_dim, num_classes):
    return TabNetClassifier(n_d=input_dim, n_a=input_dim, n_steps=3, gamma=1.3,
                             n_independent=2, n_shared=2, seed=42, momentum=0.3,
                             lambda_sparse=1e-3, optimizer_fn=torch.optim.Adam,
                             optimizer_params=dict(lr=2e-3, weight_decay=1e-5))

##############################################
# STEP I. Model Training with Early Stopping & Cosine Annealing
##############################################
def train_model(model, train_loader, val_loader, criterion, optimizer, num_epochs=200, device="cpu", patience=20):
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=num_epochs)
    best_val_loss = float('inf')
    best_state = None
    for epoch in range(num_epochs):
        model.train()
        total_loss = 0.0
        for X_batch, y_batch in train_loader:
            X_batch, y_batch = X_batch.to(device), y_batch.to(device)
            optimizer.zero_grad()
            loss = criterion(model(X_batch), y_batch)
            loss.backward()
            optimizer.step()
            total_loss += loss.item() * X_batch.size(0)
        scheduler.step()
        train_loss = total_loss / len(train_loader.dataset)
        
        model.eval()
        total_val_loss = 0.0
        with torch.no_grad():
            for X_batch, y_batch in val_loader:
                X_batch, y_batch = X_batch.to(device), y_batch.to(device)
                total_val_loss += criterion(model(X_batch), y_batch).item() * X_batch.size(0)
        val_loss = total_val_loss / len(val_loader.dataset)
        print(f"Epoch {epoch+1}: Train Loss = {train_loss:.4f}, Val Loss = {val_loss:.4f}")
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            best_state = model.state_dict()
        else:
            patience -= 1
            if patience <= 0:
                print("Early stopping triggered.")
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    return model

##############################################
# STEP J. SHAP Explanation for FT-Transformer
##############################################
def explain_ft_transformer_shap(ft_model, X_sample, feature_names, device="cpu"):
    ft_model.eval()
    X_sample_tensor = torch.tensor(X_sample, dtype=torch.float32).to(device)
    background_tensor = torch.tensor(X_sample[:100], dtype=torch.float32).to(device)
    explainer = shap.DeepExplainer(ft_model, background_tensor)
    # Disable additivity check to bypass minor numerical issues.
    shap_vals = explainer.shap_values(X_sample_tensor, check_additivity=False)
    for c in range(len(shap_vals)):
        shap.summary_plot(shap_vals[c], X_sample, feature_names=feature_names, show=True)
    # For a given class c, a local linear approximation is:
    # z_c(x) ≈ base_value_c + Σ_i φ_{i,c}(x)*x_i, and then applying softmax.

##############################################
# STEP K. Logistic Regression Proxy for Feature Importance & Equation Fitting
##############################################
def plot_feature_importance_logreg(X, y, feature_names, top_n=10):
    model = LogisticRegression(max_iter=1000, C=0.01, random_state=42)
    model.fit(X, y)
    for i, cls in enumerate(model.classes_):
        coef = model.coef_[i]
        indices = np.argsort(np.abs(coef))[::-1][:top_n]
        top_feats = [feature_names[j] for j in indices]
        top_coefs = coef[indices]
        plt.figure(figsize=(10, 5))
        plt.bar(range(top_n), top_coefs, align='center')
        plt.xticks(range(top_n), top_feats, rotation=45, ha='right')
        title_text = rf"Top {top_n} Features for '{cls}'" + "\n" + \
                     rf"$P(y={cls}|x)=\frac{{1}}{{2}}\left(P_{{FT}}(y={cls}|x)+P_{{TabNet}}(y={cls}|x)\right)$"
        plt.title(title_text)
        plt.xlabel("Feature")
        plt.ylabel("Coefficient")
        plt.tight_layout()
        plt.show()
        
    # --- New part: Print logistic regression equations ---
    print("Logistic Regression Equations:")
    intercepts = model.intercept_
    coefs = model.coef_
    for idx, cls in enumerate(model.classes_):
        eq_terms = [f"({coef:.4f}*{feat})" for coef, feat in zip(coefs[idx], feature_names)]
        equation = " + ".join(eq_terms) + f" + ({intercepts[idx]:.4f})"
        print(f"For class '{cls}': logit = {equation}")

def plot_decision_boundary_logreg(X, y, feature_names, feat_idx=(0,1), resolution=100):
    # This visualization considers only two selected features for demonstration.
    # Other features are set to their mean values.
    x1_idx, x2_idx = feat_idx
    f1, f2 = feature_names[x1_idx], feature_names[x2_idx]
    
    # Convert string labels to numeric values.
    y_numeric, _ = pd.factorize(y)
    
    # Use logistic regression for decision boundary on selected features.
    model = LogisticRegression(max_iter=1000, C=0.01, random_state=42)
    # Use only the two features for model fitting.
    X_selected = X[:, [x1_idx, x2_idx]]
    model.fit(X_selected, y_numeric)
    
    x_min, x_max = X_selected[:, 0].min() - 1, X_selected[:, 0].max() + 1
    y_min, y_max = X_selected[:, 1].min() - 1, X_selected[:, 1].max() + 1
    xx, yy = np.meshgrid(np.linspace(x_min, x_max, resolution), np.linspace(y_min, y_max, resolution))
    grid = np.c_[xx.ravel(), yy.ravel()]
    
    Z = model.predict(grid)
    Z = Z.reshape(xx.shape)
    
    plt.contourf(xx, yy, Z, alpha=0.3, cmap='RdBu')
    plt.scatter(X_selected[:, 0], X_selected[:, 1], c=y_numeric, edgecolors='k', cmap='RdBu')
    plt.xlabel(f1)
    plt.ylabel(f2)
    plt.title("Decision Boundary (Logistic Regression on Selected Features)")
    plt.show()

##############################################
# UPGRADE 1: Predict Sample Probability Functions
##############################################
def predict_sample_probability_ft(sample, ft_model, device="cpu"):
    ft_model.eval()
    sample_tensor = torch.tensor(sample, dtype=torch.float32).to(device)
    sample_tensor = sample_tensor.unsqueeze(0)  # add batch dimension
    logits = ft_model(sample_tensor)
    probabilities = F.softmax(logits, dim=1).detach().cpu().numpy()[0]
    return probabilities

def ensemble_sample_probability(sample, ft_model, tabnet_model, device="cpu"):
    ft_probs = predict_sample_probability_ft(sample, ft_model, device=device)
    tabnet_probs = tabnet_model.predict_proba(sample.reshape(1, -1))[0]
    ensemble_probs = (ft_probs + tabnet_probs) / 2.0
    return ensemble_probs

##############################################
# UPGRADE 3: Clustering and Dimensionality Reduction Evaluation
##############################################
def evaluate_clustering(X_test, y_test):
    # Clustering on original test features
    kmeans = KMeans(n_clusters=len(np.unique(y_test)), random_state=42)
    cluster_labels = kmeans.fit_predict(X_test)
    sil_score = silhouette_score(X_test, cluster_labels)
    ari = adjusted_rand_score(pd.factorize(y_test)[0], cluster_labels)
    nmi = normalized_mutual_info_score(pd.factorize(y_test)[0], cluster_labels)
    print("\nClustering Evaluation on Raw Test Features:")
    print(f"Silhouette Score: {sil_score:.4f}")
    print(f"Adjusted Rand Index: {ari:.4f}")
    print(f"Normalized Mutual Information: {nmi:.4f}")
    
    # t-SNE visualization of test set clustering
    tsne = TSNE(n_components=2, random_state=42)
    X_embedded = tsne.fit_transform(X_test)
    plt.figure(figsize=(8, 6))
    sns.scatterplot(x=X_embedded[:, 0], y=X_embedded[:, 1], hue=y_test, palette="deep", s=100)
    plt.title("t-SNE Visualization of Test Set Samples")
    plt.xlabel("Component 1")
    plt.ylabel("Component 2")
    plt.legend(title="Class")
    plt.show()
    
def extract_latent_features(ft_model, data_loader, device="cpu"):
    ft_model.eval()
    latent_features = []
    with torch.no_grad():
        for X_batch, _ in data_loader:
            X_batch = X_batch.to(device)
            # Capture the latent representation from FT-Transformer prior to final classifier.
            x = X_batch.unsqueeze(-1)
            x = ft_model.embedding_layer(x)
            x = x + ft_model.positional_embeddings
            x = ft_model.dropout(x)
            x = x.permute(1, 0, 2)
            x = ft_model.transformer_encoder(x)
            x = x.permute(1, 0, 2).mean(dim=1)
            latent_features.append(x.cpu().numpy())
    return np.concatenate(latent_features, axis=0)

##############################################
# NEW: Analyze and Print Ensemble Sample Probabilities for Ambiguous Cases
##############################################
def analyze_sample_probabilities(X_test, ft_model, tabnet_model, device="cpu", n_samples=5):
    # Compute ensemble probabilities for all test samples.
    ensemble_probs_all = []
    for i, sample in enumerate(X_test):
        probs = ensemble_sample_probability(sample, ft_model, tabnet_model, device=device)
        ensemble_probs_all.append(probs)
    ensemble_probs_all = np.array(ensemble_probs_all)
    # Measure ambiguity as lower max probability (i.e., less confident predictions)
    max_probs = ensemble_probs_all.max(axis=1)
    # Get indices sorted by maximum probability (lowest first)
    ambiguous_indices = np.argsort(max_probs)
    print(f"\nShowing {n_samples} most ambiguous test samples (lowest max probability):")
    for idx in ambiguous_indices[:n_samples]:
        print(f"Sample index {idx}: Ensemble probabilities = {ensemble_probs_all[idx]}, max probability = {max_probs[idx]:.4f}")

##############################################
# STEP L. Main Pipeline: Augmentation, Model Training, Evaluation, and Visualization
##############################################
def main_pipeline():
    # Data Loading & Augmentation
    df = load_dataset(target_col="Label")
    df_manual = manual_fill_minority(df, min_count=16, target_col="Label")
    df_stat = statistical_augmentation_for_each_class(df_manual, num_points=100, target_col="Label")
    df_gan = gan_augmentation_for_each_class(df_manual, num_points=500, target_col="Label")
    df_final_aug = pd.concat([df_manual, df_stat, df_gan], ignore_index=True)
    print("Final augmented dataset shape:", df_final_aug.shape)
    print("Final augmented dataset class distribution:", Counter(df_final_aug["Label"]))
    df_final_aug.to_csv("final_augmented_dataset_custom.csv", index=False)
    
    cv_score = evaluate_augmented_cv(df_final_aug, n_splits=5, target_col="Label")
    print("K-fold CV accuracy of augmented data (best C):", cv_score)
    
    X_train, X_test, y_train, y_test, feature_names = split_and_scale_data(df_final_aug, test_size=0.3, random_state=42, target_col="Label")
    
    # Visualize feature importance and logistic regression equations.
    plot_feature_importance_logreg(X_train, y_train, feature_names, top_n=10)
    # Optionally, visualize decision boundary for first two features.
    if X_train.shape[1] >= 2:
        plot_decision_boundary_logreg(X_train, y_train, feature_names, feat_idx=(0,1))
    
    # UPGRADE 1: Predict sample probability for one sample (example using test sample)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    
    # Build PyTorch datasets & DataLoaders
    train_dataset = TabularDataset(X_train, y_train)
    test_dataset = TabularDataset(X_test, y_test)
    train_loader = DataLoader(train_dataset, batch_size=64, shuffle=True)
    val_loader = DataLoader(test_dataset, batch_size=64, shuffle=False)
    
    # Build models: FT-Transformer and TabNet
    num_classes = len(np.unique(y_train))
    input_dim = X_train.shape[1]
    ft_model = FTTransformerModule(input_dim=input_dim, embed_dim=64, num_heads=4, num_layers=3,
                                   num_classes=num_classes, dropout=0.2).to(device)
    tabnet_model = build_tabnet_model(input_dim, num_classes)
    
    # TabNet training
    label_map = {'Healthy': 0, 'Parkinson': 1, "Alzheimer's": 2}
    X_train_np = X_train
    y_train_np = np.array([label_map[lbl] for lbl in y_train])
    tabnet_model.fit(X_train_np, y_train_np, eval_set=[(X_train_np, y_train_np)],
                     max_epochs=50, patience=10, batch_size=64, virtual_batch_size=32, num_workers=0, drop_last=False)
    
    # Train FT-Transformer
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(ft_model.parameters(), lr=0.001, weight_decay=1e-5)
    ft_model = train_model(ft_model, train_loader, val_loader, criterion, optimizer, num_epochs=200, device=device, patience=20)
    
    # UPGRADE 1: Demonstrate prediction of sample probability
    sample = X_test[0]  # using first test sample for demonstration
    ft_probs = predict_sample_probability_ft(sample, ft_model, device=device)
    tabnet_probs = tabnet_model.predict_proba(sample.reshape(1, -1))[0]
    ens_probs = ensemble_sample_probability(sample, ft_model, tabnet_model, device=device)
    print("\nPrediction Probabilities for a sample:")
    print("FT-Transformer probabilities:", ft_probs)
    print("TabNet probabilities:", tabnet_probs)
    print("Ensemble probabilities:", ens_probs)
    
    # NEW: Analyze and print ensemble probability distributions for ambiguous samples.
    analyze_sample_probabilities(X_test, ft_model, tabnet_model, device=device, n_samples=5)
    
    # SHAP explanation for FT-Transformer on a subset
    X_sample = X_train[:200]
    print("Explaining FT-Transformer with SHAP...")
    explain_ft_transformer_shap(ft_model, X_sample, feature_names, device=device)
    
    # Ensemble Evaluation:
    def evaluate_model(model, loader, device="cpu"):
        model.eval()
        preds, targets = [], []
        with torch.no_grad():
            for X_batch, y_batch in loader:
                X_batch = X_batch.to(device)
                outputs = model(X_batch)
                _, p = torch.max(outputs, dim=1)
                preds.extend(p.cpu().numpy())
                targets.extend(y_batch.cpu().numpy())
        return np.array(preds), np.array(targets)
    
    ft_preds, test_targets = evaluate_model(ft_model, DataLoader(test_dataset, batch_size=64, shuffle=False), device=device)
    tabnet_probs_test = tabnet_model.predict_proba(X_test)
    tabnet_preds = np.argmax(tabnet_probs_test, axis=1)
    
    def preds_to_proba(preds, num_classes):
        proba = np.zeros((len(preds), num_classes))
        for i, p in enumerate(preds):
            proba[i, p] = 1
        return proba
    
    ft_proba = preds_to_proba(ft_preds, num_classes)
    ensemble_probs_full = (ft_proba + tabnet_probs_test) / 2.0
    ensemble_preds = np.argmax(ensemble_probs_full, axis=1)
    inv_label_map = {v: k for k, v in label_map.items()}
    ensemble_labels = np.array([inv_label_map[p] for p in ensemble_preds])
    
    print("\nFinal Ensemble Model Classification Report (Test Set):")
    real_labels = np.array([inv_label_map[int(x)] for x in test_targets])
    print(classification_report(real_labels, ensemble_labels))
    
    plt.figure(figsize=(8, 6))
    sns.heatmap(confusion_matrix(real_labels, ensemble_labels), annot=True, fmt="d", cmap="Blues")
    plt.xlabel("Predicted Label")
    plt.ylabel("True Label")
    plt.title("Final Ensemble Confusion Matrix (Test Set)")
    plt.tight_layout()
    plt.show()
    
    final_accuracy = accuracy_score(real_labels, ensemble_labels)
    final_precision = precision_score(real_labels, ensemble_labels, average='weighted')
    final_recall = recall_score(real_labels, ensemble_labels, average='weighted')
    final_f1 = f1_score(real_labels, ensemble_labels, average='weighted')
    
    print("Final Test Accuracy:", final_accuracy)
    print("Final Test Precision:", final_precision)
    print("Final Test Recall:", final_recall)
    print("Final Test F1 Score:", final_f1)
    
    torch.save(ft_model.state_dict(), "final_ft_transformer.pt")
    tabnet_model.save_model("final_tabnet")
    print("Final FT-Transformer model saved to 'final_ft_transformer.pt'")
    print("Final TabNet model saved to 'final_tabnet'.")
    
    # UPGRADE 3: Evaluate clustering performance on test data (raw features)
    evaluate_clustering(X_test, y_test)
    
    # UPGRADE 3: Evaluate clustering on latent features from FT-Transformer
    latent_test = extract_latent_features(ft_model, DataLoader(test_dataset, batch_size=64, shuffle=False), device=device)
    kmeans_latent = KMeans(n_clusters=len(np.unique(y_test)), random_state=42)
    latent_clusters = kmeans_latent.fit_predict(latent_test)
    sil_score_latent = silhouette_score(latent_test, latent_clusters)
    ari_latent = adjusted_rand_score(pd.factorize(y_test)[0], latent_clusters)
    nmi_latent = normalized_mutual_info_score(pd.factorize(y_test)[0], latent_clusters)
    print("\nClustering Evaluation on FT-Transformer Latent Features:")
    print(f"Silhouette Score on Latent Features: {sil_score_latent:.4f}")
    print(f"Adjusted Rand Index on Latent Features: {ari_latent:.4f}")
    print(f"Normalized Mutual Information on Latent Features: {nmi_latent:.4f}")

if __name__ == "__main__":
    torch.manual_seed(42)
    np.random.seed(42)
    main_pipeline()
