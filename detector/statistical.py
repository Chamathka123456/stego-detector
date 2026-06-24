from PIL import Image
import numpy as np
from scipy.stats import chisquare
from typing import Dict


def chi_square_attack(image_path: str) -> Dict:
    img = Image.open(image_path).convert('L')
    pixels = np.array(img).flatten()

    observed = np.bincount(pixels, minlength=256).astype(float)
    pairs = observed.reshape(-1, 2)
    pair_means = pairs.mean(axis=1, keepdims=True) * np.ones((1, 2))

    pair_means_flat = pair_means.flatten()
    observed_flat = pairs.flatten()

    nonzero_mask = pair_means_flat > 0
    if nonzero_mask.sum() < 2:
        return {"chi2": 0, "p_value": 1.0, "suspicious": False, "note": "insufficient data"}

    chi2, p_value = chisquare(observed_flat[nonzero_mask], pair_means_flat[nonzero_mask])

    return {
        "chi2": round(float(chi2), 4),
        "p_value": round(float(p_value), 6),
        "suspicious": bool(p_value < 0.05),
        "confidence": "high" if p_value < 0.001 else "medium" if p_value < 0.05 else "low"
    }


def rs_analysis(image_path: str, group_size: int = 4) -> Dict:
    img = Image.open(image_path).convert('L')
    pixels = np.array(img, dtype=int).flatten()

    n = len(pixels) - (len(pixels) % group_size)
    pixels = pixels[:n]
    groups = pixels.reshape(-1, group_size)

    mask_pos = np.array([0, 1, 0, 1])
    mask_neg = np.array([1, 0, 1, 0])

    def smoothness(g):
        return np.sum(np.abs(np.diff(g.astype(int))))

    def flip_lsb(g, mask):
        return np.where(mask == 1, g ^ 1, g)

    R, S, R_, S_ = 0, 0, 0, 0
    total = len(groups)

    for g in groups:
        d = smoothness(g)

        gf = flip_lsb(g, mask_pos)
        df = smoothness(gf)
        if df > d: R += 1
        elif df < d: S += 1

        gn = flip_lsb(g, mask_neg)
        dn = smoothness(gn)
        if dn > d: R_ += 1
        elif dn < d: S_ += 1

    r = R / total
    s = S / total
    r_ = R_ / total
    s_ = S_ / total

    payload_estimate = abs(r - r_) / (2 * (r - r_ - s + s_)) if abs(r - r_ - s + s_) > 0.001 else 0.0
    payload_estimate = max(0.0, min(1.0, payload_estimate))

    return {
        "R": round(r, 4),
        "S": round(s, 4),
        "R_neg": round(r_, 4),
        "S_neg": round(s_, 4),
        "payload_estimate_pct": round(payload_estimate * 100, 2),
        "suspicious": bool(payload_estimate > 0.05)
    }


def histogram_analysis(image_path: str) -> Dict:
    img = Image.open(image_path).convert('L')
    pixels = np.array(img).flatten()
    hist = np.bincount(pixels, minlength=256).astype(float)

    even = hist[0::2]
    odd = hist[1::2]
    pair_diff = np.mean(np.abs(even - odd))

    regularity_score = 1.0 - (pair_diff / (hist.mean() + 1e-6))

    return {
        "mean_pair_diff": round(float(pair_diff), 4),
        "regularity_score": round(float(regularity_score), 4),
        "suspicious": bool(regularity_score > 0.85)
    }


if __name__ == '__main__':
    import sys
    import json
    if len(sys.argv) < 3:
        print("Usage: python statistical.py <method> <image>")
        print("Methods: chi, rs, hist, all")
        sys.exit(1)

    method = sys.argv[1]
    image = sys.argv[2]

    if method == 'chi':
        print(json.dumps(chi_square_attack(image), indent=2))
    elif method == 'rs':
        print(json.dumps(rs_analysis(image), indent=2))
    elif method == 'hist':
        print(json.dumps(histogram_analysis(image), indent=2))
    elif method == 'all':
        print("Chi-square:", json.dumps(chi_square_attack(image), indent=2))
        print("RS Analysis:", json.dumps(rs_analysis(image), indent=2))
        print("Histogram:", json.dumps(histogram_analysis(image), indent=2))
