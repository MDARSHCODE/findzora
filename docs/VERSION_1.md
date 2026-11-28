# FindZora – Version 1 Documentation
## Basic Face Recognition: Query vs Gallery

**Version:** 1.0  
**Date:** November 2026  
**Status:** ✅ Implemented and Tested  
**Branch:** `feature/v1-basic-recognition`

---

## 1. What We Wanted to Achieve

The goal of Version 1 is to prove that the core face recognition system works correctly.

Specifically:

- Accept **one query photograph** (the person we want to find).
- Accept **one gallery folder** containing approximately 10–30 event photographs.
- Detect faces in all images.
- Compare the query face against all gallery faces.
- Display the photographs that most likely contain the query person.

This is the foundation for all future versions. If this step does not work, nothing else will.

---

## 2. What We Implemented

A single Python script (`src/main.py`) that:

1. Reads the query image from the command line.
2. Detects the face in the query image using RetinaFace.
3. Generates a 512-dimensional ArcFace embedding for the query face.
4. Reads all photographs from the gallery folder.
5. For each gallery photograph, detects all faces.
6. Generates ArcFace embeddings for each gallery face.
7. Computes cosine similarity between the query embedding and each gallery face.
8. A gallery photo is marked as a **match** if any face inside it exceeds the similarity threshold.
9. Displays ranked results with scores, statistics, and processing time.

---

## 3. Which Algorithms We Used

### A. Face Detection – RetinaFace

**What it does:**  
RetinaFace scans an image and draws a bounding box around every face it finds. It also detects five facial landmarks (left eye, right eye, nose, left corner of mouth, right corner of mouth).

**How it works (simple explanation):**  
RetinaFace is a deep neural network trained to find faces. It uses a technique called a Feature Pyramid Network (FPN), which looks at the image at multiple scales – so it can detect both large faces (close-up) and small faces (far away in a group photo). It is accurate even for partially obscured or angled faces.

**Why we chose RetinaFace instead of alternatives:**

| Method | Accuracy | Speed | Notes |
|--------|----------|-------|-------|
| **RetinaFace** (chosen) | ★★★★★ | Moderate | Best accuracy, handles small and angled faces |
| OpenCV Haar Cascade | ★★☆☆☆ | Fast | Old method, many false positives |
| OpenCV DNN (SSD) | ★★★☆☆ | Fast | Decent, included in OpenCV |
| MTCNN | ★★★★☆ | Slow | Good but slower than RetinaFace |
| MediaPipe | ★★★★☆ | Very fast | Good for real-time, less accurate on group photos |

---

### B. Face Recognition – ArcFace

**What it does:**  
ArcFace takes a cropped and aligned face image (112×112 pixels) and converts it into a list of 512 numbers. This list is called an **embedding** or **feature vector**. Faces of the same person will produce embeddings that are close together; faces of different people will produce embeddings that are far apart.

**How it works (simple explanation):**  
ArcFace is a deep neural network (usually ResNet-50 or ResNet-100) trained on millions of face images. During training, it uses a special loss function called **Additive Angular Margin Loss (ArcFace Loss)**. This loss function pushes the embeddings of the same person closer together and pushes embeddings of different people further apart — measured as the angle between vectors in 512-dimensional space.

The result: even if two photos of the same person are taken at different angles, in different lighting, with different expressions — the embeddings are still close to each other.

**Why we chose ArcFace instead of alternatives:**

| Method | Accuracy | Notes |
|--------|----------|-------|
| **ArcFace** (chosen) | ★★★★★ | State-of-the-art, free, easy via DeepFace |
| FaceNet | ★★★★☆ | Good, also available in DeepFace |
| VGGFace | ★★★☆☆ | Older, lower accuracy |
| dlib (ResNet) | ★★★★☆ | Requires cmake build, harder to install |
| OpenFace | ★★★☆☆ | Older, less maintained |

ArcFace was chosen because:
- State-of-the-art accuracy on standard benchmarks.
- Pre-trained model is free to download (non-commercial academic use).
- Installed automatically through DeepFace — no manual model downloading or cmake required.
- Well-documented and widely used in academic projects.

