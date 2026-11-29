"""
FindZora – DSLR Pro Viewfinder Cameraman Portal (/cameraman)
============================================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

UPDATES:
  1. Hardware Physical Volume Button Shutter Trigger (Volume Up & Down / Bluetooth remotes).
  2. Front / Selfie Camera Switch Button with lens motor sound (`flip.wav`).
  3. Realistic DSLR mechanical shutter click (`shutter.wav`).
  4. Real battery status telemetry.
  5. Raised shutter button for full bottom gesture bar clearance.
"""

import sys
import socket
import argparse
from pathlib import Path
from typing import List
from datetime import datetime, timedelta, timezone

import uvicorn
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_PROJECT_ROOT))

from src.queue_manager import init_queue_directories, INCOMING_DIR

# Read audio files
_SHUTTER_AUDIO_FILE = _PROJECT_ROOT / "src" / "shutter_b64.txt"
_FLIP_AUDIO_FILE = _PROJECT_ROOT / "src" / "flip_b64.txt"

SHUTTER_AUDIO_B64 = _SHUTTER_AUDIO_FILE.read_text().strip() if _SHUTTER_AUDIO_FILE.exists() else ""
FLIP_AUDIO_B64 = _FLIP_AUDIO_FILE.read_text().strip() if _FLIP_AUDIO_FILE.exists() else ""


