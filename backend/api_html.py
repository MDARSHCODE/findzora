"""
FindZora – Viewfinder & Search HTML Templates
=============================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery
"""

def get_viewfinder_html(shutter_b64: str, flip_b64: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
  <title>FindZora Pro Cameraman Viewfinder</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }}
    body, html {{
      width: 100%; height: 100%; overflow: hidden;
      background: #000; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", Roboto, monospace;
      color: #fff;
    }}
    #viewfinder-wrapper {{
      position: relative; width: 100vw; height: 100vh;
      display: flex; justify-content: center; align-items: center;
      background: #050505;
    }}
    video#cameraStream {{
      width: 100%; height: 100%; object-fit: cover;
      transition: transform 0.3s ease;
    }}
    video.selfie-mode {{ transform: scaleX(-1); }}
    #shutterFlash {{
      position: absolute; top: 0; left: 0; width: 100%; height: 100%;
      background: white; opacity: 0; pointer-events: none; z-index: 100;
      transition: opacity 0.08s ease-out;
    }}
    #shutterFlash.flash-active {{ opacity: 0.85; }}
    .osd-top {{
      position: absolute; top: env(safe-area-inset-top, 16px); left: 16px; right: 16px;
      display: flex; justify-content: space-between; align-items: center;
      font-size: 11px; font-weight: 700; letter-spacing: 1.5px;
      color: rgba(255, 255, 255, 0.9); text-shadow: 0 1px 3px rgba(0,0,0,0.9);
      z-index: 20;
    }}
    .badge-rec {{
      display: flex; align-items: center; gap: 6px;
      background: rgba(220, 38, 38, 0.9); padding: 4px 9px; border-radius: 4px;
      font-size: 10px; font-weight: 800; color: white;
    }}
    .badge-rec .rec-dot {{
      width: 6px; height: 6px; background: white; border-radius: 50%;
      animation: pulse 1s infinite alternate;
    }}
    @keyframes pulse {{ from {{ opacity: 0.3; }} to {{ opacity: 1; }} }}
    .focus-reticle {{
      position: absolute; width: 130px; height: 130px;
      pointer-events: none; z-index: 15;
    }}
    .focus-reticle::before, .focus-reticle::after {{
      content: ''; position: absolute; width: 20px; height: 20px;
      border-color: rgba(56, 189, 248, 0.75); border-style: solid;
    }}
    .focus-reticle::before {{ top: 0; left: 0; border-width: 2px 0 0 2px; }}
    .focus-reticle::after {{ bottom: 0; right: 0; border-width: 0 2px 2px 0; }}
    .reticle-corner-tr {{
      position: absolute; top: 0; right: 0; width: 20px; height: 20px;
      border-top: 2px solid rgba(56, 189, 248, 0.75); border-right: 2px solid rgba(56, 189, 248, 0.75);
    }}
    .reticle-corner-bl {{
      position: absolute; bottom: 0; left: 0; width: 20px; height: 20px;
      border-bottom: 2px solid rgba(56, 189, 248, 0.75); border-left: 2px solid rgba(56, 189, 248, 0.75);
    }}
    .crosshair {{
      position: absolute; top: 50%; left: 50%; width: 12px; height: 12px; transform: translate(-50%, -50%);
    }}
    .crosshair::before, .crosshair::after {{ content: ''; position: absolute; background: rgba(56, 189, 248, 0.85); }}
    .crosshair::before {{ top: 5px; left: 0; width: 12px; height: 2px; }}
    .crosshair::after {{ top: 0; left: 5px; width: 2px; height: 12px; }}
    .controls-bottom {{
      position: absolute; bottom: calc(env(safe-area-inset-bottom, 20px) + 36px);
      left: 0; right: 0; height: 100px;
      display: flex; justify-content: space-around; align-items: center;
      padding: 0 20px; z-index: 30;
    }}
    .shutter-btn-outer {{
      width: 86px; height: 86px; border-radius: 50%;
      background: linear-gradient(145deg, #f1f5f9, #94a3b8);
      display: flex; align-items: center; justify-content: center;
      box-shadow: 0 8px 24px rgba(0,0,0,0.7), inset 0 2px 4px rgba(255,255,255,0.9);
      cursor: pointer; border: 3px solid #0f172a; touch-action: manipulation;
    }}
    .shutter-btn-inner {{
      width: 70px; height: 70px; border-radius: 50%;
      background: linear-gradient(145deg, #ffffff, #cbd5e1);
      box-shadow: 0 2px 8px rgba(0,0,0,0.3); transition: all 0.05s ease-out;
    }}
    .shutter-btn-outer:active .shutter-btn-inner {{
      transform: scale(0.88); background: linear-gradient(145deg, #ef4444, #dc2626);
      box-shadow: inset 0 3px 6px rgba(0,0,0,0.6);
    }}
    .btn-switch-cam {{
      width: 52px; height: 52px; border-radius: 50%;
      background: rgba(30, 41, 59, 0.75); backdrop-filter: blur(8px);
      border: 1.5px solid rgba(255, 255, 255, 0.25);
      display: flex; align-items: center; justify-content: center;
      cursor: pointer; color: #fff; font-size: 22px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.5); transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }}
    .btn-switch-cam:active {{
      transform: scale(0.90) rotate(180deg); background: rgba(56, 189, 248, 0.3);
    }}
    .hud-stat {{
      font-size: 13px; font-weight: 800; color: #38bdf8;
      text-shadow: 0 1px 3px rgba(0,0,0,0.9);
      display: flex; flex-direction: column; align-items: center; gap: 3px; min-width: 52px;
    }}
    .hud-label {{ font-size: 9px; color: #94a3b8; letter-spacing: 1px; }}
    #hudToast {{
      position: absolute; top: calc(env(safe-area-inset-top, 16px) + 40px);
      left: 50%; transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.92); backdrop-filter: blur(10px);
      border: 1px solid rgba(56, 189, 248, 0.4);
      padding: 9px 20px; border-radius: 30px;
      font-size: 12px; font-weight: 700; letter-spacing: 0.5px;
      color: #38bdf8; display: flex; align-items: center; gap: 8px;
      box-shadow: 0 8px 20px rgba(0,0,0,0.6);
      opacity: 0; pointer-events: none; transition: opacity 0.25s ease, transform 0.25s ease;
      z-index: 50;
    }}
    #hudToast.toast-visible {{ opacity: 1; transform: translateX(-50%) translateY(4px); }}
    #hudToast.toast-success {{ border-color: rgba(34, 197, 94, 0.7); color: #4ade80; }}
    #permissionGate {{
      position: absolute; top: 0; left: 0; width: 100%; height: 100%;
      background: #0f172a; display: flex; flex-direction: column;
      align-items: center; justify-content: center; padding: 24px; text-align: center;
      z-index: 200;
    }}
    .gate-btn {{
      margin-top: 24px; background: #2563eb; color: white;
      padding: 18px 40px; border-radius: 14px; font-size: 16px; font-weight: 700;
      border: none; cursor: pointer; box-shadow: 0 6px 20px rgba(37,99,235,0.4);
    }}
  </style>
</head>
<body>
  <audio id="shutterAudio" preload="auto" src="data:audio/wav;base64,{shutter_b64}"></audio>
  <audio id="flipAudio" preload="auto" src="data:audio/wav;base64,{flip_b64}"></audio>

  <div id="permissionGate">
    <div style="font-size: 46px; margin-bottom: 12px;">📷</div>
    <h2 style="font-size: 22px; font-weight: 800; margin-bottom: 8px;">FindZora Pro Cameraman</h2>
    <p style="color: #94a3b8; font-size: 14px; max-width: 320px; line-height: 1.5;">
      Tap below to connect the live hardware viewfinder.
    </p>
    <button class="gate-btn" onclick="initCameraStream()">ACTIVATE VIEWFINDER</button>
  </div>

  <div id="viewfinder-wrapper">
    <video id="cameraStream" autoplay playsinline muted></video>
    <div id="shutterFlash"></div>

    <div class="focus-reticle">
      <div class="reticle-corner-tr"></div>
      <div class="reticle-corner-bl"></div>
      <div class="crosshair"></div>
    </div>

    <div class="osd-top">
      <div class="badge-rec">
        <div class="rec-dot"></div>
        <span id="camModeBadge">BACK CAM</span>
      </div>
      <div>RAW + JPG &nbsp;•&nbsp; VOL KEY SHUTTER</div>
      <div id="batteryIndicator" style="display: none; color: #4ade80;">🔋 --%</div>
    </div>

    <div id="hudToast">
      <span id="toastIcon">⚡</span>
      <span id="toastMsg">Ready</span>
    </div>

    <div class="controls-bottom">
      <div class="hud-stat">
        <span id="uploadCount">0</span>
        <span class="hud-label">CAPTURED</span>
      </div>

      <div class="shutter-btn-outer" id="shutterBtn" onclick="triggerShutter()">
        <div class="shutter-btn-inner"></div>
      </div>

      <div class="btn-switch-cam" id="switchCamBtn" onclick="toggleCameraFacing()" title="Switch Camera">
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 10c0-4.418-3.582-8-8-8s-8 3.582-8 8c0 1.954.702 3.743 1.869 5.131L4 17h5v-5l-1.78 1.78C6.44 12.69 6 11.4 6 10c0-3.314 2.686-6 6-6s6 2.686 6 6c0 1.4-.44 2.69-1.22 3.78L15 12v5h5l-1.869-1.869C19.298 13.743 20 11.954 20 10z"/>
        </svg>
      </div>
    </div>
  </div>

  <canvas id="captureCanvas" style="display:none;"></canvas>

  <script>
    let stream = null;
    let currentFacingMode = "environment";
    let totalCaptured = 0;
    let lastVolumePressTime = 0;

    const video = document.getElementById('cameraStream');
    const canvas = document.getElementById('captureCanvas');
    const toast = document.getElementById('hudToast');
    const toastIcon = document.getElementById('toastIcon');
    const toastMsg = document.getElementById('toastMsg');
    const countDisplay = document.getElementById('uploadCount');
    const flash = document.getElementById('shutterFlash');
    const audioElem = document.getElementById('shutterAudio');
    const flipAudioElem = document.getElementById('flipAudio');
    const batteryDisplay = document.getElementById('batteryIndicator');
    const camModeBadge = document.getElementById('camModeBadge');

    function playShutterSound() {{
      try {{
        const clone = audioElem.cloneNode();
        clone.volume = 1.0;
        clone.play().catch(() => {{ audioElem.currentTime = 0; audioElem.play().catch(() => {{}}); }});
      }} catch (e) {{}}
    }}

    function playFlipSound() {{
      try {{ flipAudioElem.currentTime = 0; flipAudioElem.play().catch(() => {{}}); }} catch (e) {{}}
    }}

    function initRealBattery() {{
      if ('getBattery' in navigator) {{
        navigator.getBattery().then(b => {{
          function update() {{
            batteryDisplay.innerText = `${{b.charging ? '⚡' : '🔋'}} ${{Math.round(b.level * 100)}}%`;
            batteryDisplay.style.display = 'block';
          }}
          update();
          b.addEventListener('levelchange', update);
          b.addEventListener('chargingchange', update);
        }}).catch(() => {{ batteryDisplay.style.display = 'none'; }});
      }}
    }}

    async function startStreamForFacing(facing) {{
      if (stream) stream.getTracks().forEach(t => t.stop());
      const constraints = {{
        video: {{ facingMode: facing, width: {{ ideal: 1920 }}, height: {{ ideal: 1080 }} }},
        audio: false
      }};
      stream = await navigator.mediaDevices.getUserMedia(constraints);
      video.srcObject = stream;
      if (facing === "user") {{
        video.classList.add("selfie-mode");
        camModeBadge.innerText = "SELFIE CAM";
      }} else {{
        video.classList.remove("selfie-mode");
        camModeBadge.innerText = "BACK CAM";
      }}
    }}

    async function toggleCameraFacing() {{
      playFlipSound();
      currentFacingMode = (currentFacingMode === "environment") ? "user" : "environment";
      showToast(currentFacingMode === "user" ? "🔄 Switching to Selfie" : "🔄 Switching to Back Cam", false, 1500);
      try {{ await startStreamForFacing(currentFacingMode); }} catch (e) {{}}
    }}

    async function initCameraStream() {{
      playShutterSound();
      initRealBattery();
      try {{
        document.getElementById('permissionGate').style.display = 'none';
        await startStreamForFacing(currentFacingMode);
        showToast("⚡ Viewfinder Connected", false, 1800);
      }} catch (err) {{
        alert("Camera Error: " + err.message);
        document.getElementById('permissionGate').style.display = 'flex';
      }}
    }}

    function triggerShutter() {{
      if (!video.videoWidth) return;
      playShutterSound();
      flash.classList.add('flash-active');
      setTimeout(() => flash.classList.remove('flash-active'), 80);

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');
      if (currentFacingMode === "user") {{
        ctx.translate(canvas.width, 0);
        ctx.scale(-1, 1);
      }}
      ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

      totalCaptured++;
      countDisplay.innerText = totalCaptured;
      showToast("⚡ Uploading frame...", false, 1200);

      canvas.toBlob((blob) => {{
        if (!blob) return;
        const formData = new FormData();
        formData.append('files', blob, `cameraman_snap_${{Date.now()}}.jpg`);
        fetch('/api/upload', {{ method: 'POST', body: formData }})
          .then(r => r.json())
          .then(() => showToast("✓ Saved & Index Successful!", true, 2200))
          .catch(() => showToast("✗ Upload Failed", false, 2000));
      }}, 'image/jpeg', 0.92);
    }}

    // Volume button click
    window.addEventListener('keydown', (e) => {{
      if (e.key.includes("Volume") || e.key === "MediaTrackNext" || e.code.includes("Volume")) {{
        e.preventDefault();
        const now = Date.now();
        if (now - lastVolumePressTime > 250) {{
          lastVolumePressTime = now;
          triggerShutter();
        }}
      }}
    }}, {{ passive: false }});

    let toastTimeout = null;
    function showToast(message, isSuccess = false, duration = 1800) {{
      toastMsg.innerText = message;
      toastIcon.innerText = isSuccess ? "✓" : "⚡";
      toast.className = isSuccess ? "toast-visible toast-success" : "toast-visible";
      clearTimeout(toastTimeout);
      toastTimeout = setTimeout(() => toast.className = "", duration);
    }}
  </script>
</body>
</html>
"""


def get_search_html(queries: list) -> str:
    query_options_html = "".join([f'<option value="{q}">{q}</option>' for q in queries])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>FindZora – Instant Event Photo Discovery</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
    body {{ background: #0f172a; color: #f8fafc; min-height: 100vh; padding: 24px 16px; }}
    .container {{ max-width: 960px; margin: 0 auto; }}
    header {{ text-align: center; margin-bottom: 28px; }}
    h1 {{ font-size: 32px; font-weight: 800; background: linear-gradient(135deg, #38bdf8, #818cf8); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
    p.sub {{ color: #94a3b8; font-size: 14px; margin-top: 6px; }}
    .card {{ background: #1e293b; border-radius: 16px; padding: 24px; border: 1px solid #334155; margin-bottom: 24px; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.5); }}
    .grid-forms {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    @media(max-width: 640px) {{ .grid-forms {{ grid-template-columns: 1fr; }} }}
    .form-group {{ display: flex; flex-direction: column; gap: 8px; }}
    label {{ font-size: 13px; font-weight: 700; color: #cbd5e1; text-transform: uppercase; letter-spacing: 0.5px; }}
    select, input[type="file"], input[type="range"] {{
      background: #0f172a; border: 1px solid #475569; color: white; padding: 12px; border-radius: 10px; font-size: 14px; outline: none;
    }}
    .btn-search {{
      background: linear-gradient(135deg, #2563eb, #1d4ed8); color: white; border: none; padding: 16px; border-radius: 12px;
      font-size: 16px; font-weight: 700; cursor: pointer; width: 100%; margin-top: 16px; box-shadow: 0 4px 14px rgba(37,99,235,0.4);
    }}
    .btn-search:hover {{ opacity: 0.95; }}
    #metricsBar {{ display: none; margin-bottom: 20px; background: #0284c7; color: white; padding: 12px 18px; border-radius: 10px; font-size: 13px; font-weight: 600; justify-content: space-between; }}
    .results-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; }}
    .photo-card {{ background: #1e293b; border-radius: 12px; overflow: hidden; border: 1px solid #334155; transition: transform 0.2s ease; }}
    .photo-card:hover {{ transform: translateY(-4px); }}
    .photo-img {{ width: 100%; height: 220px; object-fit: cover; background: #000; }}
    .photo-info {{ padding: 14px; }}
    .photo-name {{ font-size: 13px; font-weight: 700; word-break: break-all; margin-bottom: 6px; }}
    .score-badge {{ display: inline-block; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 800; background: #059669; color: white; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>FINDZORA</h1>
      <p class="sub">AI-Powered Biometric Event Photo Discovery (Version 4.0 Core)</p>
    </header>

    <div class="card">
      <div class="grid-forms">
        <!-- Live Upload -->
        <div class="form-group">
          <label>Option 1: Upload Attendee Selfie</label>
          <input type="file" id="selfieUpload" accept="image/*">
        </div>

        <!-- Pre-existing Query List for Judges -->
        <div class="form-group">
          <label>Option 2: Pick Reference Figure (Demo)</label>
          <select id="querySelect">
            <option value="">-- Choose Target Figure --</option>
            {query_options_html}
          </select>
        </div>
      </div>

      <div style="margin-top: 16px; display: flex; align-items: center; justify-content: space-between;">
        <label for="thresholdRange">Similarity Threshold: <span id="threshVal" style="color: #38bdf8;">0.40</span></label>
        <input type="range" id="thresholdRange" min="0.20" max="0.80" step="0.05" value="0.40" style="width: 50%;" oninput="document.getElementById('threshVal').innerText = this.value">
      </div>

      <button class="btn-search" onclick="runBiometricSearch()">⚡ FIND ALL MATCHING PHOTOS</button>
    </div>

    <div id="metricsBar">
      <span id="metricsMatches">Matches Found: 0</span>
      <span id="metricsSpeed">FAISS Query Time: 0 ms</span>
    </div>

    <div class="results-grid" id="resultsGrid"></div>
  </div>

  <script>
    async function runBiometricSearch() {{
      const fileInput = document.getElementById('selfieUpload');
      const selectElem = document.getElementById('querySelect');
      const threshold = document.getElementById('thresholdRange').value;
      const resultsGrid = document.getElementById('resultsGrid');
      const metricsBar = document.getElementById('metricsBar');

      const formData = new FormData();
      formData.append('threshold', threshold);

      if (fileInput.files.length > 0) {{
        formData.append('file', fileInput.files[0]);
      }} else if (selectElem.value) {{
        formData.append('query_filename', selectElem.value);
      }} else {{
        alert("Please upload a selfie or pick a reference figure from the dropdown!");
        return;
      }}

      resultsGrid.innerHTML = "<p style='color:#94a3b8; text-align:center; grid-column: 1/-1;'>Scanning indexed face database with FAISS...</p>";

      try {{
        const res = await fetch('/api/search', {{ method: 'POST', body: formData }});
        const data = await res.json();

        if (data.error) {{
          resultsGrid.innerHTML = `<p style='color:#ef4444; text-align:center; grid-column: 1/-1;'>${{data.error}}</p>`;
          return;
        }}

        metricsBar.style.display = 'flex';
        document.getElementById('metricsMatches').innerText = `✓ Found ${{data.matches_count}} photos containing this person`;
        document.getElementById('metricsSpeed').innerText = `⚡ Search Speed: ${{data.faiss_search_time_ms}} ms`;

        if (!data.results || data.results.length === 0) {{
          resultsGrid.innerHTML = "<p style='color:#f59e0b; text-align:center; grid-column: 1/-1;'>No matching photographs found above threshold.</p>";
          return;
        }}

        resultsGrid.innerHTML = data.results.map(r => `
          <div class="photo-card">
            <img class="photo-img" src="/photos/${{r.photo_name}}" loading="lazy" alt="${{r.photo_name}}">
            <div class="photo-info">
              <div class="photo-name">${{r.photo_name}}</div>
              <span class="score-badge">Similarity: ${(r.best_score * 100).toFixed(1)}%</span>
            </div>
          </div>
        `).join('');

      }} catch (err) {{
        resultsGrid.innerHTML = `<p style='color:#ef4444; text-align:center; grid-column: 1/-1;'>Search Failed: ${{err.message}}</p>`;
      }}
    }}
  </script>
</body>
</html>
"""
