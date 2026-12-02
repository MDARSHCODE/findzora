# FindZora
## AI-Powered Face Recognition and Intelligent Event Photo Discovery

> **MCA Project** | Python Backend | Face Recognition | Computer Vision

---

## What is FindZora?

FindZora is an AI-powered event photo discovery system. At Indian weddings, college functions, and other large gatherings, photographers capture hundreds or thousands of photographs. Attendees struggle to find their own photos among the crowd.

FindZora solves this problem using **facial recognition**:

1. An organiser uploads all event photographs.
2. FindZora detects faces and generates numerical **face embeddings**.
3. An attendee provides a selfie (query photograph).
4. FindZora compares the selfie against all stored embeddings.
5. The system returns only the photographs containing that person.

---

## Development Status

| Version | Description | Status |
|---------|-------------|--------|
| **v1** | Basic face recognition (query vs gallery) | ✅ Completed |
| **v2** | Persistent face embedding index (JSON + NumPy) | ✅ Completed |
| **v3** | Multi-face & group photo support, quality checks | ✅ Completed |
| **v4** | Sub-millisecond FAISS vector search & FastAPI backend | ✅ Completed |
| **v5** | Interactive React Attendee Portal & DSLR Cameraman Hub | ✅ Completed |
| **v6.0** | **Final Production Release** (3-tab Cameraman Hub, Instant Live Indexing, OpenCV QR + Tkinter Popup, Mobile-Responsive Attendee Search) | ✅ **Completed** |

---

## Quick Start – Version 6.0 (Production Server)

```powershell
python -m backend.api --port 8000
```

- **Attendee Discovery:** `https://<your-local-ip>:8000/search` (and `/home`) — strictly **Home**, **Saved**, and **Settings**
- **Cameraman Hub:** `https://<your-local-ip>:8000/cameraman` — **Capture**, **Dataset** (PIN: `6565`), and **QR Code**
- **Master Documentation:** `https://<your-local-ip>:8000/docs`
- **Instant Startup QR Popup:** Automatically opens a Tkinter window on the host machine so attendees can scan immediately.

---

## How FindZora Works — Algorithms, Techniques & Mathematical Formulas (Simple English)

FindZora turns any photograph into **pure math** so a computer can recognize a person in milliseconds, even in large crowds, different lighting, or different camera angles. Below is every algorithm, technique, and formula used under the hood, explained in plain English.

### 1. Face Detection & Alignment — **RetinaFace**
- **What it does:** Before recognizing *who* is in a photo, FindZora must find *where* the faces are. **RetinaFace** is a single-stage deep learning face detector that scans the entire image at multiple scales (so it catches both close-up selfies and small faces in the back of a group photo).
- **5-Point Facial Landmarks:** For every face found, RetinaFace pinpoints 5 key coordinates:
  1. Left eye
  2. Right eye
  3. Nose tip
  4. Left mouth corner
  5. Right mouth corner
- **Affine Alignment:** Using the two eye coordinates, FindZora rotates and crops the face so the eyes are always level and centered before recognition.
- **Strict Non-Face Rejection (`enforce_detection=True` & Confidence $\ge 0.70$):** If an image has no real human face (for example, a wall, blank screen, or blurry object), RetinaFace rejects it so the system returns `null` (`0` matches) instead of guessing random photos.

---

### 2. Turning a Face into Numbers — **ArcFace (512-D Deep Embedding)**
- **What it does:** A computer cannot compare pixels directly (smiling, glasses, or lighting changes every pixel). Instead, **ArcFace** (Additive Angular Margin Loss, built on a ResNet-style Convolutional Neural Network) converts an aligned face image into a list of **512 floating-point numbers** called a **face embedding** ($\mathbf{v} \in \mathbb{R}^{512}$).
- **Why ArcFace is accurate:** During training, ArcFace forces embeddings of the *same person* to stay tightly clustered together by adding an **angular margin penalty ($m$)** inside the softmax angle:

$$\mathcal{L}_{\text{ArcFace}} = -\log \frac{e^{s \cos(\theta_{y_i} + m)}}{e^{s \cos(\theta_{y_i} + m)} + \sum_{j \neq y_i} e^{s \cos(\theta_j)}}$$

- **In simple English:**
  - $\theta_{y_i}$ is the angle between a face and its true identity center.
  - $m$ is an extra "safety angle margin" that pushes different people farther apart and pulls photos of the same person closer together.
  - $s$ is a scaling factor that sharpens the confidence.
  - **Result:** Two photos of *you* (even with different expressions or lighting) produce nearly the same 512 numbers, while someone else produces a completely different 512 numbers.

