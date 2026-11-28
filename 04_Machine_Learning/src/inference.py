"""
Inference Script for Real-Time / Batch Student Risk Scoring
"""
import joblib
import pandas as pd

def score_student(features_dict: dict, model_path: str = "models/early_warning_model.joblib") -> dict:
    """
    Scores a single or batch student enrollment, returning probability and risk tier.
    """
    model = joblib.load(model_path)
    df = pd.DataFrame([features_dict])
    
    prob = model.predict_proba(df)[0, 1]
    
    if prob >= 0.70:
        tier = "Critical Risk"
    elif prob >= 0.40:
        tier = "Moderate Risk"
    else:
        tier = "Safe / Low Risk"
        
    return {
        "risk_probability": round(float(prob), 4),
        "risk_tier": tier,
        "requires_intervention": bool(prob >= 0.40)
    }
