from flask import Flask, request, jsonify, render_template_string
import os
import sys
import tempfile
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'detector'))
from report import analyse

app = Flask(__name__)
UPLOAD_FOLDER = tempfile.mkdtemp()

HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Stego Detector</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Segoe UI', sans-serif; background: #0f1117; color: #e0e0e0; min-height: 100vh; }
  .container { max-width: 860px; margin: 0 auto; padding: 40px 24px; }
  h1 { font-size: 28px; font-weight: 600; color: #ffffff; margin-bottom: 6px; }
  .subtitle { color: #888; font-size: 14px; margin-bottom: 32px; }
  .upload-box { border: 2px dashed #333; border-radius: 12px; padding: 48px; text-align: center;
                cursor: pointer; transition: border-color .2s; background: #161b22; margin-bottom: 20px; }
  .upload-box:hover { border-color: #7c5cbf; }
  .upload-box input[type=file] { display: none; }
  .upload-box label { cursor: pointer; display: block; }
  .upload-icon { font-size: 40px; margin-bottom: 12px; }
  .upload-text { color: #888; font-size: 15px; }
  .upload-text span { color: #a78bfa; }
  .btn { background: #7c5cbf; color: white; border: none; padding: 12px 28px; border-radius: 8px;
         font-size: 15px; cursor: pointer; width: 100%; transition: background .2s; }
  .btn:hover { background: #6d4eac; }
  .btn:disabled { background: #333; color: #555; cursor: not-allowed; }
  .result { background: #161b22; border-radius: 12px; padding: 28px; margin-top: 28px; display: none; }
  .verdict { font-size: 22px; font-weight: 700; margin-bottom: 8px; }
  .verdict.high { color: #f87171; }
  .verdict.medium { color: #fb923c; }
  .verdict.low { color: #facc15; }
  .verdict.none { color: #4ade80; }
  .score { color: #888; font-size: 14px; margin-bottom: 24px; }
  .detectors { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .detector { background: #1e2530; border-radius: 8px; padding: 16px; }
  .detector-name { font-size: 13px; color: #888; margin-bottom: 6px; }
  .detector-value { font-size: 15px; font-weight: 600; }
  .detector-value.sus { color: #f87171; }
  .detector-value.ok { color: #4ade80; }
  .file-info { border-top: 1px solid #2a2a3a; margin-top: 24px; padding-top: 20px; }
  .file-info-grid { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; margin-top: 12px; }
  .info-cell { background: #1e2530; border-radius: 8px; padding: 12px; }
  .info-label { font-size: 11px; color: #666; margin-bottom: 4px; text-transform: uppercase; }
  .info-value { font-size: 14px; font-weight: 500; }
  .lsb-img { margin-top: 20px; }
  .lsb-img img { width: 100%; border-radius: 8px; margin-top: 8px; image-rendering: pixelated; }
  .loading { text-align: center; color: #888; padding: 20px; display: none; }
  .filename-display { margin-top: 12px; color: #a78bfa; font-size: 14px; min-height: 20px; }
  .error { color: #f87171; margin-top: 12px; font-size: 14px; }
</style>
</head>
<body>
<div class="container">
  <h1>Steganography Detector</h1>
  <p class="subtitle">Upload an image to scan for hidden data using LSB, Chi-square, RS analysis &amp; ML detection</p>

  <div class="upload-box" id="dropZone">
    <label for="fileInput">
      <div class="upload-icon">&#128247;</div>
      <div class="upload-text">Drop image here or <span>click to browse</span></div>
      <div style="color:#555;font-size:12px;margin-top:8px">PNG, BMP, JPG supported</div>
    </label>
    <input type="file" id="fileInput" accept=".png,.bmp,.jpg,.jpeg">
  </div>
  <div class="filename-display" id="fileNameDisplay"></div>
  <div class="error" id="errorMsg"></div>
  <button class="btn" id="analyseBtn" onclick="analyse()" disabled>Analyse Image</button>

  <div class="loading" id="loading">Analysing... this may take a few seconds</div>

  <div class="result" id="result">
    <div class="verdict" id="verdict"></div>
    <div class="score" id="scoreText"></div>
    <div class="detectors" id="detectorGrid"></div>
    <div class="file-info">
      <div style="font-size:13px;color:#888;font-weight:600">File info</div>
      <div class="file-info-grid" id="fileInfoGrid"></div>
    </div>
    <div class="lsb-img" id="lsbSection">
      <div style="font-size:13px;color:#888;font-weight:600">LSB plane visualisation</div>
      <img id="lsbImg" src="" alt="LSB Plane">
    </div>
  </div>
</div>

<script>
let selectedFile = null;

document.getElementById('fileInput').addEventListener('change', e => {
  selectedFile = e.target.files[0];
  document.getElementById('fileNameDisplay').textContent = selectedFile ? selectedFile.name : '';
  document.getElementById('analyseBtn').disabled = !selectedFile;
  document.getElementById('errorMsg').textContent = '';
  document.getElementById('result').style.display = 'none';
});

const dropZone = document.getElementById('dropZone');
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.style.borderColor = '#7c5cbf'; });
dropZone.addEventListener('dragleave', () => { dropZone.style.borderColor = '#333'; });
dropZone.addEventListener('drop', e => {
  e.preventDefault();
  dropZone.style.borderColor = '#333';
  const file = e.dataTransfer.files[0];
  if (file) {
    selectedFile = file;
    document.getElementById('fileNameDisplay').textContent = file.name;
    document.getElementById('analyseBtn').disabled = false;
  }
});

async function analyse() {
  if (!selectedFile) return;
  document.getElementById('loading').style.display = 'block';
  document.getElementById('result').style.display = 'none';
  document.getElementById('errorMsg').textContent = '';
  document.getElementById('analyseBtn').disabled = true;

  const fd = new FormData();
  fd.append('image', selectedFile);

  try {
    const res = await fetch('/analyse', { method: 'POST', body: fd });
    const data = await res.json();

    if (data.error) {
      document.getElementById('errorMsg').textContent = 'Error: ' + data.error;
      return;
    }

    const riskColor = { high: 'high', medium: 'medium', low: 'low', none: 'none' };
    const r = document.getElementById('verdict');
    r.textContent = data.summary.verdict;
    r.className = 'verdict ' + riskColor[data.summary.risk_level];

    document.getElementById('scoreText').textContent =
      data.summary.detectors_triggered + ' of ' + data.summary.total_detectors + ' detectors triggered';

    const a = data.analysis;
    const detectors = [
      { name: 'Chi-square attack', val: `p=${a.chi_square.p_value} (${a.chi_square.confidence})`, sus: a.chi_square.suspicious },
      { name: 'RS analysis', val: `~${a.rs_analysis.payload_estimate_pct}% payload estimated`, sus: a.rs_analysis.suspicious },
      { name: 'Histogram analysis', val: `regularity=${a.histogram.regularity_score}`, sus: a.histogram.suspicious },
      { name: 'ML classifier', val: a.ml_detector.ml_prediction ? `${a.ml_detector.ml_prediction} (${a.ml_detector.ml_confidence_pct}%)` : 'not trained', sus: a.ml_detector.ml_suspicious }
    ];

    document.getElementById('detectorGrid').innerHTML = detectors.map(d => `
      <div class="detector">
        <div class="detector-name">${d.name}</div>
        <div class="detector-value ${d.sus ? 'sus' : 'ok'}">${d.sus ? '⚠ ' : '✓ '}${d.val}</div>
      </div>
    `).join('');

    const f = data.file;
    document.getElementById('fileInfoGrid').innerHTML = `
      <div class="info-cell"><div class="info-label">Dimensions</div><div class="info-value">${f.dimensions}</div></div>
      <div class="info-cell"><div class="info-label">File size</div><div class="info-value">${(f.size_bytes/1024).toFixed(1)} KB</div></div>
      <div class="info-cell"><div class="info-label">LSB capacity</div><div class="info-value">${(f.max_lsb_capacity_bytes/1024).toFixed(1)} KB</div></div>
    `;

    if (data.lsb_image_base64) {
      document.getElementById('lsbImg').src = 'data:image/png;base64,' + data.lsb_image_base64;
      document.getElementById('lsbSection').style.display = 'block';
    } else {
      document.getElementById('lsbSection').style.display = 'none';
    }

    document.getElementById('result').style.display = 'block';
  } catch (e) {
    document.getElementById('errorMsg').textContent = 'Request failed: ' + e.message;
  } finally {
    document.getElementById('loading').style.display = 'none';
    document.getElementById('analyseBtn').disabled = false;
  }
}
</script>
</body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(HTML)


@app.route('/analyse', methods=['POST'])
def analyse_route():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400

    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'Empty filename'}), 400

    tmp_path = os.path.join(UPLOAD_FOLDER, file.filename)
    out_dir = os.path.join(UPLOAD_FOLDER, 'output')
    file.save(tmp_path)

    try:
        report = analyse(tmp_path, output_dir=out_dir, verbose=False)

        lsb_b64 = None
        lsb_path = report.get('lsb_plane_path')
        if lsb_path and os.path.exists(lsb_path):
            import base64
            with open(lsb_path, 'rb') as f:
                lsb_b64 = base64.b64encode(f.read()).decode()

        report['lsb_image_base64'] = lsb_b64
        report.pop('report_path', None)
        report.pop('lsb_plane_path', None)

        return jsonify(report)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


if __name__ == '__main__':
    print("[*] Stego Detector running at http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
