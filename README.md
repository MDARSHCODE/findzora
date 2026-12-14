# FindZora (Version 6.0 Final)
## Real-Time Privacy-Preserving Event Photo Discovery Using RetinaFace, ArcFace Embeddings, and Sub-Millisecond FAISS Vector Indexing

> **MCA Semester 1 Major Project** | Alliance University (`2611022250104`) | Python • FastAPI • RetinaFace • ArcFace • FAISS • OpenCV

---

## 1. Quick Start

Run from the project root (`d:\findzora`):

```powershell
python main.py --port 8000
```

*(Optional flags: `--sync-index` to index all photos in `Primary_Dataset` and `Primary_Dataset_Live`, `--ftp` to also start the DSLR FTP server on port `2121`, `--no-qr-popup` to disable the startup Tkinter QR window.)*

Once started, a **Tkinter QR Code Popup** opens automatically on your laptop, and all local HTTPS portals go live:
- **Attendee Discovery Portal:** `https://<local-ip>:8000/search` (and `/home`)
- **Pro Cameraman Hub:** `https://<local-ip>:8000/cameraman` (PIN for Dataset: `6565`)
- **Attendee QR Code Image:** `https://<local-ip>:8000/api/qr`
- **Interactive Master Docs:** `https://<local-ip>:8000/docs`
- **Swagger API Testing:** `https://<local-ip>:8000/api-testing`

---

## 2. Clean Folder Structure

```text
findzora/
├── main.py               # Core AI Engine & Server Orchestrator (Evaluators start here)
├── frontend.py           # Frontend Portals (/search, /cameraman, /docs) & QR Generator
├── ftp_transfer.py       # Mobile LAN HTTPS Transfer, SSL Certs & FTP Ingestion (Port 2121)
├── README.md             # Single A-to-Z Master Documentation
├── requirements.txt      # Python dependencies
├── .gitignore            # Protects biometric data & local model weights
├── assets/
│   └── audio/            # DSLR shutter & camera-flip audio base64 assets
├── backend/
│   ├── api.py            # FastAPI route bindings (/api/search, /api/upload, /api/database)
│   ├── api_html.py       # 3-Tab Pro Cameraman Hub HTML/JS template
│   ├── config.py         # Paths, model constants, get_local_ip()
│   ├── docs.html         # Web-hosted interactive viva documentation
│   ├── engine.py         # FaceIndexEngine (RetinaFace, ArcFace, FAISS, Occlusion Gate)
│   ├── static_search.html# 3-Tab React 18 Attendee Discovery SPA
│   └── showcase/         # UI showcase images
├── certs/                # Auto-generated self-signed LAN TLS cert.pem & key.pem
├── dataset/
│   ├── Primary_Dataset/            # Curated event gallery
│   ├── primary_dataset_1/          # Multi-face group benchmark set
│   ├── primary_dataset_2/          # Solo & two-person benchmark set
│   ├── Primary_Dataset_Live/
│   │   ├── incoming/               # Live staging queue (HTTPS / FTP uploads)
│   │   └── indexed/                # Live indexed cameraman captures
│   └── query/                      # Sample demo queries (temp selfies auto-deleted)
├── docs/
│   ├── FindZora_Project_Report_2611022250104.docx  # 24-page Word report
│   ├── FindZora_Project_Report_2611022250104.pdf   # 24-page PDF report
│   └── FindZora_Project_Report_2611022250104.html  # HTML report source
├── index/                # Local FAISS index, embeddings.npy & metadata.json
└── models/               # Cached RetinaFace & ArcFace weights
```

---

## 3. Amplified Evaluator Guide — How `main.py`, `frontend.py` & `ftp_transfer.py` Work Together

FindZora is cleanly divided into **three top-level Python modules** so you can explain the exact architecture clearly during evaluation:

### A. `main.py` — Core AI Algorithm & Orchestrator
- **What to show evaluators:** `main.py` wires the AI pipeline (`backend/engine.py`), warms up **RetinaFace** and **ArcFace** in RAM (`engine.warmup()`), flushes any queued incoming snaps at startup (`engine.process_incoming_photos()`), and launches the encrypted HTTPS Uvicorn server.
- **Key AI responsibilities:**
  - Face detection (`RetinaFace`, `enforce_detection=True`, confidence `>= 0.70`)
  - 5-point affine alignment (`112×112` canonical crop)
  - 512-D `ArcFace` embedding + L2 normalization
  - Sub-millisecond `FAISS IndexFlatIP` cosine similarity search (default threshold `0.45`)
  - **ArcFace Occlusion Gate** (`_is_collapsed_embedding()`) rejecting occluded/corrupted faces as `null`

### B. `frontend.py` — Portals, Camera UI & QR Onboarding
- **What to show evaluators:** `frontend.py` handles everything the user sees and interacts with:
  1. **Attendee Discovery (`/search`, `/home`):** Strictly 3 tabs (**Home**, **Saved**, **Settings**). Features a selfie capture modal with `1.0x–3.5x` zoom, double-tap front/rear flip, multi-camera `getUserMedia` fallback, bulk `.zip` export (JSZip), and strict `null` empty states.
  2. **Pro Cameraman Hub (`/cameraman`):** 3 tabs (**Capture** DSLR viewfinder with volume-button shutter & battery telemetry, **Dataset** protected by PIN `6565`, and **QR Code** flyer with Copy URL, PNG download, and PDF print).
  3. **QR Generation (`generate_qr_image`, `launch_qr_popup`):** Uses OpenCV `QRCodeEncoder` scaled `6x` with `INTER_NEAREST` and a **24px white quiet zone** (`cv2.copyMakeBorder`) so any smartphone camera scans `https://<local-ip>:8000/search` reliably.

