import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from src.utils.config import MODELS_DIR
from src.utils.logger import get_logger

logger = get_logger("ml_pipeline")
MODEL_PATH = MODELS_DIR / "random_forest_model.pkl"

def generate_synthetic_data(num_samples: int = 500) -> pd.DataFrame:
    """Generate realistic synthetic candidate matching scores for cold-start training."""
    np.random.seed(42)
    
    skills = np.random.uniform(30, 100, num_samples)
    experience = np.random.uniform(10, 100, num_samples)
    education = np.random.choice([30, 50, 70, 100], num_samples, p=[0.1, 0.2, 0.4, 0.3])
    certifications = np.random.uniform(0, 100, num_samples)
    cosine_sim = np.random.uniform(20, 95, num_samples)
    
    # Calculate weighted score (using project weights)
    weighted_score = (skills * 0.50) + (experience * 0.25) + (education * 0.15) + (certifications * 0.10)
    
    # Determine label (Shortlisted = 1, otherwise = 0)
    labels = np.where(weighted_score >= 70, 1, 0)
    
    # Inject noise (approx 8% of labels flipped to simulate manual review exceptions)
    noise_indices = np.random.choice(num_samples, int(num_samples * 0.08), replace=False)
    labels[noise_indices] = 1 - labels[noise_indices]
    
    data = pd.DataFrame({
        "skills_score": skills,
        "experience_score": experience,
        "education_score": education,
        "certification_score": certifications,
        "cosine_similarity": cosine_sim,
        "shortlisted": labels
    })
    
    return data

def train_model(custom_data: pd.DataFrame = None) -> dict:
    """
    Train a Random Forest Classifier to predict candidate suitability.
    Uses custom data (e.g. from DB) if provided, otherwise generates synthetic data.
    """
    if custom_data is not None and len(custom_data) >= 50:
        data = custom_data
        logger.info(f"Training ML model using {len(data)} rows of actual database records.")
    else:
        logger.info("Insufficient actual database records. Training ML model using synthetic candidate database.")
        data = generate_synthetic_data(500)
        
    X = data[["skills_score", "experience_score", "education_score", "certification_score", "cosine_similarity"]]
    y = data["shortlisted"]
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=6)
    model.fit(X_train, y_train)
    
    # Predictions
    preds = model.predict(X_test)
    
    # Metrics
    acc = accuracy_score(y_test, preds)
    prec = precision_score(y_test, preds)
    rec = recall_score(y_test, preds)
    f1 = f1_score(y_test, preds)
    cm = confusion_matrix(y_test, preds).tolist() # [[TN, FP], [FN, TP]]
    
    # Save model
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
        
    logger.info(f"Model saved to {MODEL_PATH}. Accuracy: {acc:.4f}")
    
    return {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1_score": f1,
        "confusion_matrix": cm
    }

def load_classifier() -> RandomForestClassifier | None:
    """Load the trained Random Forest Classifier."""
    if not MODEL_PATH.exists():
        logger.warning("No pre-trained model found. Initializing a default training session.")
        train_model()
        
    try:
        with open(MODEL_PATH, "rb") as f:
            model = pickle.load(f)
            return model
    except Exception as e:
        logger.error(f"Failed to load model: {str(e)}")
        return None

def predict_suitability(features: list[float] | dict) -> int:
    """
    Predict whether a candidate should be shortlisted (1) or not (0).
    Accepts raw list of features [skills, experience, education, certs, cosine_sim]
    or dict with matching keys.
    """
    model = load_classifier()
    if not model:
        logger.error("Could not load ML model classifier. Defaulting to 0 suitability.")
        return 0
        
    if isinstance(features, dict):
        feats = [
            features.get("skills_score", 0.0),
            features.get("experience_score", 0.0),
            features.get("education_score", 0.0),
            features.get("certification_score", 0.0),
            features.get("cosine_similarity", 0.0)
        ]
    else:
        feats = features
        
    feats_arr = np.array(feats).reshape(1, -1)
    try:
        pred = model.predict(feats_arr)
        return int(pred[0])
    except Exception as e:
        logger.error(f"Error predicting suitability: {str(e)}")
        return 0
