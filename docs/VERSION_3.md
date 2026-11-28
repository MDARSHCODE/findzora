# FindZora – Version 3: Live Ingestion Pipeline & Incremental Auto-Indexing

**Senior Developer & AI Architect:** Antigravity AI Assistant  
**Project:** FindZora – AI-Powered Event Photo Discovery (MCA Major Project)  
**Status:** Implemented & Verified  

---

## 1. Executive Summary & Objective

In real-world wedding and event photography, photographers take hundreds or thousands of photos continuously throughout the day. Having to wait until the end of the event to manually transfer and index photos is impractical and prevents real-time attendee discovery.

**Version 3 introduces Live Ingestion & Incremental Indexing:**
1. **Cameraman Wi-Fi FTP Protocol**: Modern DSLR and mirrorless cameras (Sony, Canon, Nikon) automatically push photos over local Wi-Fi directly to the FindZora server laptop as each shot is taken.
2. **Separated Pipeline Queues**:
   - `dataset/incoming/` — Stage 1: Photos uploaded by camera or user (**Indexing Pending**).
   - `dataset/indexed/` — Stage 2: Photos whose faces have been detected and indexed (**Indexed Successfully**).
   - `dataset/quarantine/` — Corrupted or unreadable files.
3. **Incremental Vector Append**: Faces are indexed and added directly to the existing feature database without re-indexing the entire gallery from scratch.

---

## 2. Ingestion Flowchart & Architecture

```mermaid
flowchart TD
    Camera["DSLR / Mirrorless Camera\n(Wi-Fi FTP Client)"] -->|Uploads via FTP Port 2121| IngestServer["FindZora FTP Server\n(src/ftp_server.py)"]
    WebClient["Web / Manual Upload"] -->|Saves photo| IncomingDir["dataset/incoming/\n(Pending Index)"]
    IngestServer -->|Writes file| IncomingDir

    IncomingDir -->|Watchdog File Event| Watcher["Live Auto-Indexer Daemon\n(src/live_indexer.py)"]
    
    subgraph ProcessingPipeline ["Incremental Indexing Pipeline"]
        Watcher -->|Debounce / Wait for complete write| FileCheck["Validate Image Integrity"]
        FileCheck -->|Extract Faces| FaceDetector["RetinaFace + ArcFace\n(512-D Embeddings)"]
        FaceDetector -->|Append Vector| VectorStorage["index/embeddings.npy\nindex/faiss.index"]
        FaceDetector -->|Append Face Details| MetaStorage["index/metadata.json"]
    end

    ProcessingPipeline -->|Atomic Move| IndexedDir["dataset/indexed/\n(Indexed Successfully)"]
    ProcessingPipeline -.->|On Read Failure| QuarantineDir["dataset/quarantine/"]
```

---

## 3. Core Modules Implemented

| Module | Location | Purpose |
|---|---|---|
| **Queue Manager** | [`src/queue_manager.py`](file:///d:/findzora/src/queue_manager.py) | Manages atomic folder moves between `incoming/`, `indexed/`, and `quarantine/`. |
| **Cameraman FTP Server** | [`src/ftp_server.py`](file:///d:/findzora/src/ftp_server.py) | High-concurrency local FTP daemon (`pyftpdlib`) listening on port `2121`. |
| **Live Auto-Indexer** | [`src/live_indexer.py`](file:///d:/findzora/src/live_indexer.py) | Real-time file-system observer (`watchdog`) that detects incoming files and appends embeddings. |

---

## 4. How to Run Version 3

You can run Version 3 using two terminal windows side-by-side:

### Terminal 1: Start the Cameraman FTP Server
```powershell
python src/ftp_server.py --port 2121 --user cameraman --password findzora123
```
*Displays the laptop's local Wi-Fi IP (e.g. `192.168.1.15`). Configure this IP on your camera's FTP settings.*

### Terminal 2: Start the Live Auto-Indexer Daemon
```powershell
python src/live_indexer.py
```
*Watches `dataset/incoming/` continuously. As soon as a photo arrives, it detects faces, updates the index, and moves the photo into `dataset/indexed/`.*

---

## 5. Summary of Achievements

- [x] Full separation between "Pending Index" (`incoming/`) and "Indexed Successfully" (`indexed/`).
- [x] Zero duplicate re-indexing: New photos are incrementally appended in $\mathcal{O}(F)$ time where $F$ is the number of faces in the new image.
- [x] Multi-source ingestion: Supports camera auto-upload over Wi-Fi, web browser uploads, or manual folder drop.
- [x] Ready for Version 4 (FastAPI Backend + Next.js / React Frontend).
