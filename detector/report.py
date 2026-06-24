import os
import sys
import json
from datetime import datetime
from PIL import Image
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from lsb_analysis import extract_lsb_plane
from statistical import chi_square_attack, rs_analysis, histogram_analysis
from ml_detector import predict


def analyse(image_path: str, output_dir: str = None, verbose: bool = True) -> dict:
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")

    img = Image.open(image_path)
    width, height = img.size
    mode = img.mode
    file_size = os.path.getsize(image_path)

    chi = chi_square_attack(image_path)
    rs = rs_analysis(image_path)
    hist = histogram_analysis(image_path)
    ml = predict(image_path)

    detectors_triggered = sum([
        chi.get('suspicious', False),
        rs.get('suspicious', False),
        hist.get('suspicious', False),
        ml.get('ml_suspicious') or False,
    ])

    if detectors_triggered == 0:
        verdict = "CLEAN"
        risk = "none"
    elif detectors_triggered == 1:
        verdict = "LOW SUSPICION"
        risk = "low"
    elif detectors_triggered == 2:
        verdict = "SUSPICIOUS"
        risk = "medium"
    else:
        verdict = "HIDDEN DATA LIKELY PRESENT"
        risk = "high"

    report = {
        "timestamp": datetime.now().isoformat(),
        "file": {
            "path": image_path,
            "size_bytes": file_size,
            "dimensions": f"{width}x{height}",
            "mode": mode,
            "max_lsb_capacity_bytes": (width * height * 3) // 8
        },
        "analysis": {
            "chi_square": chi,
            "rs_analysis": rs,
            "histogram": hist,
            "ml_detector": ml,
        },
        "summary": {
            "detectors_triggered": detectors_triggered,
            "total_detectors": 4,
            "verdict": verdict,
            "risk_level": risk,
        }
    }

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        lsb_out = os.path.join(output_dir, "lsb_plane.png")
        extract_lsb_plane(image_path, lsb_out)
        report["lsb_plane_path"] = lsb_out

        report_out = os.path.join(output_dir, "report.json")
        with open(report_out, 'w') as f:
            json.dump(report, f, indent=2)
        report["report_path"] = report_out

    if verbose:
        print(f"\n{'='*52}")
        print(f"  STEGANOGRAPHY ANALYSIS REPORT")
        print(f"{'='*52}")
        print(f"  File     : {image_path}")
        print(f"  Size     : {file_size} bytes  |  {width}x{height}  |  {mode}")
        print(f"  Capacity : {report['file']['max_lsb_capacity_bytes']} bytes (LSB max)")
        print(f"{'='*52}")
        print(f"  Chi-square p={chi['p_value']}  [{chi['confidence'].upper()}]  {'[!]' if chi['suspicious'] else '[ ]'}")
        print(f"  RS analysis  payload~{rs['payload_estimate_pct']}%        {'[!]' if rs['suspicious'] else '[ ]'}")
        print(f"  Histogram    regularity={hist['regularity_score']}  {'[!]' if hist['suspicious'] else '[ ]'}")
        if ml.get('ml_suspicious') is not None:
            print(f"  ML model     {ml['ml_prediction']} ({ml['ml_confidence_pct']}%)  {'[!]' if ml['ml_suspicious'] else '[ ]'}")
        else:
            print(f"  ML model     not trained yet [ ]")
        print(f"{'='*52}")
        print(f"  VERDICT  : {verdict}")
        print(f"  RISK     : {risk.upper()}")
        print(f"  SCORE    : {detectors_triggered}/4 detectors triggered")
        print(f"{'='*52}\n")

    return report


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python report.py <image> [output_dir]")
        sys.exit(1)

    image_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    result = analyse(image_path, output_dir)

    if output_dir:
        print(f"[+] Report saved → {result.get('report_path')}")
        print(f"[+] LSB plane  → {result.get('lsb_plane_path')}")