---

### C. Similarity Metric – Cosine Similarity

**What it does:**  
Cosine similarity measures how similar two embedding vectors are by computing the cosine of the angle between them.

**Formula:**

$$\text{cosine\_similarity}(A, B) = \frac{A \cdot B}{\|A\| \cdot \|B\|}$$

**Range:** −1 to +1  
(In practice, face embeddings are always positive, so range is 0 to 1.)

| Score | Meaning |
|-------|---------|
| ~1.0 | Very likely the same person |
| ~0.7 | Probably the same person |
| ~0.4 | Threshold zone (default boundary) |
| ~0.2 | Probably different people |
| ~0.0 | Very different people |

**Why cosine and not Euclidean distance?**  
ArcFace is trained with angular margin loss. This means the meaningful information is in the direction of the embedding vector, not its length. Cosine similarity captures this directional relationship perfectly.

---

## 4. Which Python Libraries We Used

| Library | Version | Purpose |
|---------|---------|---------|
| `deepface` | ≥ 0.0.93 | Unified wrapper for RetinaFace + ArcFace |
| `tensorflow` | ≥ 2.16 | Deep learning backend for ArcFace inference |
| `numpy` | ≥ 1.26 | Cosine similarity computation |
| `opencv-python` | ≥ 4.9 | Image reading, format validation |
| `tqdm` | ≥ 4.66 | Progress bar for gallery processing |
| `matplotlib` | ≥ 3.8 | Reserved for optional visualisation |
| `scikit-learn` | ≥ 1.4 | Available if needed for metric utilities |
| `Pillow` | ≥ 10.0 | Used internally by DeepFace |

**Why DeepFace?**  
DeepFace is a wrapper library that bundles together multiple face detection and recognition models. Instead of manually downloading model weights, writing pre-processing code, and integrating multiple separate libraries, DeepFace handles all of this in one clean API call. It is well-maintained, widely used in academic work, and has an MIT-compatible licence.

---

## 5. How the Implementation Works

```
           ┌────────────────────────┐
           │   User provides:       │
           │   • query image path   │
           │   • gallery folder     │
           │   • threshold (0.40)   │
           └──────────┬─────────────┘
                      │
           ┌──────────▼─────────────┐
           │  Read query image      │
           │  Detect face (Retina)  │
           │  Generate ArcFace emb  │  → 512-D vector
           └──────────┬─────────────┘
                      │
           ┌──────────▼─────────────┐
           │  For each gallery img: │
           │  • Read image          │
           │  • Detect all faces    │
           │  • Generate embeddings │
           │  • Compute cosine sim  │
           │  • If max_sim ≥ thresh │  → Add to matches
           └──────────┬─────────────┘
                      │
           ┌──────────▼─────────────┐
           │  Sort matches by score │
           │  Display ranked result │
           └────────────────────────┘
```

**Key design decisions:**
- If a gallery photo has multiple faces, we compare the query against ALL of them and use the highest score. This prepares us for group photos in Version 3.
- If the query image contains multiple faces, we use only the first detected face and warn the user.
- Photos that fail to load are reported separately and do not crash the program.
- Photos with no detectable face are skipped (not counted as failures).

---

## 6. What Problems We Faced

*(This section will be updated after testing.)*

| Problem | Cause | Solution |
|---------|-------|---------|
| — | — | — |

---

## 7. How We Solved Those Problems

*(Updated after testing.)*

---

## 8. Test Cases

| Test Case | Description | Expected Result |
|-----------|-------------|-----------------|
| TC-01 | Valid query image with clear face, matching photos in gallery | Matching photos returned with scores |
| TC-02 | Query image with no detectable face | Warning message, no search performed |
| TC-03 | Gallery contains photos with no faces | Skipped silently, not counted as error |
| TC-04 | Invalid/corrupt gallery image | Reported in failed list, program continues |
| TC-05 | Non-existent query image path | Error message, program exits cleanly |
| TC-06 | Non-existent gallery folder | Error message, program exits cleanly |
| TC-07 | Low threshold (0.20) | More results, possibly false positives |
| TC-08 | High threshold (0.60) | Fewer results, fewer false positives |
| TC-09 | Gallery image containing multiple people | All faces extracted, matched independently |

