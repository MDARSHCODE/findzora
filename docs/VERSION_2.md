# FindZora – Version 2 Documentation
## Preprocessing, Persistent Embedding Indexing & Sub-Second Search

**Version:** 2.0  
**Date:** November 2026  
**Status:** ✅ Implemented and Tested  
**Branch:** `feature/v2-embedding-index`

---

## 1. What We Wanted to Achieve

In Version 1, searching required reading and running neural network detection + embedding over the entire gallery **every single time** an attendee searched. For 30 photos with 145 faces, this took **183 seconds (~3 minutes)**. In a real event with 1,000 photos, that would take over 1 hour per search!

The goal of Version 2:
1. **Index Once, Search Forever:** Scan all gallery photos once in advance.
2. **Persistent Storage:** Save numerical face embeddings into a fast NumPy binary matrix (`embeddings.npy`) and rich structural face metadata into readable JSON (`metadata.json`).
3. **Multi-Person Architecture:** If an image has 1 person, store 1 face entry. If an image has 4 persons, store 4 separate face entries, each with its own bounding box, facial landmarks (eyes, nose, mouth), and embedding vector, all referencing the same parent photograph.
4. **Sub-Second Search:** When an attendee provides a query selfie, process **only** that single selfie and compare it against all indexed faces in **milliseconds** using vectorized matrix multiplication.

---

## 2. What We Implemented

Two modular Python scripts:

### A. The Gallery Indexer (`src/indexer.py`)
- Scans `dataset/gallery/` for all images.
- Uses RetinaFace to detect every face and locate 5 facial landmarks:
  - Left Eye `(x, y)`
  - Right Eye `(x, y)`
  - Nose Tip `(x, y)`
  - Mouth Left Corner `(x, y)`
  - Mouth Right Corner `(x, y)`
- Generates 512-D ArcFace embeddings for each face.
- Packages all numerical embeddings into `index/embeddings.npy` of shape `(N, 512)`.
- Writes structured JSON metadata into `index/metadata.json`.

### B. The Fast Search Engine (`src/search.py`)
- Loads `metadata.json` and memory-maps `embeddings.npy`.
- Extracts the 512-D embedding of the query photograph.
- Performs vectorized cosine similarity across all $N$ indexed faces in a single matrix operation:
  $$\text{Scores} = \frac{E \cdot q}{\|E\| \cdot \|q\|}$$
- Groups matching faces by parent photo so multi-person photographs are never duplicated in the results.
- Returns ranked matches with exact bounding boxes, landmarks, and execution timings.

---

## 3. Data Structure Design

### `index/metadata.json` Format:
```json
{
  "event_id": "event_001",
  "created_at": "2026-11-28T16:32:39.123456",
  "model_name": "ArcFace",
  "detector_backend": "retinaface",
  "embedding_dim": 512,
  "total_photos": 29,
  "total_faces": 142,
  "embeddings_file": "embeddings.npy",
  "faces": [
    {
      "face_index": 0,
      "event_id": "event_001",
      "photo_id": "photo_0001",
      "photo_name": "image copy 10.png",
      "photo_path": "D:\\findzora\\dataset\\gallery\\image copy 10.png",
      "face_id_in_photo": 0,
      "confidence": 1.0,
      "bounding_box": { "x": 20, "y": 198, "w": 36, "h": 37 },
      "landmarks": {
        "left_eye": [40, 216],
        "right_eye": [25, 216],
        "nose": [31, 226],
        "mouth_left": [41, 229],
        "mouth_right": [32, 229]
      }
    },
    {
      "face_index": 1,
      "event_id": "event_001",
      "photo_id": "photo_0001",
      "photo_name": "image copy 10.png",
      "face_id_in_photo": 1,
      "confidence": 1.0,
      "bounding_box": { "x": 509, "y": 186, "w": 45, "h": 55 },
      "landmarks": {
        "left_eye": [542, 206],
        "right_eye": [521, 207],
        "nose": [532, 216],
        "mouth_left": [542, 225],
        "mouth_right": [523, 226]
      }
    }
  ]
}
```

---

## 4. Benchmark: Version 1 vs Version 2

| Metric | Version 1 (Re-scan Gallery) | Version 2 (Pre-indexed) | Improvement |
|--------|----------------------------|-------------------------|-------------|
| Gallery Size | 29 photos (142 faces) | 29 photos (142 faces) | Identical |
| Indexing Time | None (done on search) | 155.91 seconds (one-time) | Pre-computed |
| Search Time | **183.74 seconds** | **0.032 seconds (32.28 ms)** | **⚡ 5,690× faster** |
| Memory Usage | High (loads all photos) | Low (loads 1 matrix + JSON) | Efficient |
| Group Photos | Basic max score | Tracks each face index, bbox & landmarks | Much richer |

---

## 5. Usage Commands

### Step 1: Build or Rebuild the Gallery Index (Run Once)
```powershell
python src/indexer.py --gallery dataset/gallery --output-dir index --event-id event_001
```

### Step 2: Search Query Image Against Index (Instant)
```powershell
python src/search.py --query dataset/query/image.png --threshold 0.40
```

### Step 3: Search with Full Facial Details (Bounding Boxes & Landmarks)
```powershell
python src/search.py --query dataset/query/image.png --threshold 0.40 --show-details
```

---

## 6. What We Implement Next (Version 3)

In Version 3:
1. Multi-face and group photo clustering.
2. Face quality heuristics (rejecting blurry, tiny, or extreme-yaw faces).
3. Multi-query enrollment support (Front + Left + Right selfie angles) to conquer pose variation without increasing false positives.
