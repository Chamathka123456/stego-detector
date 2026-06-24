from PIL import Image
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import pickle
import os
from typing import List, Tuple


MODEL_PATH = os.path.join(os.path.dirname(__file__), 'stego_model.pkl')


def extract_features(image_path: str) -> np.ndarray:
    img = Image.open(image_path).convert('L')
    pixels = np.array(img).flatten().astype(int)

    hist = np.bincount(pixels, minlength=256).astype(float)
    hist_norm = hist / hist.sum()

    even = hist[0::2]
    odd = hist[1::2]
    pair_diffs = np.abs(even - odd)

    lsb_bits = pixels & 1
    lsb_mean = lsb_bits.mean()
    lsb_std = lsb_bits.std()
    lsb_runs = np.sum(np.diff(lsb_bits) != 0)

    channel_r = np.array(Image.open(image_path).convert('RGB'))[:, :, 0].flatten()
    channel_g = np.array(Image.open(image_path).convert('RGB'))[:, :, 1].flatten()
    channel_b = np.array(Image.open(image_path).convert('RGB'))[:, :, 2].flatten()

    r_lsb = (channel_r & 1).mean()
    g_lsb = (channel_g & 1).mean()
    b_lsb = (channel_b & 1).mean()

    features = np.concatenate([
        hist_norm,
        pair_diffs / (pair_diffs.sum() + 1e-6),
        [lsb_mean, lsb_std, lsb_runs / len(lsb_bits), r_lsb, g_lsb, b_lsb]
    ])

    return features


def build_training_data(clean_dir: str, stego_dir: str) -> Tuple[np.ndarray, np.ndarray]:
    X, y = [], []

    for fname in os.listdir(clean_dir):
        if fname.lower().endswith(('.png', '.bmp', '.jpg', '.jpeg')):
            try:
                features = extract_features(os.path.join(clean_dir, fname))
                X.append(features)
                y.append(0)
            except Exception as e:
                print(f"[!] Skipping {fname}: {e}")

    for fname in os.listdir(stego_dir):
        if fname.lower().endswith(('.png', '.bmp', '.jpg', '.jpeg')):
            try:
                features = extract_features(os.path.join(stego_dir, fname))
                X.append(features)
                y.append(1)
            except Exception as e:
                print(f"[!] Skipping {fname}: {e}")

    return np.array(X), np.array(y)


def train_model(clean_dir: str, stego_dir: str) -> RandomForestClassifier:
    print("[*] Extracting features from training images...")
    X, y = build_training_data(clean_dir, stego_dir)

    if len(X) < 10:
        raise ValueError(f"Need at least 10 images total, found {len(X)}")

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    clf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    print("\n[+] Training complete. Evaluation on test set:")
    print(classification_report(y_test, y_pred, target_names=['Clean', 'Stego']))

    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(clf, f)
    print(f"[+] Model saved → {MODEL_PATH}")

    return clf


def predict(image_path: str) -> dict:
    if not os.path.exists(MODEL_PATH):
        return {"error": "No trained model found. Run train first.", "ml_suspicious": None}

    with open(MODEL_PATH, 'rb') as f:
        clf = pickle.load(f)

    features = extract_features(image_path).reshape(1, -1)
    prediction = clf.predict(features)[0]
    proba = clf.predict_proba(features)[0]

    return {
        "ml_prediction": "stego" if prediction == 1 else "clean",
        "ml_confidence_pct": round(float(proba[prediction]) * 100, 2),
        "ml_suspicious": bool(prediction == 1)
    }


if __name__ == '__main__':
    import sys
    import json

    if len(sys.argv) < 2:
        print("Usage:")
        print("  Train:   python ml_detector.py train <clean_dir> <stego_dir>")
        print("  Predict: python ml_detector.py predict <image>")
        sys.exit(1)

    mode = sys.argv[1]

    if mode == 'train':
        train_model(sys.argv[2], sys.argv[3])
    elif mode == 'predict':
        print(json.dumps(predict(sys.argv[2]), indent=2))