---

## 9. Actual Results

**Test Run Execution Date:** 28 November 2026  
**Query Image:** `dataset/query/image.png`  
**Gallery Size:** 30 photographs (`dataset/gallery/`)  
**Threshold:** 0.40  
**Detector:** RetinaFace  
**Recognition Model:** ArcFace (512-D embeddings)

### Actual Terminal Output:
```text
══════════════════════════════════════════════════════════════
  F I N D Z O R A   –   S E A R C H   R E S U L T S
══════════════════════════════════════════════════════════════
  Query image          : image.png
  Query face detected  : YES ✓
  Recognition model    : ArcFace  (512-D embeddings)
  Detection backend    : retinaface
  Similarity threshold : 0.40
──────────────────────────────────────────────────────────────
  Gallery photos processed : 30
  Total faces detected     : 145
  Images failed / skipped  : 0
  Matching photos found    : 15
  Processing time          : 183.74 seconds (including model load)
──────────────────────────────────────────────────────────────

  Matching Photographs (ranked by similarity):

   1. image.png                      Score: 1.0000  |████████████████████|
   2. image copy 12.png              Score: 0.7254  |██████████████      |
   3. image copy 6.png               Score: 0.7113  |██████████████      |
   4. image copy 4.png               Score: 0.6997  |█████████████       |
   5. image copy.png                 Score: 0.6756  |█████████████       |
   6. image copy 7.png               Score: 0.6721  |█████████████       |
   7. image copy 2.png               Score: 0.5676  |███████████         |
   8. image copy 13.png              Score: 0.5568  |███████████         |
   9. image copy 8.png               Score: 0.5502  |███████████         |
  10. image copy 9.png               Score: 0.5375  |██████████          |
  11. image copy 3.png               Score: 0.5368  |██████████          |
  12. image copy 14.png              Score: 0.5343  |██████████          |
  13. image copy 10.png              Score: 0.5290  |██████████          |
  14. image copy 11.png              Score: 0.5232  |██████████          |
  15. image copy 5.png               Score: 0.4667  |█████████           |
══════════════════════════════════════════════════════════════
```

**Key Findings:**
- Query face detected on first pass.
- 145 faces located across 30 photos with RetinaFace.
- Exactly matched reference image at `1.0000`.
- Top candidates clustered in the range `0.67` to `0.73`.
- No image failures or unhandled exceptions.

---

## 10. Current Limitations

| Limitation | Impact | Plan |
|------------|--------|------|
| Gallery is re-processed every search | Slow for large galleries | Fixed in Version 2 (persistent index) |
| Only one face per query image | Minor | Acceptable for Version 1 |
| Group photos with many faces are slow | Each face runs ArcFace forward pass | Optimised in Version 4 |
| No duplicate-detection in gallery | Same photo could appear twice | Handled in Version 2 |
| No face quality check | Blurry/small faces may cause false positives | Added in Version 3 |
| Terminal-only output | No visual display of matched photos | Optional Matplotlib visualisation available |

---

## 11. What We Will Implement Next (Version 2)

Version 2 will implement **persistent face embedding indexing**:

1. Scan all gallery photos once and extract all face embeddings.
2. Save embeddings to a `.npy` file (NumPy array).
3. Save photo metadata (filename, face bounding box, face ID) to JSON.
4. Future searches load the saved index — no need to re-process gallery.
5. Only the query image is processed fresh each time.

This will make searches dramatically faster for large galleries.

---

## Privacy Considerations

FindZora processes **biometric data** (face embeddings). For development:

- Use only photographs for which you have explicit permission.
- Do not commit photographs or embeddings to public version control.
- Add `dataset/` to `.gitignore` to prevent accidental uploads.
- Embeddings are mathematical representations of faces; they are biometric data and must be protected.
- In a real deployment, users must be informed and must consent before their face data is processed.

---

*Document maintained by: FindZora Development Team*  
*Last updated: November 2026*
