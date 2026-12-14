# FindZora – Complete Presenter Guide (`presenting.md`)

> **Who is this file for?**  
> This guide is written for **anyone presenting FindZora** — even if you do **not** know coding or the "ABCs of technology." Read this once before your presentation, and you will be able to explain the entire project clearly, run the live demo in one command, and answer any evaluator question with confidence.

---

## 1. The Big Idea in 30 Seconds (Plain English)
Imagine you go to a wedding or college fest. Photographers click **3,000 photos**. Later, finding *your own* photos in a huge Google Drive folder takes hours, and everyone else can see your photos too.

**FindZora fixes this:**
1. The cameraman clicks a photo on their phone/camera.
2. Within seconds, FindZora's AI reads the faces in that photo on your laptop (**no internet or cloud needed!**).
3. You scan a **QR code** on your phone, take a quick **selfie**, and FindZora instantly shows **only the photos you are in** — in **3.63 milliseconds**.
4. Your selfie is **deleted immediately** after searching so your privacy is 100% safe.

---

## 2. How to Run the Live Project (One Single Command)
1. Open **PowerShell** or **Terminal** inside the project folder (`d:\findzora`).
2. Type this exact command and press **Enter**:
   ```powershell
   python main.py
   ```
3. **What happens automatically:**
   - A **QR Code popup window** appears on your laptop screen.
   - Your terminal prints the local Wi-Fi web links (`https://<your-ip>:8000/search` and `/cameraman`).
   - **Important Tip for Demo:** Connect your laptop and phone to the **same Mobile Hotspot** (college Wi-Fi sometimes blocks phone-to-laptop connections). If your phone browser shows a security warning ("Your connection is not private"), tap **Advanced → Proceed** (this happens only because the server runs locally on your laptop without a paid cloud domain).

---

## 3. Every URL (`/slash`) You Need to Know

| Web Link (URL) | Who Uses It? | What It Does (Simple Words) |
| :--- | :--- | :--- |
| **`/search`** (or `/home`) | **Event Guests / Attendees** | Has 3 simple tabs: **Home** (take selfie / upload photo to find your photos), **Saved** (your bookmarked photos + Download All as `.zip`), **Settings** (adjust matching strictness, default `0.45`). |
| **`/cameraman`** | **Event Photographer** | Has 3 tabs: **Capture** (DSLR-style camera with zoom & double-tap flip), **Dataset** (protected by **PIN `6565`** to inspect all photo folders), **QR Code** (download PNG or print PDF flyer for guests). |
| **`/api/qr`** | **System / Presenter** | Automatically draws the scannable QR code image for `/search`. |
| **`/docs`** | **Evaluators / Viva** | Opens the built-in interactive documentation page in your browser. |
| **`/api-testing`** | **Developers** | Opens Swagger UI to test backend APIs live. |

---

