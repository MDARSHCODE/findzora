"""
FindZora – Viewfinder & Search HTML Templates
=============================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery
Version 6.0 Core
"""

from urllib.parse import quote

def get_viewfinder_html(shutter_b64: str, flip_b64: str, local_ip: str = "127.0.0.1", port: int = 8000) -> str:
    search_url = f"https://{local_ip}:{port}/search"
    search_url_encoded = quote(search_url, safe="")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
  <title>FindZora Pro Cameraman Hub</title>
  <link rel="icon" href="/logo.png">
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; user-select: none; -webkit-user-select: none; }}
    body, html {{
      width: 100%; height: 100%; overflow: hidden;
      background: #070913; font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, sans-serif;
      color: #fff;
    }}

    /* ── TOP NAV BAR ─────────────────────────────────────── */
    .cameraman-navbar {{
      position: fixed; top: 0; left: 0; right: 0; height: 56px;
      background: rgba(10, 14, 28, 0.94); backdrop-filter: blur(12px);
      border-bottom: 1px solid rgba(255, 255, 255, 0.1);
      display: flex; align-items: center; justify-content: space-between;
      padding: 0 16px; z-index: 100;
    }}
    .nav-brand {{
      display: flex; align-items: center; gap: 8px;
      font-size: 13.5px; font-weight: 800; color: #f1f5f9; letter-spacing: 0.5px;
    }}
    .nav-brand-dot {{
      width: 8px; height: 8px; border-radius: 50%; background: #10b981;
      box-shadow: 0 0 10px #10b981; animation: pulseDot 2s infinite alternate;
    }}
    @keyframes pulseDot {{ from {{ opacity: 0.5; }} to {{ opacity: 1; }} }}

    .nav-tabs {{
      display: flex; align-items: center; gap: 4px;
      background: rgba(15, 23, 42, 0.8); padding: 3px; border-radius: 12px;
      border: 1px solid rgba(255, 255, 255, 0.08);
    }}
    .nav-tab-btn {{
      padding: 6px 14px; border-radius: 9px; border: none; background: transparent;
      color: #94a3b8; font-size: 12px; font-weight: 700; cursor: pointer;
      display: flex; align-items: center; gap: 6px; transition: all 0.2s ease;
    }}
    .nav-tab-btn.active {{
      background: #7c3aed; color: #ffffff;
      box-shadow: 0 2px 8px rgba(124, 58, 237, 0.4);
    }}

    .nav-right-link {{
      color: #a78bfa; text-decoration: none; font-size: 11.5px; font-weight: 700;
      display: flex; align-items: center; gap: 4px; padding: 6px 12px;
      border-radius: 8px; background: rgba(124, 58, 237, 0.12);
      border: 1px solid rgba(167, 139, 250, 0.25); transition: all 0.2s;
    }}
    .nav-right-link:hover {{ background: rgba(124, 58, 237, 0.25); }}

    @media (max-width: 640px) {{
      .cameraman-navbar {{
        padding: 0 8px;
        gap: 6px;
      }}
      .nav-brand span {{
        display: none;
      }}
      .nav-brand {{
        gap: 0;
      }}
      .nav-tab-btn {{
        padding: 5px 8px;
        font-size: 11px;
        gap: 4px;
      }}
      .nav-right-link {{
        padding: 5px 8px;
        font-size: 11px;
      }}
      .nav-right-link span {{
        display: none;
      }}
      .nav-right-link::after {{
        content: "Search ↗";
      }}
    }}

    /* ── TAB PANES ────────────────────────────────────────── */
    .tab-pane {{
      position: absolute; top: 56px; left: 0; right: 0; bottom: 0;
      display: none; overflow-y: auto; overflow-x: hidden;
    }}
    .tab-pane.pane-active {{ display: flex; }}

    /* ── PANE 1: VIEWFINDER (CAPTURE) ─────────────────────── */
    #paneCapture {{
      position: absolute; top: 56px; left: 0; right: 0; bottom: 0;
      background: #000; overflow: hidden;
    }}
    #viewfinder-wrapper {{
      position: relative; width: 100%; height: 100%;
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
      background: white; opacity: 0; pointer-events: none; z-index: 90;
      transition: opacity 0.08s ease-out;
    }}
    #shutterFlash.flash-active {{ opacity: 0.85; }}
    .osd-top {{
      position: absolute; top: 12px; left: 16px; right: 16px;
      display: flex; justify-content: space-between; align-items: center;
      font-size: 11px; font-weight: 700; letter-spacing: 1.5px;
      color: rgba(255, 255, 255, 0.9); text-shadow: 0 1px 3px rgba(0,0,0,0.9);
      z-index: 20; pointer-events: none;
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
      position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
      width: 14px; height: 14px;
    }}
    .crosshair::before, .crosshair::after {{
      content: ''; position: absolute; background: rgba(56, 189, 248, 0.75);
    }}
    .crosshair::before {{ top: 6px; left: 0; width: 14px; height: 1px; }}
    .crosshair::after {{ top: 0; left: 6px; width: 1px; height: 14px; }}

    .controls-bottom {{
      position: absolute; bottom: calc(env(safe-area-inset-bottom, 16px) + 12px);
      left: 0; right: 0; display: flex; justify-content: space-around; align-items: center;
      padding: 0 30px; z-index: 30;
    }}
    .shutter-btn-outer {{
      width: 74px; height: 74px; border-radius: 50%;
      border: 3.5px solid #ffffff; display: flex; justify-content: center; align-items: center;
      background: rgba(255, 255, 255, 0.15); cursor: pointer;
      box-shadow: 0 6px 20px rgba(0,0,0,0.6); transition: transform 0.1s ease;
    }}
    .shutter-btn-outer:active {{ transform: scale(0.92); }}
    .shutter-btn-inner {{
      width: 58px; height: 58px; border-radius: 50%; background: #ffffff;
      box-shadow: inset 0 2px 4px rgba(0,0,0,0.2);
    }}
    .btn-switch-cam {{
      width: 50px; height: 50px; border-radius: 50%;
      background: rgba(30, 41, 59, 0.8); backdrop-filter: blur(8px);
      border: 1.5px solid rgba(255, 255, 255, 0.25);
      display: flex; align-items: center; justify-content: center;
      cursor: pointer; color: #fff; font-size: 20px;
      box-shadow: 0 4px 12px rgba(0,0,0,0.5); transition: transform 0.3s ease;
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

    .zoom-bar {{
      position: absolute;
      bottom: calc(env(safe-area-inset-bottom, 16px) + 96px);
      left: 50%;
      transform: translateX(-50%);
      display: flex;
      align-items: center;
      gap: 6px;
      background: rgba(15, 23, 42, 0.85);
      backdrop-filter: blur(10px);
      border: 1px solid rgba(255, 255, 255, 0.18);
      border-radius: 30px;
      padding: 4px 10px;
      z-index: 40;
      box-shadow: 0 4px 16px rgba(0,0,0,0.4);
    }}
    .zoom-btn {{
      width: 28px; height: 28px; border-radius: 50%;
      background: rgba(255, 255, 255, 0.12); border: none;
      color: #fff; font-size: 15px; font-weight: 700;
      cursor: pointer; display: flex; align-items: center; justify-content: center;
      transition: background 0.15s ease;
    }}
    .zoom-btn:active {{ background: rgba(56, 189, 248, 0.4); }}
    .zoom-pill {{
      font-size: 11px; font-weight: 700; color: #94a3b8;
      padding: 3px 8px; border-radius: 12px; cursor: pointer;
      border: none; background: transparent; transition: all 0.15s ease;
    }}
    .zoom-pill.active {{ background: #38bdf8; color: #0f172a; }}
    .flip-hint {{
      position: absolute;
      bottom: calc(env(safe-area-inset-bottom, 16px) + 138px);
      left: 50%; transform: translateX(-50%);
      font-size: 10px; color: rgba(255, 255, 255, 0.65);
      background: rgba(0, 0, 0, 0.45); backdrop-filter: blur(4px);
      padding: 3px 10px; border-radius: 12px; pointer-events: none;
      letter-spacing: 0.5px; z-index: 35;
    }}

    #hudToast {{
      position: absolute; top: 72px;
      left: 50%; transform: translateX(-50%);
      background: rgba(15, 23, 42, 0.95); backdrop-filter: blur(10px);
      border: 1px solid rgba(56, 189, 248, 0.4);
      padding: 9px 20px; border-radius: 30px;
      font-size: 12px; font-weight: 700; letter-spacing: 0.5px;
      color: #38bdf8; display: flex; align-items: center; gap: 8px;
      box-shadow: 0 8px 20px rgba(0,0,0,0.6);
      opacity: 0; pointer-events: none; transition: opacity 0.25s ease, transform 0.25s ease;
      z-index: 80;
    }}
    #hudToast.toast-visible {{ opacity: 1; transform: translateX(-50%) translateY(4px); }}
    #hudToast.toast-success {{ border-color: rgba(34, 197, 94, 0.7); color: #4ade80; }}

    #permissionGate {{
      position: absolute; top: 0; left: 0; width: 100%; height: 100%;
      background: #0f172a; display: flex; flex-direction: column;
      align-items: center; justify-content: center; padding: 24px; text-align: center;
      z-index: 70;
    }}
    .gate-btn {{
      margin-top: 24px; background: #7c3aed; color: white;
      padding: 16px 36px; border-radius: 14px; font-size: 15px; font-weight: 700;
      border: none; cursor: pointer; box-shadow: 0 6px 20px rgba(124, 58, 237, 0.4);
    }}

    /* ── PANE 2: DATASET REPOSITORY ───────────────────────── */
    #paneDataset {{
      flex-direction: column; padding: 24px 20px 80px;
      background: #0b0f19;
    }}
    .dataset-container {{ max-width: 1100px; margin: 0 auto; width: 100%; }}
    .pin-box {{
      max-width: 380px; margin: 60px auto; background: #0f172a;
      border: 1.5px solid rgba(167, 139, 250, 0.35); border-radius: 20px;
      padding: 32px 24px; text-align: center;
      box-shadow: 0 10px 40px rgba(0,0,0,0.6);
    }}
    .pin-input {{
      width: 140px; height: 48px; text-align: center; font-size: 26px;
      letter-spacing: 8px; font-family: monospace; font-weight: 700;
      background: #070a13; border: 1.5px solid #7c3aed; color: #fff;
      border-radius: 10px; outline: none; margin: 18px 0;
    }}
    .btn-unlock {{
      background: #7c3aed; color: #fff; padding: 12px 28px; border-radius: 10px;
      font-size: 14px; font-weight: 700; border: none; cursor: pointer;
    }}

    .folder-chips {{
      display: flex; gap: 8px; flex-wrap: wrap; margin: 18px 0;
    }}
    .folder-chip {{
      padding: 8px 16px; border-radius: 10px; background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(255, 255, 255, 0.12); color: #cbd5e1; font-size: 12px;
      font-weight: 700; cursor: pointer; transition: all 0.2s;
    }}
    .folder-chip.active {{
      background: rgba(124, 58, 237, 0.3); border-color: #a78bfa; color: #a78bfa;
    }}
    .dataset-grid {{
      display: grid; grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
      gap: 12px; margin-top: 16px;
    }}
    .dataset-card {{
      background: #111827; border-radius: 10px; overflow: hidden;
      border: 1px solid rgba(255, 255, 255, 0.08); position: relative;
      aspect-ratio: 1; cursor: pointer; transition: transform 0.2s;
    }}
    .dataset-card:hover {{ transform: scale(1.03); border-color: #a78bfa; }}
    .dataset-card img {{ width: 100%; height: 100%; object-fit: cover; }}
    .dataset-badge {{
      position: absolute; top: 6px; right: 6px; background: rgba(0,0,0,0.7);
      padding: 2px 6px; border-radius: 6px; font-size: 9px; font-weight: 700; color: #38bdf8;
    }}

    /* ── PANE 3: QR CODE & FLYER ─────────────────────────── */
    #paneQR {{
      flex-direction: column; align-items: center; justify-content: center;
      padding: 30px 16px 80px; background: #080b14;
    }}
    .qr-card {{
      background: #0f1629; border: 1px solid rgba(167, 139, 250, 0.3);
      border-radius: 24px; padding: 32px 28px; max-width: 440px; width: 100%;
      text-align: center; box-shadow: 0 20px 50px rgba(0,0,0,0.7);
    }}
    .qr-image-wrap {{
      background: #ffffff; padding: 16px; border-radius: 18px;
      display: inline-block; margin: 20px 0;
      box-shadow: 0 8px 30px rgba(0,0,0,0.5);
    }}
    .qr-image-wrap img {{
      display: block; width: 220px; height: 220px;
    }}
    .qr-url-pill {{
      display: inline-block; padding: 8px 16px; border-radius: 20px;
      background: rgba(56, 189, 248, 0.12); border: 1px solid rgba(56, 189, 248, 0.3);
      color: #38bdf8; font-family: monospace; font-size: 13px; font-weight: 700;
      word-break: break-all; margin-bottom: 20px;
    }}
    .qr-actions {{
      display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 10px;
    }}
    .btn-qr-action {{
      padding: 12px 14px; border-radius: 10px; border: 1px solid rgba(255,255,255,0.15);
      background: rgba(255, 255, 255, 0.08); color: #fff; font-size: 12px; font-weight: 700;
      cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 6px;
      transition: all 0.2s ease;
    }}
    .btn-qr-action:hover {{ background: rgba(255, 255, 255, 0.15); }}
    .btn-qr-primary {{
      grid-column: span 2; background: #7c3aed; border-color: #8b5cf6;
    }}
    .btn-qr-primary:hover {{ background: #6d28d9; }}

    /* Print styling for PDF flyer */
    @media print {{
      body * {{ visibility: hidden; }}
      .qr-card, .qr-card * {{ visibility: visible; }}
      .qr-card {{
        position: absolute; left: 0; top: 0; width: 100%; max-width: 100%;
        box-shadow: none; border: none; color: #000; background: #fff;
      }}
      .qr-actions, .cameraman-navbar {{ display: none !important; }}
      .qr-url-pill {{ color: #000; border-color: #ccc; background: #f0f0f0; }}
    }}
  </style>
</head>
<body>
  <audio id="shutterAudio" preload="auto" src="data:audio/wav;base64,{shutter_b64}"></audio>
  <audio id="flipAudio" preload="auto" src="data:audio/wav;base64,{flip_b64}"></audio>

  <!-- ═══ TOP NAVBAR ═══════════════════════════════════════════ -->
  <header class="cameraman-navbar">
    <div class="nav-brand">
      <div class="nav-brand-dot"></div>
      <span>FindZora Cameraman</span>
    </div>

    <div class="nav-tabs">
      <button class="nav-tab-btn active" id="tabBtnCapture" onclick="switchPortalTab('capture')">
        <span>📷 Capture</span>
      </button>
      <button class="nav-tab-btn" id="tabBtnDataset" onclick="switchPortalTab('dataset')">
        <span>🗄️ Dataset</span>
      </button>
      <button class="nav-tab-btn" id="tabBtnQR" onclick="switchPortalTab('qr')">
        <span>📱 QR Code</span>
      </button>
    </div>

    <a href="/search" class="nav-right-link" title="Open Attendee Photo Discovery">
      <span>Attendee Search ↗</span>
    </a>
  </header>

  <!-- ═══ TAB PANE 1: VIEWFINDER (CAPTURE) ═════════════════════ -->
  <div class="tab-pane pane-active" id="paneCapture">
    <div id="permissionGate">
      <div style="width: 64px; height: 64px; border-radius: 50%; background: rgba(124,58,237,0.2); display: flex; align-items: center; justify-content: center; font-size: 28px; margin-bottom: 16px;">📸</div>
      <h2 style="font-size: 20px; font-weight: 800; margin-bottom: 8px;">FindZora DSLR Hardware Viewfinder</h2>
      <p style="color: #94a3b8; font-size: 13.5px; max-width: 320px; line-height: 1.5; margin-bottom: 20px;">
        Connect hardware camera for high-speed live attendee capture and real-time biometric embedding ingestion.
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

      <div class="flip-hint">Double-tap screen to flip camera</div>

      <div class="zoom-bar">
        <button class="zoom-btn" onclick="adjustZoom(-0.5)" title="Zoom Out">−</button>
        <button class="zoom-pill active" id="zoomPill1" onclick="applyZoom(1.0)">1.0x</button>
        <button class="zoom-pill" id="zoomPill2" onclick="applyZoom(2.0)">2.0x</button>
        <button class="zoom-pill" id="zoomPill3" onclick="applyZoom(3.0)">3.0x</button>
        <button class="zoom-btn" onclick="adjustZoom(0.5)" title="Zoom In">+</button>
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
  </div>

  <!-- ═══ TAB PANE 2: DATASET REPOSITORY ═══════════════════════ -->
  <div class="tab-pane" id="paneDataset">
    <div class="dataset-container">
      <div id="datasetPinSection">
        <div class="pin-box">
          <div style="font-size: 32px; margin-bottom: 12px;">🔒</div>
          <h3 style="font-size: 18px; font-weight: 800; margin-bottom: 6px;">Cameraman Security Verification</h3>
          <p style="font-size: 13px; color: #94a3b8; line-height: 1.4;">Enter PIN to decrypt and inspect partitioned dataset storage</p>
          <input type="password" id="datasetPinInput" class="pin-input" maxlength="4" placeholder="••••" onkeydown="if(event.key==='Enter') unlockDataset()">
          <div id="pinErrorMsg" style="color: #f87171; font-size: 12px; font-weight: 600; display: none; margin-bottom: 12px;">Invalid PIN</div>
          <button class="btn-unlock" onclick="unlockDataset()">Unlock Dataset</button>
          <div style="font-size: 11px; color: #64748b; margin-top: 14px;">Master PIN: <strong>6565</strong></div>
        </div>
      </div>

      <div id="datasetContentSection" style="display: none;">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 12px;">
          <div>
            <h2 style="font-size: 20px; font-weight: 800;">Dataset Storage Explorer</h2>
            <p style="font-size: 12.5px; color: #94a3b8;" id="datasetSummaryText">Loading partitions...</p>
          </div>
          <button onclick="lockDataset()" style="background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.15); color: #cbd5e1; padding: 6px 14px; border-radius: 8px; font-size: 11px; font-weight: 700; cursor: pointer;">
            🔒 Lock
          </button>
        </div>

        <div class="folder-chips" id="folderChipsContainer"></div>
        <div class="dataset-grid" id="datasetGridContainer"></div>
      </div>
    </div>
  </div>

  <!-- ═══ TAB PANE 3: ATTENDEE QR CODE & FLYER ═════════════════ -->
  <div class="tab-pane" id="paneQR">
    <div class="qr-card">
      <div style="font-size: 11px; font-weight: 800; color: #a78bfa; letter-spacing: 1.5px; text-transform: uppercase;">
        FindZora Attendee Discovery
      </div>
      <h2 style="font-size: 22px; font-weight: 800; margin: 8px 0 4px; color: #ffffff;">
        Scan to Find Your Photos
      </h2>
      <p style="font-size: 13px; color: #94a3b8; line-height: 1.4;">
        Direct your phone camera at this QR code to access your face-matched photos instantly.
      </p>

      <div class="qr-image-wrap">
        <img id="qrCodeImg" src="/api/qr?data={search_url_encoded}" alt="Attendee Search QR Code">
      </div>

      <div class="qr-url-pill" id="qrUrlDisplay">
        {search_url}
      </div>

      <div class="qr-actions">
        <button class="btn-qr-action btn-qr-primary" onclick="copySearchUrl()">
          <span>📋 Copy Search URL</span>
        </button>
        <button class="btn-qr-action" onclick="downloadQRImage()">
          <span>⬇️ Download PNG</span>
        </button>
        <button class="btn-qr-action" onclick="window.print()">
          <span>🖨️ Print / PDF Flyer</span>
        </button>
        <a href="{search_url}" target="_blank" class="btn-qr-action" style="grid-column: span 2; text-decoration: none;">
          <span>🚀 Open /search Directly</span>
        </a>
      </div>
    </div>
  </div>

  <div id="hudToast">
    <span id="toastIcon">⚡</span>
    <span id="toastMsg">Ready</span>
  </div>

  <canvas id="captureCanvas" style="display:none;"></canvas>

  <script>
    const SEARCH_URL = "{search_url}";
    let stream = null;
    let currentFacingMode = "environment";
    let totalCaptured = 0;
    let lastVolumePressTime = 0;
    let currentZoom = 1.0;
    let lastTapTime = 0;
    let cachedDbData = null;
    let activeFolderKey = "primary_dataset";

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
    const vfWrapper = document.getElementById('viewfinder-wrapper');

    /* ── TAB SWITCHING ────────────────────────────────────────── */
    function switchPortalTab(tabId) {{
      document.querySelectorAll('.nav-tab-btn').forEach(b => b.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('pane-active'));

      if (tabId === 'capture') {{
        document.getElementById('tabBtnCapture').classList.add('active');
        document.getElementById('paneCapture').classList.add('pane-active');
      }} else if (tabId === 'dataset') {{
        document.getElementById('tabBtnDataset').classList.add('active');
        document.getElementById('paneDataset').classList.add('pane-active');
      }} else if (tabId === 'qr') {{
        document.getElementById('tabBtnQR').classList.add('active');
        document.getElementById('paneQR').classList.add('pane-active');
      }}
    }}

    /* ── CAMERA STREAM & CONTROLS ─────────────────────────────── */
    function applyZoom(z) {{
      currentZoom = Math.max(1.0, Math.min(z, 4.0));
      updateZoomUI();
      if (stream) {{
        const track = stream.getVideoTracks()[0];
        if (track && track.getCapabilities && track.getCapabilities().zoom) {{
          track.applyConstraints({{ advanced: [{{ zoom: currentZoom }}] }}).catch(() => {{}});
        }}
      }}
      const flipStr = (currentFacingMode === "user") ? "scaleX(-1) " : "";
      video.style.transform = flipStr + "scale(" + currentZoom + ")";
    }}

    function adjustZoom(delta) {{
      applyZoom(Math.round((currentZoom + delta) * 10) / 10);
    }}

    function updateZoomUI() {{
      const pills = [
        {{ id: 'zoomPill1', val: 1.0 }},
        {{ id: 'zoomPill2', val: 2.0 }},
        {{ id: 'zoomPill3', val: 3.0 }}
      ];
      pills.forEach(p => {{
        const el = document.getElementById(p.id);
        if (el) {{
          el.className = (Math.abs(currentZoom - p.val) < 0.2) ? "zoom-pill active" : "zoom-pill";
        }}
      }});
      showToast("🔍 Zoom " + currentZoom.toFixed(1) + "x", false, 900);
    }}

    function handleDoubleTap(e) {{
      if (e.target.closest('#shutterBtn') || e.target.closest('#switchCamBtn') || e.target.closest('.zoom-bar')) return;
      const now = Date.now();
      if (now - lastTapTime < 350) {{
        e.preventDefault();
        toggleCameraFacing();
        lastTapTime = 0;
      }} else {{
        lastTapTime = now;
      }}
    }}
    vfWrapper.addEventListener('click', handleDoubleTap);
    vfWrapper.addEventListener('touchend', handleDoubleTap);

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
      if (stream) {{
        stream.getTracks().forEach(t => t.stop());
        stream = null;
      }}
      const attempts = [
        {{ video: {{ facingMode: facing, width: {{ ideal: 1920 }}, height: {{ ideal: 1080 }} }}, audio: false }},
        {{ video: true, audio: false }}
      ];
      let acquired = null;
      let lastErr = null;
      for (const constraints of attempts) {{
        try {{
          acquired = await navigator.mediaDevices.getUserMedia(constraints);
          break;
        }} catch (err) {{
          lastErr = err;
        }}
      }}
      if (!acquired && navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {{
        const devices = await navigator.mediaDevices.enumerateDevices();
        const cams = devices.filter(d => d.kind === 'videoinput');
        cams.sort((a, b) => {{
          const aSkip = /virtual|obs|ir camera|hello/i.test(a.label || '') ? 1 : 0;
          const bSkip = /virtual|obs|ir camera|hello/i.test(b.label || '') ? 1 : 0;
          return aSkip - bSkip;
        }});
        for (const cam of cams) {{
          try {{
            acquired = await navigator.mediaDevices.getUserMedia({{
              video: {{ deviceId: {{ exact: cam.deviceId }} }},
              audio: false
            }});
            break;
          }} catch (err) {{
            lastErr = err;
          }}
        }}
      }}
      if (!acquired) throw lastErr || new Error("No available camera device found");
      stream = acquired;
      video.srcObject = stream;
      if (facing === "user") {{
        video.classList.add("selfie-mode");
        camModeBadge.innerText = "SELFIE CAM";
      }} else {{
        video.classList.remove("selfie-mode");
        camModeBadge.innerText = "BACK CAM";
      }}
      applyZoom(currentZoom);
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
      if (currentZoom > 1.05) {{
        const cw = canvas.width / currentZoom;
        const ch = canvas.height / currentZoom;
        const sx = (canvas.width - cw) / 2;
        const sy = (canvas.height - ch) / 2;
        ctx.drawImage(video, sx, sy, cw, ch, 0, 0, canvas.width, canvas.height);
      }} else {{
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
      }}

      totalCaptured++;
      countDisplay.innerText = totalCaptured;
      showToast("⚡ Uploading frame...", false, 1200);

      canvas.toBlob((blob) => {{
        if (!blob) return;
        const formData = new FormData();
        formData.append('files', blob, `cameraman_snap_${{Date.now()}}.jpg`);
        fetch('/api/upload', {{ method: 'POST', body: formData }})
          .then(r => r.json())
          .then(() => showToast("✓ Saved & Ingested to Engine!", true, 2200))
          .catch(() => showToast("✗ Upload Failed", false, 2000));
      }}, 'image/jpeg', 0.92);
    }}

    // Volume button shutter trigger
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

    /* ── DATASET PIN & RENDERER ───────────────────────────────── */
    function unlockDataset() {{
      const pin = document.getElementById('datasetPinInput').value.trim();
      const err = document.getElementById('pinErrorMsg');
      if (pin !== "6565") {{
        err.style.display = "block";
        return;
      }}
      err.style.display = "none";
      fetch(`/api/database?pin=${{pin}}`)
        .then(r => {{
          if (!r.ok) throw new Error("PIN rejected");
          return r.json();
        }})
        .then(data => {{
          cachedDbData = data.datasets || {{}};
          document.getElementById('datasetPinSection').style.display = "none";
          document.getElementById('datasetContentSection').style.display = "block";
          renderFolderChips();
          renderFolderGrid(activeFolderKey);
        }})
        .catch(e => {{
          err.innerText = "Error loading dataset: " + e.message;
          err.style.display = "block";
        }});
    }}

    function lockDataset() {{
      cachedDbData = null;
      document.getElementById('datasetPinInput').value = "";
      document.getElementById('datasetPinSection').style.display = "block";
      document.getElementById('datasetContentSection').style.display = "none";
    }}

    function renderFolderChips() {{
      if (!cachedDbData) return;
      const container = document.getElementById('folderChipsContainer');
      container.innerHTML = "";
      Object.keys(cachedDbData).forEach(key => {{
        const btn = document.createElement('button');
        btn.className = `folder-chip ${{key === activeFolderKey ? 'active' : ''}}`;
        btn.innerText = `${{key}} (${{cachedDbData[key].total_files}})`;
        btn.onclick = () => {{
          activeFolderKey = key;
          renderFolderChips();
          renderFolderGrid(key);
        }};
        container.appendChild(btn);
      }});
    }}

    function renderFolderGrid(fkey) {{
      if (!cachedDbData || !cachedDbData[fkey]) return;
      const folderInfo = cachedDbData[fkey];
      document.getElementById('datasetSummaryText').innerText = 
        `Partition: dataset/${{fkey}}/ • ${{folderInfo.total_files}} total files cataloged`;

      const grid = document.getElementById('datasetGridContainer');
      grid.innerHTML = "";
      (folderInfo.files || []).forEach(item => {{
        const card = document.createElement('div');
        card.className = "dataset-card";
        card.innerHTML = `
          <img src="/photos/${{item.name}}" loading="lazy" alt="${{item.name}}">
          <div class="dataset-badge">${{item.size_kb}} KB</div>
        `;
        card.onclick = () => window.open(`/photos/${{item.name}}`, '_blank');
        grid.appendChild(card);
      }});
    }}

    /* ── QR CODE FLYER ACTIONS ────────────────────────────────── */
    function copySearchUrl() {{
      navigator.clipboard.writeText(SEARCH_URL).then(() => {{
        showToast("✓ Search URL copied to clipboard!", true, 2000);
      }}).catch(() => {{
        prompt("Copy this URL:", SEARCH_URL);
      }});
    }}

    function downloadQRImage() {{
      const a = document.createElement('a');
      a.href = document.getElementById('qrCodeImg').src;
      a.download = `findzora_qr_${{window.location.hostname}}.png`;
      a.click();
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
      <p class="sub">AI-Powered Biometric Event Photo Discovery (Version 6.0 Core)</p>
    </header>
  </div>
</body>
</html>
"""
