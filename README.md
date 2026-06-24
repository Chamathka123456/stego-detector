# Stego Detector

Steganography detection tool for images using LSB analysis, Chi-square, RS analysis, and ML.

## Install

```bash
pip install -r requirements.txt
```

## Project structure

```
stego-detector/
├── embedder/
│   └── lsb_embed.py        # Embed / extract hidden data in images
├── detector/
│   ├── lsb_analysis.py     # LSB plane & bit plane extraction
│   ├── statistical.py      # Chi-square & RS statistical analysis
│   ├── ml_detector.py      # Train & run ML classifier
│   └── report.py           # Full combined analysis
├── samples/                # Put your test images here
├── app.py                  # Web UI (Flask)
└── requirements.txt
```

## Usage

### 1. Embed hidden data (create test samples)

```bash
# Embed a payload file into an image
python embedder/lsb_embed.py embed samples/clean.png payload.txt samples/stego.png

# Extract hidden data from a stego image
python embedder/lsb_embed.py extract samples/stego.png
```

### 2. Analyse a single image (CLI)

```bash
python detector/report.py samples/stego.png output/
```

### 3. Run individual detectors

```bash
# Chi-square attack
python detector/statistical.py chi samples/stego.png

# RS analysis
python detector/statistical.py rs samples/stego.png

# All statistical tests
python detector/statistical.py all samples/stego.png

# Extract LSB plane
python detector/lsb_analysis.py lsb samples/stego.png lsb_plane.png
```

### 4. Train the ML model

```bash
# Needs a folder of clean images and a folder of stego images
python detector/ml_detector.py train samples/clean/ samples/stego/

# Run ML prediction on a single image
python detector/ml_detector.py predict samples/unknown.png
```

### 5. Run the web UI

```bash
python app.py
# Open http://127.0.0.1:5000
```

## Detection methods

| Method | What it catches |
|--------|----------------|
| LSB plane | Visual noise patterns from embedding |
| Chi-square | Statistical imbalance in pixel value pairs |
| RS analysis | Estimates payload percentage embedded |
| ML classifier | Learned patterns from clean vs stego training data |
