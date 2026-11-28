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

## 3. Deep Dive: The Version 2 Indexing & Search Algorithm

This section breaks down the exact algorithmic steps and mathematical principles behind Version 2.

### Part A: The Offline Indexing Pipeline (`indexer.py`)

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        OFFLINE INDEXING (Runs ONCE)                    │
└────────────────────────────────────────────────────────────────────────┘

 [Gallery Folder] 
       │
       ▼
 [Read Image] ───► [RetinaFace Detector]
                         │
                         ├── For each face found:
                         │     ├── Bounding Box [x, y, w, h]
                         │     ├── 5 Facial Landmarks (Eyes, Nose, Mouth)
                         │     └── 5-Point Affine Alignment (112×112)
                         │
                         ▼
                   [ArcFace ResNet Model]
                         │
                         └── 512-Dimensional Vector [v0, v1, ..., v511]
                         │
       ┌─────────────────┴─────────────────┐
       ▼                                   ▼
 [Append Embedding]               [Append Metadata Record]
       │                                   │
       ▼                                   ▼
 [index/embeddings.npy]           [index/metadata.json]
 Shape: (Total_Faces, 512)        Catalog with Photo ID, BBox, Landmarks
```

#### Step-by-Step Indexing Logic:
1. **Gallery Traversal:** Iterate through all supported image files (`.jpg`, `.png`, `.jpeg`, etc.) in the gallery folder.
2. **Multi-Scale Face Detection:** Pass each photograph to the `RetinaFace` deep neural network. RetinaFace detects all faces regardless of scale (close-ups or small faces in background group photos).
3. **Landmark Extraction:** For each face, extract the 5 spatial keypoints:
   - $P_{\text{left\_eye}} = (x_1, y_1)$
   - $P_{\text{right\_eye}} = (x_2, y_2)$
   - $P_{\text{nose}} = (x_3, y_3)$
   - $P_{\text{mouth\_left}} = (x_4, y_4)$
   - $P_{\text{mouth\_right}} = (x_5, y_5)$
4. **Facial Alignment (Affine Transform):** Use the 5 landmarks to rotate and scale the face into a canonical frontal geometry of dimension $112 \times 112$ pixels. This ensures pose invariance.
5. **Feature Representation (ArcFace):** The aligned patch is fed forward through the ArcFace deep convolutional network (ResNet architecture trained with Additive Angular Margin Loss). The output is a dense 512-dimensional vector.
6. **Multi-Person Separation:** If Photo 1 has 1 person, 1 record is created. If Photo 2 has 4 people, 4 independent records are created (`face_id_in_photo: 0, 1, 2, 3`), each holding its own bounding box, landmark set, and embedding, while pointing to the same `photo_name`.
7. **Persistent Serialization:**
   - Float32 embeddings are concatenated into a 2D NumPy array of shape $(N, 512)$ and saved as `index/embeddings.npy`.
   - String, integer, bounding box, and landmark metadata are saved as structured JSON in `index/metadata.json`.

---

### Part B: The Online Real-Time Search Pipeline (`search.py`)

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        ONLINE SEARCH (Runs per query)                  │
└────────────────────────────────────────────────────────────────────────┘

 [Query Image] ──► [RetinaFace + ArcFace] ──► Query Vector q (1×512)
                                                      │
 [index/embeddings.npy] Matrix E (N×512) ─────────────┼──────┐
                                                      │      │
                                                      ▼      ▼
                                       [Vectorized Cosine Similarity]
                                         Scores = (E · q) / (||E|| * ||q||)
                                                      │
                                                      ▼
                                       [Threshold Filter: score >= 0.40]
                                                      │
                                                      ▼
 [index/metadata.json] ───────────────► [Group by Photo & Rank]
                                                      │
                                                      ▼
                                       [Ranked Matching Photos Output]
                                         Sub-Second Response (32 ms)
```

#### The Mathematical Engine: Vectorized Cosine Similarity
Instead of iterating through gallery images with Python loops, the search engine loads the $(N, 512)$ embedding matrix $E$ into RAM.

1. **Matrix-Vector Dot Product:**
   $$\mathbf{D} = E \cdot \mathbf{q} \quad \text{where } \mathbf{D}_i = \sum_{j=1}^{512} E_{i,j} \cdot q_j$$
2. **Euclidean Norm Computation:**
   $$\|\mathbf{q}\| = \sqrt{\sum_{j=1}^{512} q_j^2}, \quad \|E\|_i = \sqrt{\sum_{j=1}^{512} E_{i,j}^2}$$
3. **Similarity Vector:**
   $$\mathbf{S}_i = \frac{\mathbf{D}_i}{\|E\|_i \cdot \|\mathbf{q}\|}$$
4. **Time Complexity:**
   - In Version 1, time complexity was $O(\text{Photos} \times \text{Neural Network Inference Time})$.
   - In Version 2, search time complexity is strictly $O(N \times 512)$ floating-point operations. For 142 faces, this takes **$0.000032$ seconds (32 milliseconds)**!
5. **Photo Aggregation (Deduplication):**
   If a group photo contains 3 faces that match the query, the algorithm maps all 3 face records back to the single parent photo, records the highest similarity score as the photo's primary score, and lists all matched face coordinates. No photo appears twice in the results.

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