## 4. How the 3 Python Files Work (What to Show Evaluators)
When evaluators ask *"Show me your code"*, you only need to show **3 clean files** in `d:\findzora\`:

1. **`main.py` — "The Brain & Launcher"**
   - Starts the entire system (`python main.py`).
   - Loads the AI models (**RetinaFace** + **ArcFace**) and the fast search index (**FAISS**).
   - Makes sure any newly snapped cameraman photos are indexed before someone searches.
2. **`frontend.py` — "The Screens & QR Code"**
   - Shows the Attendee webpage (`/search`), the Cameraman webpage (`/cameraman`), and the Documentation webpage (`/docs`).
   - Creates the scannable QR code with a clean white border (`24px` quiet zone) and pops up the QR window at startup.
3. **`ftp_transfer.py` — "The Phone-to-Laptop Bridge"**
   - Finds your laptop's Wi-Fi IP address (`get_local_ip`).
   - Creates local HTTPS security certificates (`certs/cert.pem`) because modern phones **refuse to turn on the camera** on non-HTTPS websites.
   - Receives photos sent from the cameraman's phone (`/api/upload`) or from a Wi-Fi DSLR camera via **FTP** (port `2121`) and drops them into `dataset/Primary_Dataset_Live/incoming/`.

---

## 5. How the AI Technology Works (Zero-Jargon Analogies)

1. **RetinaFace (Face Finder):**  
   Think of RetinaFace as a spotlight that scans a group photo and draws a box around every face — even small faces in the back row. It also marks 5 dots: **left eye, right eye, nose, left mouth, right mouth** so tilted faces are straightened first.
2. **ArcFace (512-Number Face Fingerprint):**  
   Computers can't compare pixels directly (smiling or lighting changes pixels). ArcFace turns each straightened face into **512 numbers**. Two photos of *you* produce almost the same 512 numbers; someone else produces very different numbers.
3. **L2 Normalization (Fair Comparison):**  
   Scales every 512-number list to length `1` so bright or dark lighting doesn't confuse the math.
4. **FAISS `IndexFlatIP` (Super-Fast Phonebook):**  
   Compares your selfie's 512 numbers against 950+ stored faces in **3.63 milliseconds**. If the similarity score is **`0.45` (45%) or higher**, that photo is shown to you!
5. **ArcFace Occlusion Gate (The Smart Bouncer):**  
   *What if someone covers half their face with their hand?* Normally, AI gets confused and might show random people. Our **Occlusion Gate** detects when a face vector collapses (`raw norm > 6.5`) and immediately returns **`null` (0 matches)** with a polite message asking for a clear selfie.
6. **Zero-Persistence Privacy:**  
   Your search selfie is used once in memory/temp storage and **deleted immediately** right after searching.

---

## 6. Primary vs. Secondary Datasets (How Photos Are Organized)

- **Primary Dataset (`dataset/Primary_Dataset/`):** The main pre-loaded event photos (e.g., wedding/function gallery).
- **Secondary / Benchmark Sets (`dataset/primary_dataset_1/` & `primary_dataset_2/`):** Group event photos and solo/two-person photos used to test accuracy.
- **Live Cameraman Dataset (`dataset/Primary_Dataset_Live/`):**
  - `incoming/` → Where new snaps land the instant the cameraman clicks the shutter.
  - `indexed/` → Where snaps move automatically after the AI reads the faces and adds them to FAISS.
- **Query Folder (`dataset/query/`):** Sample demo faces for quick testing (live user selfies are deleted automatically).

*(Note: Large photo folders are listed in `.gitignore` so GitHub stays fast and private, while staying safely on your laptop for demos.)*

---

## 7. Slide-by-Slide Speaker Notes (For Your 24-Slide PPT)
Use these short talking points while showing `FindZora_Presentation_2611022250104.pptx` (or `.pdf`):

- **Slide 1 (Title):** "Good morning/afternoon. My project is **FindZora**, an AI-powered event photo discovery system that lets guests find their own photos privately in milliseconds using just a selfie."
- **Slide 2 (Abstract):** "In short, FindZora runs completely locally on Wi-Fi, uses RetinaFace and ArcFace to understand faces, searches via FAISS in 3.63 ms, and blocks occluded selfies safely."
- **Slide 3 (Problem):** "At big events, photographers take thousands of photos. Guests waste hours scrolling, and public folders leak everyone's private photos."
- **Slide 4 (Existing vs. FindZora):** "Unlike Google Drive or cloud AI tools, FindZora needs zero internet, works live during the event, and never uploads guest selfies to any cloud."
- **Slide 5 (Evolution v1–v6):** "We built FindZora across 6 versions—starting from a basic command-line script in v1 up to a dual-portal, QR-enabled real-time system in v6."
- **Slide 6 (3-File Architecture):** "The codebase is cleanly split into `main.py` for AI, `frontend.py` for web pages & QR, and `ftp_transfer.py` for phone/camera transfers."
- **Slide 7 (How It Works):** "Here is the full flow: Cameraman clicks → photo goes to `incoming/` → AI indexes it → Guest scans QR → Guest takes selfie → Exact matches appear."
- **Slides 8–10 (DFD Level 0, 1, 2):** "These Data Flow Diagrams show the external users (Level 0), the 4 internal subsystems (Level 1), and the exact quality gates inside search (Level 2)."
- **Slide 11 (Tech Stack):** "We use FastAPI + Uvicorn for the server, RetinaFace + ArcFace for vision, FAISS for millisecond search, and React 18 + OpenCV + Tkinter for the UI and QR."
- **Slide 12 (Datasets):** "Photos are separated into Primary, Benchmark, Live (`incoming`/`indexed`), and ephemeral Query folders."
- **Slides 13–14 (RetinaFace & ArcFace):** "RetinaFace finds faces and straightens them using 5 eye/nose/mouth points; ArcFace converts each face into 512 normalized numbers."
- **Slide 15 (FAISS & Live Indexing):** "FAISS compares normalized vectors in 3.63 ms. New cameraman snaps are added incrementally without rebuilding the whole index."
- **Slide 16 (Occlusion Gate):** "If a user covers their face with a hand, ArcFace vectors saturate (`norm > 6.5`). Our gate catches this and returns `null` instead of wrong photos."
- **Slide 17 (Mobile Connection & FTP):** "`ftp_transfer.py` auto-detects Wi-Fi IP, generates local HTTPS certificates so mobile cameras work, and supports both browser uploads and DSLR FTP on port 2121."
- **Slide 18 (QR & Startup Popup):** "OpenCV builds a crisp QR code with a 24px white border so phones scan it instantly."
- **Slides 19–20 (`/search` & `/cameraman`):** "Guests only see Home, Saved, and Settings. Photographers have Capture, PIN-6565 Dataset, and QR Flyer."
- **Slides 21–22 (Outputs & Benchmarks):** "Here are our verified results at `0.45` threshold: 8 true matches up to 93.8% in 3.63 ms, and `0` matches (`null`) for blank or hand-covered selfies."
- **Slide 23 (Privacy & Security):** "Selfies are deleted immediately after search (`unlink()`), datasets are locked behind PIN `6565`, and everything stays encrypted on local Wi-Fi."
- **Slide 24 (Conclusion):** "FindZora proves real-time, privacy-first event photo discovery works smoothly on standard laptops. Thank you — I am ready for a live demo!"

---

## 8. Quick Viva Q&A Cheat Sheet
- **Q: Why `0.45` threshold?**  
  *A:* It is the balanced sweet spot for ArcFace cosine similarity: clear photos of the same person score `0.70–0.94`, while our Occlusion Gate blocks corrupted/occluded false positives.
- **Q: Why HTTPS on local Wi-Fi?**  
  *A:* Mobile browsers block camera access (`getUserMedia`) on plain `http://` links. Self-signed TLS lets phones use the camera safely over Wi-Fi.
- **Q: What if the cameraman clicks a photo right before a guest searches?**  
  *A:* `/api/search` automatically flushes `incoming/` first, so the brand-new photo is indexed and found immediately.
