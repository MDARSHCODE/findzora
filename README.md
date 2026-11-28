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
| **v2** | Persistent face embedding index (JSON + NumPy) | ✅ **Completed** |
| v3 | Multi-face & group photo support, quality checks | 🔜 Planned |
| v4 | Accuracy testing & optimisation (FAISS) | 🔜 Planned |
| v5 | FastAPI backend + Next.js frontend | 🔜 Planned |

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
