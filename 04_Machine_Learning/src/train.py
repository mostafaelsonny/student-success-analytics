"""
Model Training and Cross-Validation Pipeline with GroupKFold
"""
import os
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, recall_score, precision_score, f1_score
from lightgbm import LGBMClassifier

def train_early_warning_model(X: pd.DataFrame, y: pd.Series, groups: pd.Series, model_save_path: str = "models/early_warning_model.joblib"):
    """
    Trains an early warning classifier preventing student identity leakage across folds.
    """
    gkf = GroupKFold(n_splits=5)
    oof_preds = np.zeros(len(y))
    
    params = {
        'n_estimators': 300,
        'learning_rate': 0.03,
        'max_depth': 6,
        'num_leaves': 31,
        'class_weight': 'balanced',
        'random_state': 42,
        'verbose': -1
    }
    
    models = []
    for fold, (train_idx, val_idx) in enumerate(gkf.split(X, y, groups=groups)):
        X_tr, y_tr = X.iloc[train_idx], y.iloc[train_idx]
        X_va, y_va = X.iloc[val_idx], y.iloc[val_idx]
        
        clf = LGBMClassifier(**params)
        clf.fit(X_tr, y_tr)
        
        val_probs = clf.predict_proba(X_va)[:, 1]
        oof_preds[val_idx] = val_probs
        models.append(clf)
    
    cv_auc = roc_auc_score(y, oof_preds)
    # Tuned threshold focusing on high Recall for at-risk students
    preds_binary = (oof_preds >= 0.40).astype(int)
    cv_recall = recall_score(y, preds_binary)
    cv_precision = precision_score(y, preds_binary)
    
    print(f"=== OOF Evaluation Results ===")
    print(f"AUC-ROC:   {cv_auc:.4f}")
    print(f"Recall:    {cv_recall:.4f}")
    print(f"Precision: {cv_precision:.4f}")
    
    # Save the final best model
    os.makedirs(os.path.dirname(model_save_path), exist_ok=True)
    joblib.dump(models[0], model_save_path)
    print(f"Model saved to: {model_save_path}")
    return models[0], cv_auc, cv_recall

if __name__ == "__main__":
    print("Training script ready. Run via Jupyter Notebook or CLI.")