def get_local_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def ensure_ssl_certificates(cert_dir: Path) -> tuple[Path, Path]:
    cert_dir.mkdir(parents=True, exist_ok=True)
    cert_file = cert_dir / "cert.pem"
    key_file = cert_dir / "key.pem"

    if cert_file.exists() and key_file.exists():
        return cert_file, key_file

    print("[*] Generating local self-signed SSL certificate for mobile camera access...")
    from cryptography import x509
    from cryptography.x509.oid import NameOID
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "FindZora Cameraman Server"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "FindZora"),
    ])

    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + timedelta(days=365))
        .sign(key, hashes.SHA256())
    )

    with open(key_file, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))

    with open(cert_file, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

    return cert_file, key_file


app = FastAPI(title="FindZora Pro Cameraman Viewfinder")


def get_html_page(shutter_b64: str, flip_b64: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
  <title>FindZora Pro DSLR Viewfinder</title>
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
    video.selfie-mode {{
      transform: scaleX(-1); /* Mirror view for front camera */
    }}

    /* Shutter Flash */
    #shutterFlash {{
      position: absolute; top: 0; left: 0; width: 100%; height: 100%;
      background: white; opacity: 0; pointer-events: none; z-index: 100;
      transition: opacity 0.08s ease-out;
    }}
    #shutterFlash.flash-active {{ opacity: 0.85; }}

    /* Top Telemetry OSD */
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

    /* Center AF Focus Reticle */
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
      position: absolute; top: 50%; left: 50%;
      width: 12px; height: 12px; transform: translate(-50%, -50%);
    }}
    .crosshair::before, .crosshair::after {{
      content: ''; position: absolute; background: rgba(56, 189, 248, 0.85);
    }}
    .crosshair::before {{ top: 5px; left: 0; width: 12px; height: 2px; }}
    .crosshair::after {{ top: 0; left: 5px; width: 2px; height: 12px; }}

    /* Rule of Thirds Grid */
    .grid-line-v1 {{ position: absolute; top: 0; left: 33.33%; width: 1px; height: 100%; background: rgba(255,255,255,0.08); pointer-events: none; }}
    .grid-line-v2 {{ position: absolute; top: 0; left: 66.66%; width: 1px; height: 100%; background: rgba(255,255,255,0.08); pointer-events: none; }}
    .grid-line-h1 {{ position: absolute; top: 33.33%; left: 0; width: 100%; height: 1px; background: rgba(255,255,255,0.08); pointer-events: none; }}
    .grid-line-h2 {{ position: absolute; top: 66.66%; left: 0; width: 100%; height: 1px; background: rgba(255,255,255,0.08); pointer-events: none; }}

    /* Bottom Control Bar – 25% raised */
    .controls-bottom {{
      position: absolute; bottom: calc(env(safe-area-inset-bottom, 20px) + 36px);
      left: 0; right: 0; height: 100px;
      display: flex; justify-content: space-around; align-items: center;
      padding: 0 20px; z-index: 30;
    }}

    /* Metallic DSLR Hardware Shutter Button */
    .shutter-btn-outer {{
      width: 86px; height: 86px; border-radius: 50%;
      background: linear-gradient(145deg, #f1f5f9, #94a3b8);
      display: flex; align-items: center; justify-content: center;
      box-shadow: 0 8px 24px rgba(0,0,0,0.7), inset 0 2px 4px rgba(255,255,255,0.9);
      cursor: pointer; border: 3px solid #0f172a;
      touch-action: manipulation;
    }}
    .shutter-btn-inner {{
      width: 70px; height: 70px; border-radius: 50%;
      background: linear-gradient(145deg, #ffffff, #cbd5e1);
      box-shadow: 0 2px 8px rgba(0,0,0,0.3);
      transition: all 0.05s ease-out;
    }}
    .shutter-btn-outer:active .shutter-btn-inner {{
      transform: scale(0.88);
      background: linear-gradient(145deg, #ef4444, #dc2626);
      box-shadow: inset 0 3px 6px rgba(0,0,0,0.6);
    }}

    /* Camera Switch Button */
    .btn-switch-cam {{
      width: 52px; height: 52px; border-radius: 50%;
      background: rgba(30, 41, 59, 0.75); backdrop-filter: blur(8px);
      border: 1.5px solid rgba(255, 255, 255, 0.25);
      display: flex; align-items: center; justify-content: center;
      cursor: pointer; color: #fff; font-size: 22px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.5);
      transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    }}
    .btn-switch-cam:active {{
      transform: scale(0.90) rotate(180deg);
      background: rgba(56, 189, 248, 0.3);
    }}

    .hud-stat {{
      font-size: 13px; font-weight: 800; color: #38bdf8;
      text-shadow: 0 1px 3px rgba(0,0,0,0.9);
      display: flex; flex-direction: column; align-items: center; gap: 3px;
      min-width: 52px;
    }}
    .hud-label {{ font-size: 9px; color: #94a3b8; letter-spacing: 1px; }}

    /* Non-Intrusive Floating HUD Toast Notification */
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
    #hudToast.toast-visible {{
      opacity: 1; transform: translateX(-50%) translateY(4px);
    }}
    #hudToast.toast-success {{
      border-color: rgba(34, 197, 94, 0.7); color: #4ade80;
    }}

    /* Start Permission Screen */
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
    .fallback-btn {{
      margin-top: 14px; background: #334155; color: #94a3b8;
      padding: 12px 24px; border-radius: 10px; font-size: 13px; font-weight: 600;
      border: 1px solid #475569; cursor: pointer;
    }}
  </style>
</head>
<body>

  <!-- Audio Elements -->
  <audio id="shutterAudio" preload="auto" src="data:audio/wav;base64,{shutter_b64}"></audio>
  <audio id="flipAudio" preload="auto" src="data:audio/wav;base64,{flip_b64}"></audio>

  <!-- Permission Screen -->
  <div id="permissionGate">
    <div style="font-size: 46px; margin-bottom: 12px;">📷</div>
    <h2 style="font-size: 22px; font-weight: 800; margin-bottom: 8px;">FindZora Pro Cameraman</h2>
    <p style="color: #94a3b8; font-size: 14px; max-width: 320px; line-height: 1.5;">
      Tap below to connect the live hardware viewfinder.
    </p>
    <button class="gate-btn" onclick="initCameraStream()">ACTIVATE VIEWFINDER</button>

    <input type="file" id="fallbackCapture" accept="image/*" capture="environment" style="display:none;" onchange="handleFallbackUpload(this.files)">
    <button class="fallback-btn" onclick="document.getElementById('fallbackCapture').click()">
      Or Use Native Shutter
    </button>
  </div>

  <div id="viewfinder-wrapper">
    <video id="cameraStream" autoplay playsinline muted></video>

    <!-- Visual White Flash on Shutter -->
    <div id="shutterFlash"></div>

    <!-- Rule of Thirds Grid -->
    <div class="grid-line-v1"></div>
    <div class="grid-line-v2"></div>
    <div class="grid-line-h1"></div>
    <div class="grid-line-h2"></div>

    <!-- Center AF Focus Reticle -->
    <div class="focus-reticle">
      <div class="reticle-corner-tr"></div>
      <div class="reticle-corner-bl"></div>
      <div class="crosshair"></div>
    </div>

    <!-- OSD Top Telemetry Bar -->
    <div class="osd-top">
      <div class="badge-rec">
        <div class="rec-dot"></div>
        <span id="camModeBadge">BACK CAM</span>
      </div>
      <div>RAW + JPG &nbsp;•&nbsp; VOL KEY SHUTTER</div>
      <div id="batteryIndicator" style="display: none; color: #4ade80;">🔋 --%</div>
    </div>

    <!-- Floating HUD Non-Intrusive Notification -->
    <div id="hudToast">
      <span id="toastIcon">⚡</span>
      <span id="toastMsg">Ready</span>
    </div>

    <!-- Bottom Controls & Shutter Button -->
    <div class="controls-bottom">
      <div class="hud-stat">
        <span id="uploadCount">0</span>
        <span class="hud-label">CAPTURED</span>
      </div>

      <!-- Real Metallic Shutter Button -->
      <div class="shutter-btn-outer" id="shutterBtn" onclick="triggerShutter()">
        <div class="shutter-btn-inner"></div>
      </div>

      <!-- Camera Flip / Selfie Switch Button -->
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
    let currentFacingMode = "environment"; // "environment" = back, "user" = selfie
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
        const soundClone = audioElem.cloneNode();
        soundClone.volume = 1.0;
        soundClone.play().catch(() => {{
          audioElem.currentTime = 0;
          audioElem.play().catch(() => {{}});
        }});
      }} catch (e) {{}}
    }}

    function playFlipSound() {{
      try {{
        flipAudioElem.currentTime = 0;
        flipAudioElem.play().catch(() => {{}});
      }} catch (e) {{}}
    }}

    function initRealBattery() {{
      if ('getBattery' in navigator) {{
        navigator.getBattery().then(battery => {{
          function updateBattery() {{
            const pct = Math.round(battery.level * 100);
            const icon = battery.charging ? '⚡' : '🔋';
            batteryDisplay.innerText = `${{icon}} ${{pct}}%`;
            batteryDisplay.style.display = 'block';
          }}
          updateBattery();
          battery.addEventListener('levelchange', updateBattery);
          battery.addEventListener('chargingchange', updateBattery);
        }}).catch(() => {{
          batteryDisplay.style.display = 'none';
        }});
      }} else {{
        batteryDisplay.style.display = 'none';
      }}
    }}

    async function startStreamForFacing(facing) {{
      if (stream) {{
        stream.getTracks().forEach(track => track.stop());
      }}

      const constraints = {{
        video: {{
          facingMode: {{ exact: facing }},
          width: {{ ideal: 1920 }},
          height: {{ ideal: 1080 }}
        }},
        audio: false
      }};

      try {{
        stream = await navigator.mediaDevices.getUserMedia(constraints);
      }} catch (e) {{
        stream = await navigator.mediaDevices.getUserMedia({{
          video: {{ facingMode: facing }},
          audio: false
        }});
      }}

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

      try {{
        await startStreamForFacing(currentFacingMode);
      }} catch (err) {{
        console.error("Camera switch error:", err);
      }}
    }}

    async function initCameraStream() {{
      playShutterSound();
      initRealBattery();

      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {{
        alert("Mobile Security Alert:\\nTo access live camera streaming, open with HTTPS:\\n" + window.location.href.replace('http:', 'https:') + "\\n\\nOr click 'Use Native Shutter' below.");
        return;
      }}

      try {{
        document.getElementById('permissionGate').style.display = 'none';
        await startStreamForFacing(currentFacingMode);
        showToast("⚡ Viewfinder Connected", false, 1800);
      }} catch (err) {{
        alert("Camera Access Error: " + err.message + "\\nSwitching to Native Shutter.");
        document.getElementById('permissionGate').style.display = 'flex';
      }}
    }}

    function triggerShutter() {{
      if (!video.videoWidth) {{
        document.getElementById('fallbackCapture').click();
        return;
      }}

      playShutterSound();

      flash.classList.add('flash-active');
      setTimeout(() => flash.classList.remove('flash-active'), 80);

      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');

      // Mirror frame if in selfie mode so saved photo matches viewfinder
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
        const filename = `cameraman_snap_${{Date.now()}}.jpg`;
        const formData = new FormData();
        formData.append('files', blob, filename);

        fetch('/upload', {{
          method: 'POST',
          body: formData
        }})
        .then(res => res.json())
        .then(data => {{
          showToast("✓ Saved & Index Successful!", true, 2200);
        }})
        .catch(err => {{
          console.error("Upload error:", err);
        }});
      }}, 'image/jpeg', 0.92);
    }}

    function handleFallbackUpload(files) {{
      if (!files || files.length === 0) return;
      playShutterSound();
      showToast("⚡ Uploading frame...", false, 1500);

      const file = files[0];
      const formData = new FormData();
      formData.append('files', file, file.name);

      fetch('/upload', {{
        method: 'POST',
        body: formData
      }})
      .then(res => res.json())
      .then(data => {{
        totalCaptured++;
        countDisplay.innerText = totalCaptured;
        showToast("✓ Saved & Index Successful!", true, 2500);
      }});
    }}

    // ── Hardware Volume Keys & Bluetooth Shutter Remotes ──
    window.addEventListener('keydown', (e) => {{
      const key = e.key;
      // Capture Volume Up, Volume Down, and Bluetooth Selfie Clickers
      if (
        key === "AudioVolumeUp" ||
        key === "AudioVolumeDown" ||
        key === "VolumeUp" ||
        key === "VolumeDown" ||
        key === "MediaTrackNext" ||
        key === "MediaPlayPause" ||
        e.code === "VolumeUp" ||
        e.code === "VolumeDown"
      ) {{
        e.preventDefault();
        const now = Date.now();
        // 250ms debounce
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
      toastTimeout = setTimeout(() => {{
        toast.className = "";
      }}, duration);
    }}
  </script>
</body>
</html>
"""


@app.get("/")
def root():
    return RedirectResponse(url="/cameraman")


@app.get("/cameraman", response_class=HTMLResponse)
def get_cameraman_portal():
    return get_html_page(SHUTTER_AUDIO_B64, FLIP_AUDIO_B64)


@app.post("/upload")
async def upload_photos(files: List[UploadFile] = File(...)):
    init_queue_directories()
    uploaded_names = []

    for file in files:
        if not file.filename:
            continue

        raw_name = Path(file.filename).name
        dest_file = INCOMING_DIR / raw_name

        counter = 1
        stem = dest_file.stem
        suffix = dest_file.suffix
        while dest_file.exists():
            dest_file = INCOMING_DIR / f"{stem}_{counter}{suffix}"
            counter += 1

        contents = await file.read()
        with open(dest_file, "wb") as f:
            f.write(contents)

        print(f"[⚡ SHUTTER CLICK] Saved to queue: {dest_file.name} ({len(contents) // 1024} KB)")
        uploaded_names.append(dest_file.name)

    return JSONResponse(content={"status": "success", "uploaded": uploaded_names})


def main():
    parser = argparse.ArgumentParser(description="FindZora Pro Cameraman Viewfinder")
    parser.add_argument("--port", type=int, default=8000, help="HTTPS Port (default: 8000)")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host binding (default: 0.0.0.0)")
    parser.add_argument("--cert-dir", type=str, default="certs", help="Folder for SSL certificates")
    args = parser.parse_args()

    init_queue_directories()
    cert_path, key_path = ensure_ssl_certificates(_PROJECT_ROOT / args.cert_dir)
    local_ip = get_local_ip()

    print("\n" + "═" * 65)
    print("  F I N D Z O R A   –   P R O   D S L R   C A M E R A M A N")
    print("  Hardware Volume Shutter Keys Enabled 🎚️")
    print("═" * 65)
    print(f"  Target Storage Folder : {INCOMING_DIR.resolve()}")
    print("─" * 65)
    print(f"  OPEN ON YOUR PHONE BROWSER:")
    print(f"  👉 https://{local_ip}:{args.port}/cameraman")
    print("═" * 65 + "\n")

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        ssl_certfile=str(cert_path),
        ssl_keyfile=str(key_path),
        log_level="info",
    )


if __name__ == "__main__":
    main()