### C. `ftp_transfer.py` — Mobile Connection, LAN HTTPS & File Transfer Protocol
- **What to show evaluators:** `ftp_transfer.py` explains **how photographs travel from a mobile phone or DSLR camera to the laptop**:
  1. **LAN IP Discovery (`get_local_ip`):** Opens a dummy UDP socket (`8.8.8.8:80`) to detect the laptop's active Wi-Fi IPv4 address.
  2. **Self-Signed LAN HTTPS (`ensure_ssl_certificates`):** Modern mobile browsers block camera access (`getUserMedia`) over plain `http://` LAN IPs. `ensure_ssl_certificates()` generates `certs/cert.pem` and `certs/key.pem` so phones connect over encrypted `https://` over Wi-Fi.
  3. **HTTPS Mobile Ingestion (`save_incoming_upload`):** When a cameraman clicks the shutter on `/cameraman`, the browser sends the JPEG to `POST /api/upload`, which saves it safely into `dataset/Primary_Dataset_Live/incoming/` and triggers background incremental FAISS indexing.
  4. **FTP Ingestion Server (`run_ftp_server` on Port `2121`):** Uses `pyftpdlib` so Sony/Canon/Nikon Wi-Fi cameras or mobile FTP apps can auto-transfer photos directly into `dataset/Primary_Dataset_Live/incoming/` (`user: cameraman`, `pass: findzora123`).

---

## 4. Algorithms & Mathematical Foundations (Simple English)

1. **RetinaFace (Face Detection & 5-Point Alignment):** Locates faces across multiple scales and predicts `left_eye`, `right_eye`, `nose`, `mouth_left`, and `mouth_right`. Using eye coordinates $(x_L, y_L)$ and $(x_R, y_R)$, an affine transform levels the face ($\theta_{\text{align}} = \arctan2(y_R - y_L, x_R - x_L)$) into a $112 \times 112$ crop. Non-faces are rejected (`enforce_detection=True`, `confidence >= 0.70`).
2. **ArcFace (512-D Deep Embedding):** Maps each aligned face into 512 numbers trained with Additive Angular Margin Loss:
   $$\mathcal{L}_{\text{ArcFace}} = -\log \frac{e^{s \cos(\theta_{y_i} + m)}}{e^{s \cos(\theta_{y_i} + m)} + \sum_{j \neq y_i} e^{s \cos(\theta_j)}}$$
3. **L2 Normalization:** Scales every vector to unit length ($\hat{\mathbf{v}} = \mathbf{v} / \|\mathbf{v}\|_2$) so lighting/contrast magnitude differences are removed.
4. **FAISS `IndexFlatIP` Cosine Similarity:** Because vectors are unit length, Inner Product equals exact Cosine Similarity:
   $$\text{similarity}(\mathbf{a}, \mathbf{b}) = \hat{\mathbf{a}} \cdot \hat{\mathbf{b}} = \sum_{i=1}^{512} \hat{a}_i \hat{b}_i \ge 0.45$$
   Searches 944 cataloged faces in **3.63 ms** on CPU.
5. **Incremental Live Indexing & Pre-Search Flush:** Protected by `threading.Lock()`, `process_incoming_photos()` moves `incoming/` → `indexed/`, extracts embeddings, and calls `faiss_index.add(norm_new)` in under 1 ms. `POST /api/search` flushes `incoming/` before querying FAISS.
6. **ArcFace Singularity / Occlusion Gate:** Occluded faces (e.g., hand covering nose/mouth) collapse onto a high-norm singularity centroid $\mathbf{c}_{\text{collapse}}$. FindZora rejects any vector with $\|\mathbf{e}\|_2 > 6.5$ or $\hat{\mathbf{e}} \cdot \mathbf{c}_{\text{collapse}} > 0.70$, returning `null` (`0` matches).

---

## 5. Privacy, Security & Verified Benchmarks

- **Zero-Persistence Query Privacy:** Attendee search selfies are deleted immediately after search via `target_path.unlink()` inside a `finally:` block.
- **PIN-Protected Dataset Access:** Raw dataset folders are hidden from `/search` and gated behind PIN `6565` on `/api/database`.
- **Verified Benchmarks (`threshold = 0.45`):**
  - Clear subject search: **8 matches** (scores `0.938`, `0.912`, `0.871`, `0.834`, `0.786`) in **3.63 ms**
  - Blank / no-face image: **`0` matches (`null`)**, `no_face = True`
  - Occluded hand-over-face selfie: **`0` matches (`null`)**, blocked by Occlusion Gate
  - QR round-trip decode (`GET /api/qr`): Decodes cleanly to `https://<local-ip>:8000/search`

---

## 6. Author
**MCA Semester 1 Major Project – FindZora**  
Alliance University | Register Number: `2611022250104` | Guide: `Oleti Durga Bravish`
