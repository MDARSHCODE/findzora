# FindZora – Algorithm Explanation
## Simple English Guide for MCA Students

---

## What is a Face Embedding?

Imagine you describe a person's face using 512 numbers. Each number represents something about the face — the distance between the eyes, the shape of the nose, the width of the jaw, and so on. This list of 512 numbers is called a **face embedding** (or feature vector).

```
Face Photo  →  [ArcFace Neural Network]  →  [0.231, -0.045, 0.782, ... 512 values]
                                                        ↑
                                             This is the face embedding
```

The key property:
- **Same person** → embeddings point in the same direction (similar)
- **Different people** → embeddings point in different directions (dissimilar)

---

## Step 1: Face Detection (RetinaFace)

**Problem:** Given a photograph, where exactly is the face?

**Solution:** RetinaFace is a trained neural network that scans the image at multiple scales and draws a bounding box around every face.

```
Original Photo          Detected Faces
┌────────────┐          ┌────────────┐
│            │          │  ┌──────┐  │
│  👤  👤   │  ───→    │  │face1 │  │  Bounding boxes
│            │          │  └──────┘  │
│            │          │  ┌──────┐  │
└────────────┘          │  │face2 │  │
                        │  └──────┘  │
                        └────────────┘
```

RetinaFace also finds 5 **landmark points** per face:
- Left eye centre
- Right eye centre  
- Nose tip
- Left mouth corner
- Right mouth corner

These landmarks are used for **face alignment** in the next step.

---

## Step 2: Face Alignment

**Why do we align faces?**  
If a person is tilting their head, or the face is at an angle, the neural network might not recognise it correctly. We normalise every face into the same standard position: eyes level, face centred, 112×112 pixels.

```
Original face (tilted)     →    Aligned face (standard)
      👤                               👤
   (angled)                          (level)
```

This step dramatically improves recognition accuracy.

---

## Step 3: ArcFace Embedding Generation

**What ArcFace does:**
1. Takes the aligned 112×112 face image as input.
2. Passes it through a deep neural network (ResNet-50 or ResNet-100).
3. Produces a 512-dimensional output vector.

```
Aligned Face  →  [Layer 1] → [Layer 2] → ... → [Layer N]  →  512-D Vector
 (112×112)      (convolution, batch norm, ReLU, residual)     (embedding)
```

**What is special about ArcFace?**  
During training, ArcFace uses a special loss function called **Additive Angular Margin Loss**. This forces the network to:
- Pull embeddings of the **same person** together (small angle between them).
- Push embeddings of **different people** apart (large angle between them).

The result is that ArcFace embeddings are very well-separated in 512-dimensional space.

---

## Step 4: Cosine Similarity

**How do we compare two faces?**  
We compute the **cosine similarity** between two embedding vectors.

```
cosine_similarity(A, B) = (A · B) / (|A| × |B|)
```

Where:
- `A · B` is the dot product (sum of element-wise products)
- `|A|` and `|B|` are the magnitudes (lengths) of the vectors

**Visual explanation:**

```
         B (same person)
        /
       / angle ≈ 10°  →  cosine ≈ 0.98 (very similar)
      /
     O ─────────── A (reference)
      \
       \ angle ≈ 80°  →  cosine ≈ 0.17 (different person)
        \
         C (different person)
```

---

## Step 5: Threshold-Based Matching

After computing similarity scores, we apply a threshold:

```
If similarity >= threshold:
    → Photo is a MATCH
Else:
    → Photo is NOT a match
```

**Default threshold: 0.40**

| Threshold | Effect |
|-----------|--------|
| 0.30 | Loose — more matches, more false positives |
| 0.40 | Balanced — good starting point |
| 0.55 | Strict — fewer matches, fewer false positives |

**Important:** The threshold is NOT a probability. A score of 0.80 does not mean "80% chance it is the same person". It is a cosine similarity value. Higher values indicate higher confidence, but the exact probability interpretation requires calibration on a labelled dataset.

---

## Why These Algorithms? (Alternative Comparison)

### Face Detection Alternatives

| Algorithm | Year | Accuracy | Speed | Notes |
|-----------|------|----------|-------|-------|
| Haar Cascade (OpenCV) | 2001 | Low | Very fast | Old, many false positives |
| DNN-SSD (OpenCV) | 2017 | Medium | Fast | Built into OpenCV |
| MTCNN | 2016 | Good | Slow | Landmark detection included |
| **RetinaFace** (chosen) | 2019 | Excellent | Moderate | State-of-the-art, handles small faces |
| MediaPipe | 2020 | Good | Very fast | Great for real-time, slightly less accurate |

### Face Recognition Alternatives

| Algorithm | Year | Accuracy | Notes |
|-----------|------|----------|-------|
| Eigenfaces (PCA) | 1991 | Very low | Historical, not usable for real applications |
| FaceNet | 2015 | Good | Triplet loss, good accuracy |
| VGGFace | 2015 | Medium | Older, less accurate |
| dlib ResNet | 2017 | Good | Needs cmake, hard to install |
| **ArcFace** (chosen) | 2019 | Excellent | State-of-the-art, easy via DeepFace |
| AdaFace | 2022 | Excellent | Newer, focus on low-quality faces |

---

## Full Version 1 Pipeline Diagram

```
  ┌─────────────────────────────────────────────────────┐
  │                    FindZora V1                       │
  └─────────────────────────────────────────────────────┘

  Input: query_person.jpg + gallery/ folder

  QUERY BRANCH:
  ┌──────────┐    ┌────────────┐    ┌──────────┐    ┌───────────┐
  │ Read img │ →  │ RetinaFace │ →  │  Align   │ →  │  ArcFace  │
  │  (PIL)   │    │  detect    │    │  face    │    │  512-D    │
  └──────────┘    └────────────┘    └──────────┘    └─────┬─────┘
                                                          │
                                               query_embedding
                                                          │
  GALLERY BRANCH (for each photo):                        │
  ┌──────────┐    ┌────────────┐    ┌──────────┐    ┌────▼──────┐
  │ Read img │ →  │ RetinaFace │ →  │  ArcFace │ →  │  Cosine   │
  │  (PIL)   │    │  detect    │    │  512-D   │    │ Similarity│
  └──────────┘    └────────────┘    └──────────┘    └─────┬─────┘
                                                          │
                                               max_similarity
                                                          │
                                               ┌──────────▼──────────┐
                                               │  score >= threshold? │
                                               │  YES → Add to match  │
                                               │  NO  → Skip          │
                                               └─────────────────────┘

  Output: Ranked list of matching photographs
```

---

*This document is part of FindZora MCA project documentation.*  
*Written in simple English for academic understanding.*