---

### 3. Making Every Face Vector Fair to Compare — **L2 Normalization**
- **What it does:** Before storing or searching any 512-number vector $\mathbf{v}$, FindZora scales it so its total geometric length equals exactly **1** (a "unit vector" on a 512-dimensional sphere).

$$\hat{\mathbf{v}} = \frac{\mathbf{v}}{\|\mathbf{v}\|_2} = \frac{\mathbf{v}}{\sqrt{\sum_{i=1}^{512} v_i^2}}$$

- **In simple English:** Dividing each number by the vector's total length removes raw magnitude differences (such as image brightness or contrast) so only the **direction/angle** of the face features is compared.

---

### 4. Sub-Millisecond Face Matching — **Cosine Similarity & FAISS `IndexFlatIP`**
- **What it does:** Once all event faces are stored as unit vectors in **FAISS** (Facebook AI Similarity Search), FindZora compares your selfie vector $\hat{\mathbf{a}}$ against every stored face vector $\hat{\mathbf{b}}$ using **Cosine Similarity**:

$$\text{similarity}(\mathbf{a}, \mathbf{b}) = \cos(\theta) = \frac{\mathbf{a} \cdot \mathbf{b}}{\|\mathbf{a}\|_2 \|\mathbf{b}\|_2} = \hat{\mathbf{a}} \cdot \hat{\mathbf{b}} = \sum_{i=1}^{512} \hat{a}_i \hat{b}_i$$

- **Why `IndexFlatIP` (Inner Product) is so fast:** Because both $\hat{\mathbf{a}}$ and $\hat{\mathbf{b}}$ are already L2-normalized ($\|\hat{\mathbf{a}}\|_2 = \|\hat{\mathbf{b}}\|_2 = 1$), the **Inner Product** ($\sum \hat{a}_i \hat{b}_i$) is mathematically **identical** to Cosine Similarity! FAISS computes this dot product across hundreds or thousands of faces in **~1–5 milliseconds** using SIMD/vectorized CPU instructions.
- **Score Meaning:**
  - `1.0` = Exact same face image
  - `0.45 – 0.95` = Same person (different angles/lighting)
  - `< 0.45` = Different person
- **Match Decision Rule (Threshold $\tau = 0.45$):**

$$\text{Match} = \begin{cases} \text{Yes (Include Photo)}, & \text{if } \hat{\mathbf{a}} \cdot \hat{\mathbf{b}} \ge \tau \quad (\text{default } \tau = 0.45) \\ \text{No (Ignore)}, & \text{if } \hat{\mathbf{a}} \cdot \hat{\mathbf{b}} < \tau \end{cases}$$

  If no stored face reaches $\ge 0.45$, FindZora returns **`null` (`0` matches)** and shows zero unrelated photos.

---

### 5. Instant Live Cameraman Indexing — **Incremental FAISS Add & Pre-Search Flush**
- **How it works:**
  1. When the cameraman snaps a photo on `/cameraman`, it uploads to `dataset/Primary_Dataset_Live/incoming/`.
  2. A thread-safe background task (`process_incoming_photos()` protected by `threading.Lock`) moves the snap to `indexed/`, extracts its RetinaFace + ArcFace embeddings, and calls `faiss_index.add(...)` **incrementally** without rebuilding the entire index.
  3. Whenever an attendee clicks **Search** (`/api/search`), the server automatically flushes any pending photos in `incoming/` first, guaranteeing that a photo taken just moments earlier is immediately searchable.
  4. On server startup, `engine.warmup()` pre-loads RetinaFace and ArcFace into RAM so the first search has no cold-start delay.

---

### 6. Offline QR Code Generation — **OpenCV `QRCodeEncoder` + Quiet Zone**
- **How it works:** Using OpenCV's native `cv2.QRCodeEncoder`, FindZora encodes `https://<local-ip>:<port>/search` into a binary QR matrix, scales it cleanly with `INTER_NEAREST` (keeping pixel edges razor-sharp), and adds a **24px pure white quiet zone** (`cv2.copyMakeBorder`) around all four sides so any mobile phone camera can scan it reliably offline.

---

