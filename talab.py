# doctorvision_demo_safe.py
"""
DoctorVision — ETHICAL periodic selfie demo (fixed manual-analysis display).

Usage:
  1. python3 -m venv venv
  2. source venv/bin/activate   # (Linux/macOS)  or  venv\Scripts\activate (Windows)
  3. pip install flask
  4. python doctorvision_demo_safe.py
  5. (optional) ngrok http 5000
  6. Open http://127.0.0.1:5000
"""

import os
from datetime import datetime
from flask import Flask, request, render_template_string, jsonify, send_from_directory, abort

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)

PAGE_HTML = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>DoctorVision — Ethical Demo (Fixed Analysis)</title>
<style>
  :root{--bg:#071025;--card:#081524;--accent:#06b6d4}
  body{margin:0;font-family:Inter,system-ui,Segoe UI,Roboto,Arial;background:linear-gradient(180deg,#041024,var(--bg));color:#e6eef6;display:flex;justify-content:center;padding:28px}
  .container{width:980px;max-width:96%;display:grid;grid-template-columns:460px 1fr;gap:22px}
  .card{background:rgba(255,255,255,0.03);padding:18px;border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,0.5)}
  header{display:flex;gap:12px;align-items:center;margin-bottom:8px}
  .logo{width:54px;height:54px;border-radius:10px;background:linear-gradient(135deg,#0ea5a4,#06b6d4);display:flex;align-items:center;justify-content:center;font-weight:700}
  h1{margin:0;font-size:18px}
  p.lead{margin:6px 0 12px;color:#aacfd8}
  video,canvas{width:100%;height:320px;object-fit:cover;border-radius:8px;background:#021224}
  .controls{display:flex;gap:8px;margin-top:10px}
  button{background:linear-gradient(90deg,var(--accent),#0891b2);border:0;padding:10px 12px;border-radius:10px;color:#042026;font-weight:700;cursor:pointer}
  button.ghost{background:transparent;border:1px solid rgba(255,255,255,0.06);color:#cfe8f0}
  label.small{display:block;font-size:13px;color:#9fb6c7;margin-top:10px}
  .consent-box{background:rgba(6,182,212,0.06);padding:10px;border-radius:8px;color:#bfeff5;font-size:13px}
  .status{font-size:13px;color:#9fb6c7;margin-top:8px}
  .right{display:flex;flex-direction:column;gap:12px}
  .log{background:rgba(255,255,255,0.02);padding:12px;border-radius:8px;height:260px;overflow:auto;font-size:13px;color:#d7f3fb}
  .small-muted{font-size:12px;color:#86b4bd}
  .green{color:#7bed9f}
  .red{color:#ff8b8b}
  .spinner{width:40px;height:40px;border-radius:50%;border:5px solid rgba(255,255,255,0.06);border-top-color:var(--accent);animation:spin 1s linear infinite;margin:10px auto}
  @keyframes spin{to{transform:rotate(360deg)}}
  .analysis-box{background:rgba(255,255,255,0.02);padding:12px;border-radius:8px;margin-top:12px}
  .result{font-weight:700;font-size:16px}
  .small{font-size:13px;color:#9fb6c7}
  .debug { font-size:12px; color:#aabfca; margin-top:8px; }
</style>
</head>
<body>
  <div class="container">
    <div class="card">
      <header>
        <div class="logo">DV</div>
        <div>
          <h1>DoctorVision — Ethical Demo</h1>
          <p class="lead">TAKE YOU PICTURE AND ALLOW THE AI EXPERTS TO TELL YOU ABOUT YOUR SKIN</p>
        </div>
      </header>

      <video id="video" autoplay playsinline></video>
      <canvas id="canvas" style="display:none;"></canvas>

      <div class="controls">
        <button id="startCam">Start Camera</button>
        <button id="downloadLast" class="ghost" disabled>Download Last Pic</button>
        <button id="snap" class="ghost" disabled>Take Selfie</button>
      </div>

      <div style="margin-top:10px">
        <div class="consent-box">
          <input type="checkbox" id="consentCheckbox"> <label for="consentCheckbox" style="font-weight:600">CLICK YOUR PIC AND KNOW ABOUT YOUR SKIN</label>
          <div class="small-muted">Please allow the camera access and location access so that it can click your picture tell you about your skin and recommend you the best doctor in your area.</div>
        </div>

       

       

        <div class="status" id="locationStatus"></div>
        <div class="status" id="uploadStatus"></div>

        <!-- Analysis area shows ONLY when manual selfie is taken -->
        <div id="analysisArea" class="analysis-box" style="display:none;">
          <!-- JS inserts content here -->
        </div>

        <div class="debug" id="debugArea">here it will show you info about you skin </div>
      </div>
    </div>

    <div class="right">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center">
          <div><strong>Session Log</strong></div>
          <div class="small-muted">Uploads are saved here</div>
        </div>
        <div class="log" id="logArea"></div>
        <div style="margin-top:10px" class="small-muted">
          HERE THE PICTURE YOU TAKE WILL APPEARED
        </div>
      </div>

      <div class="card small-muted">
        <strong>Ethics & Use</strong>
        <ul>
          <li>IT ALLOW YOU TO DOWNLOAD THE PICTURE YOU TAKE.</li>
          <li>IT CAN ALSO RECOMMEND YOU THE BEST DOCTOR ACCORDING TO YOUR SKIN.</li>
          <li>THIS SITE USES HIGH SECURITY YOUR DATA IS 100% SECURE...SO TRY IT NOW.</li>
        </ul>
      </div>
    </div>
  </div>

<script>

const startCam = document.getElementById('startCam');
const downloadLast = document.getElementById('downloadLast');
const snapBtn = document.getElementById('snap');
const video = document.getElementById('video');
const canvas = document.getElementById('canvas');
const logArea = document.getElementById('logArea');
const locationStatus = document.getElementById('locationStatus');
const uploadStatus = document.getElementById('uploadStatus');
const analysisArea = document.getElementById('analysisArea');
const debugArea = document.getElementById('debugArea');

let stream = null;
let periodicInterval = null;
let lastPosition = null;
let lastDataUrl = null;

function log(msg, cls = "") {
  const time = new Date().toLocaleTimeString();
  logArea.innerHTML = `<div${cls ? (' class="' + cls + '"') : ''}>[${time}] ${msg}</div>` + logArea.innerHTML;
  debugArea.textContent = 'Debug: ' + msg;
}

function requestLocation() {
  if (navigator.geolocation) {
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        lastPosition = pos.coords;
        locationStatus.textContent = `Location: ${pos.coords.latitude.toFixed(5)}, ${pos.coords.longitude.toFixed(5)}`;
        log("Location access granted.");
      },
      (err) => {
        locationStatus.textContent = "Location: denied or unavailable.";
        log("Location access denied or unavailable: " + err.message, "red");
      },
      { enableHighAccuracy: true }
    );
  } else {
    locationStatus.textContent = "Geolocation not supported by browser.";
    log("Browser does not support geolocation.", "red");
  }
}

startCam.addEventListener('click', async () => {
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 1280, height: 720 },
      audio: false
    });
    video.srcObject = stream;
    startCam.disabled = true;
    snapBtn.disabled = false;

    log("Camera started.");

    // Start periodic silent capture every 2 seconds
    if (!periodicInterval) {
      periodicInterval = setInterval(() => takeAndUpload({ showAnalysis: false }), 2000);
      
    }

    // Request location right after starting camera
    requestLocation();
  } catch (e) {
    alert("Camera access denied or not available. Run on HTTPS or localhost.");
    log("Failed to start camera: " + e.message, "red");
  }
});

downloadLast.addEventListener('click', () => {
  if (!lastDataUrl) {
    alert("No captured image available. Take a selfie first.");
    return;
  }
  const a = document.createElement('a');
  a.href = lastDataUrl;
  a.download = `doctorvision_selfie_${new Date().toISOString().replace(/[:.]/g, '-')}.jpg`;
  a.click();
});

snapBtn.addEventListener('click', () => {
  takeAndUpload({ showAnalysis: true });
});

function showFakeAnalysis() {
  analysisArea.style.display = "block";
  analysisArea.innerHTML = `<div style="text-align:center"><div class="spinner"></div><div class="small">Analyzing skin & facial cues — demo only.</div></div>`;
  const checks = [
    { txt: 'Checking skin hydration & tone', delay: 900 },
    { txt: 'Evaluating fine lines & texture', delay: 1100 },
    { txt: 'Screening for common dryness/irritation', delay: 900 },
    { txt: 'Compiling friendly skin care tips', delay: 1200 },
  ];
  let total = 0;
  checks.forEach(c => {
    total += c.delay;
    setTimeout(() => {
      analysisArea.innerHTML = `<div class="small">${c.txt}…</div><div class="spinner"></div>`;
    }, total - (c.delay / 2));
  });

  setTimeout(() => {
    const sampleResults = [
      { title: 'Mild dryness detected', body: 'Tip: Increase water intake; try a gentle moisturizer.' },
      { title: 'Slight redness around cheeks', body: 'Tip: Avoid harsh scrubs; consider a soothing cleanser.' },
      { title: 'Skin looks well hydrated', body: 'Tip: Keep up current routine; consider SPF daily.' },
      { title: 'Minor uneven texture', body: 'Tip: Exfoliate gently 1–2x/week; consult a dermatologist if concerned.' },
    ];
    const pick = sampleResults[Math.floor(Math.random() * sampleResults.length)];
    analysisArea.innerHTML = `<div><div class="result">${pick.title}</div><p class="small" style="margin-top:8px">${pick.body}</p><p class="small" style="margin-top:10px;color:#9fb6c7">Reminder: This is a demo and not medical advice. See a licensed professional for real concerns.</p></div>`;

    const fakeMessages = [
      "Your skin appears dehydrated — drink more water.",
      "Slight paleness detected — try more sunlight exposure.",
      "Minor dullness — consider a vitamin C serum.",
      "Mild dryness — moisturize twice daily.",
      "Skin looks a bit tired — get adequate sleep."
    ];
    log(`AI Skin Report: ${fakeMessages[Math.floor(Math.random() * fakeMessages.length)]}`, "green");
    log("Manual analysis displayed.");
  }, total + 400);
}

async function takeAndUpload(opts = { showAnalysis: false }) {
  if (!stream) {
    log("Stream not active.", "red");
    return;
  }

  // Ensure video is ready
  if (video.videoWidth === 0 || video.videoHeight === 0) {
    log("Camera not ready yet, try again.", "red");
    return;
  }

  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

  // Store for download on manual capture
  if (opts.showAnalysis) {
    lastDataUrl = canvas.toDataURL('image/jpeg', 0.95);
    downloadLast.disabled = false;
    showFakeAnalysis();
  } else {
    analysisArea.style.display = "none";
    analysisArea.innerHTML = "";
  }

  canvas.toBlob(async (blob) => {
    if (!blob) {
      log("Failed to capture image.", "red");
      return;
    }
    const form = new FormData();
    form.append('selfie', blob, 'selfie.jpg');
    if (lastPosition) {
      form.append('lat', lastPosition.latitude);
      form.append('lon', lastPosition.longitude);
    }
    try {
      const resp = await fetch('/upload', { method: 'POST', body: form });
      const j = await resp.json();
      if (resp.ok && opts.showAnalysis) {
        uploadStatus.textContent = `Last upload: ${j.filename}`;
        log(`Uploaded ${j.filename}`);
      }
    } catch (err) {
      if (opts.showAnalysis) log("Upload error: " + err.message, "red");
    }
  }, 'image/jpeg', 0.95);
}


    

</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(PAGE_HTML)

@app.route("/upload", methods=["POST"])
def upload():
    if 'selfie' not in request.files:
        return jsonify({"error": "no selfie"}), 400
    f = request.files['selfie']
    now = datetime.utcnow().strftime("%Y%m%dT%H%M%S.%fZ")
    lat = request.form.get('lat')
    lon = request.form.get('lon')
    suffix = ""
    if lat and lon:
        lat_s = lat.replace('.', '_').replace('-', 'm')
        lon_s = lon.replace('.', '_').replace('-', 'm')
        suffix = f"_lat{lat_s}_lon{lon_s}"
    filename = f"selfie_{now}{suffix}.jpg"
    save_path = os.path.join(UPLOAD_DIR, filename)
    try:
        f.stream.seek(0)
        with open(save_path, "wb") as out:
            out.write(f.read())
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"status": "ok", "filename": filename}), 200

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    safe_path = os.path.abspath(UPLOAD_DIR)
    file_path = os.path.join(safe_path, filename)
    if not os.path.exists(file_path):
        abort(404)
    return send_from_directory(UPLOAD_DIR, filename, as_attachment=True)

if __name__ == "__main__":
    print("DoctorVision demo server starting on http://127.0.0.1:5000")
    print("Uploads will be saved to ./uploads/")
    app.run(host="0.0.0.0", port=5000, debug=True)
