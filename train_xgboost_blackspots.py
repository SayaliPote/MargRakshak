"""MargRakshak AI — XGBoost Accident Risk Model Training Script.
Trains on the 80 Blackspots locations dataset (`blackspots_80.csv`).
Usage:
    python train_xgboost_blackspots.py
"""
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix

try:
    import xgboost as xgb
    XGB_AVAILABLE = True
except ImportError:
    XGB_AVAILABLE = False
    print("XGBoost is not installed! Run: pip install xgboost")


def train_model():
    # 1. Locate CSV dataset
    csv_candidates = [
        "blackspots_80.csv",
        os.path.join("BackEnd", "blackspots_80.csv"),
        os.path.join("FrontEnd", "src", "data", "Blackspot_Data 80.csv"),
    ]
    csv_file = None
    for c in csv_candidates:
        if os.path.exists(c):
            csv_file = c
            break

    if not csv_file:
        raise FileNotFoundError("Could not find blackspots_80.csv dataset!")

    print(f"[1/5] Loading blackspots dataset from: {csv_file}")
    df = pd.read_csv(csv_file)
    print(f"      Loaded {len(df)} locations across {len(df.columns)} features.")

    # 2. Preprocess & Feature Engineering
    print("[2/5] Engineering features and encoding variables...")
    data = df.copy()

    # Binary indicators
    data["Missing Signage"] = (
        data["Missing Signage"].astype(str).str.strip().str.upper().map({"YES": 1, "NO": 0}).fillna(0)
    )
    data["Fog/Dust Hazard"] = (
        data["Fog/Dust Hazard"].astype(str).str.strip().str.upper().map({"YES": 1, "NO": 0}).fillna(0)
    )

    # Categorical columns to encode
    cat_cols = [
        "Road Class", "Peak Time", "Peak Day", "Season",
        "Collision Type", "Pavement", "Street Light", "Visibility", "Crash Cause"
    ]

    encoders = {}
    for col in cat_cols:
        le = LabelEncoder()
        data[col] = le.fit_transform(data[col].astype(str).str.strip())
        encoders[col] = le

    # Target Mapping
    target_mapping = {"Low": 0, "Medium": 1, "High": 2}
    data["Target"] = data["Risk Level"].astype(str).str.strip().str.title().map(target_mapping)
    data = data.dropna(subset=["Target"])

    feature_columns = [
        "Latitude", "Longitude", "Total Crashes", "Fatal", "Injuries",
        "Road Class", "Peak Time", "Peak Day", "Season", "Collision Type",
        "Pavement", "Street Light", "Visibility", "Fog/Dust Hazard", "Missing Signage", "Crash Cause"
    ]

    X = data[feature_columns]
    y = data["Target"].astype(int)

    # 3. Train-Test Split
    print("[3/5] Performing stratified train/test split (75% / 25%)...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    # 4. Train XGBoost Model
    print("[4/5] Training XGBoost multi-class risk classifier...")
    if not XGB_AVAILABLE:
        from sklearn.ensemble import RandomForestClassifier
        print("      Falling back to RandomForestClassifier...")
        model = RandomForestClassifier(n_estimators=100, max_depth=5, random_state=42)
        model.fit(X_train, y_train)
        algo_name = "Random Forest"
    else:
        model = xgb.XGBClassifier(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            objective="multi:softprob",
            num_class=3,
            eval_metric="mlogloss",
            random_state=42,
        )
        model.fit(X_train, y_train)
        algo_name = "XGBoost"

    # Evaluation
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\n==================================================")
    print(f"   Model Training Complete ({algo_name})")
    print(f"   Evaluation Accuracy: {acc * 100:.2f}%")
    print(f"==================================================")
    print(classification_report(y_test, y_pred, target_names=["Low", "Medium", "High"]))

    # 5. Persist model bundle
    print("[5/5] Exporting model bundle for MargRakshak application...")
    bundle = {
        "classifier": model,
        "encoders": encoders,
        "feature_columns": feature_columns,
        "target_mapping": target_mapping,
        "algorithm": algo_name,
    }

    out_dir = os.path.join("BackEnd", "app", "ml", "risk_model")
    os.makedirs(out_dir, exist_ok=True)
    target_path = os.path.join(out_dir, "risk_model.joblib")
    joblib.dump(bundle, target_path)
    joblib.dump(bundle, "xgboost_blackspot_model.joblib")

    print(f"✓ Saved to {target_path}")
    print(f"✓ Saved to ./xgboost_blackspot_model.joblib\n")


if __name__ == "__main__":
    train_model()