### 7. Security & Privacy Techniques
- **Zero-Persistence Query Privacy:** Attendee search selfies are written to a temporary file only for embedding extraction and are immediately deleted in a `finally:` block right after `/api/search` finishes.
- **Self-Signed LAN HTTPS:** Automatically generates `certs/cert.pem` and `certs/key.pem` so mobile browsers allow `getUserMedia` camera access over local Wi-Fi.
- **PIN-Protected Dataset Partition (`6565`):** Raw event dataset folders are hidden from `/search` and accessible only inside the `/cameraman` **Dataset** tab after verifying PIN `6565`.

---

## Quick Start – Version 1

### 1. Prerequisites

- Python 3.10 or higher
- pip

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note:** On first run, DeepFace will automatically download the ArcFace model (~94 MB) into `~/.deepface/weights/`. This is a one-time download.

### 3. Add Your Photographs

```
findzora/
  dataset/
    gallery/        ← Put all event photos here
      photo_001.jpg
      photo_002.jpg
      ...
    query/          ← Put the person's photo here
      query_person.jpg
```

### 4. Run Face Search

```bash
python src/main.py --query dataset/query/query_person.jpg --gallery dataset/gallery
```

**With a custom threshold:**

```bash
python src/main.py --query dataset/query/query_person.jpg --gallery dataset/gallery --threshold 0.40
```

### 5. Example Output

```
╔══════════════════════════════════════════════════════════════╗
║           F I N D Z O R A   –   F A C E   S E A R C H       ║
║      AI-Powered Event Photo Discovery  |  Version 1.0        ║
╚══════════════════════════════════════════════════════════════╝

  Query   : dataset/query/query_person.jpg
  Gallery : dataset/gallery
  Threshold (cosine similarity): 0.40
  Detector: retinaface  |  Model: ArcFace

  Analysing query image: query_person.jpg
  ✓  Query face detected and embedding extracted (dim=512).

  Scanning gallery: 20 photographs …

  Processing: 100%|████████████████| 20/20 [00:12<00:00, photo]

══════════════════════════════════════════════════════════════
  F I N D Z O R A   –   S E A R C H   R E S U L T S
══════════════════════════════════════════════════════════════
  Query image          : query_person.jpg
  Query face detected  : YES ✓
  Recognition model    : ArcFace  (512-D embeddings)
  Detection backend    : retinaface
  Similarity threshold : 0.40
────────────────────────────────────────────────────────────
  Gallery photos processed : 20
  Total faces detected     : 26
  Images failed / skipped  : 0
  Matching photos found    : 3
  Processing time          : 14.52 seconds
────────────────────────────────────────────────────────────

  Matching Photographs (ranked by similarity):

   1. photo_004.jpg          Score: 0.7821  |████████████████    |
   2. photo_009.jpg          Score: 0.6540  |█████████████       |
   3. photo_015.jpg          Score: 0.4312  |████████            |
```

---

## Project Structure

```
findzora/
├── dataset/
│   ├── gallery/            # Event photographs
│   └── query/              # Query (search) photographs
├── src/
│   └── main.py             # Main face search script (Version 1)
├── docs/
│   ├── VERSION_1.md        # Version 1 documentation
│   ├── ALGORITHM_EXPLANATION.md
│   └── INSTALLATION_GUIDE.md
├── tests/
│   └── test_v1_smoke.py    # Smoke tests (no model download needed)
├── models/                 # Reserved for downloaded model files
├── requirements.txt
└── README.md
```

---

## Technology Stack (Version 1)

| Component | Library | Purpose |
|-----------|---------|---------|
| Face Detection | DeepFace + RetinaFace | Locate faces in images |
| Face Recognition | ArcFace (via DeepFace) | Generate 512-D face embeddings |
| Similarity Metric | Cosine Similarity (NumPy) | Compare face embeddings |
| Image Processing | OpenCV | Read images, pre-checks |
| Progress Display | tqdm | Gallery processing progress bar |

---

## Documentation

See the [`docs/`](docs/) folder for detailed explanations:

- [Version 1 Documentation](docs/VERSION_1.md)
- [Algorithm Explanation](docs/ALGORITHM_EXPLANATION.md)
- [Installation Guide](docs/INSTALLATION_GUIDE.md)

---

## Privacy Notice

FindZora processes biometric face data. For development:
- Use only photographs for which you have permission.
- Do not commit private photographs to version control.
- Do not upload face embeddings to public repositories.
- See [`docs/VERSION_1.md`](docs/VERSION_1.md) for full privacy notes.

---

## Author

MCA Student Project — FindZora  
Built with Python, DeepFace, ArcFace, and OpenCV.
