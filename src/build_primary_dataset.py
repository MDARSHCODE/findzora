"""
FindZora – Primary Event Dataset Builder
========================================
Senior Developer: Antigravity AI Assistant
MCA Project – AI-Powered Event Photo Discovery

PURPOSE:
  Downloads ~300 high-resolution, public-domain/creative-commons event and wedding
  photographs from Wikimedia Commons API to build an authentic, diverse benchmark
  dataset featuring selected prominent figures (e.g. Shah Rukh Khan, Virat Kohli,
  Anushka Sharma, Deepika Padukone, Sundar Pichai, Ambani wedding guests).

CATEGORIES SOURCED:
  1. Target Person (Solo event shots)              ~ 50 photos
  2. Two-Person Shots (Couples, red carpet duos)    ~ 100 photos
  3. Group Event Shots (3+ people, wedding crowds)  ~ 150 photos
  TOTAL TARGET: ~300 photographs

USAGE:
  python src/build_primary_dataset.py --output-dir dataset/gallery --target-count 300
"""

import os
import sys
import time
import argparse
import requests
from pathlib import Path
from urllib.parse import unquote

import cv2
from tqdm import tqdm

USER_AGENT = "FindZoraAcademicResearch/2.0 (mca.project.findzora@gmail.com)"
WIKI_API_URL = "https://commons.wikimedia.org/w/api.php"

# Curated search queries for authentic event/wedding/red-carpet photographs
DATASET_CATEGORIES = [
    # ── Category 1: Target Person (Shah Rukh Khan) at events & functions ──────
    {
        "category": "target_person_solo",
        "description": "Target celebrity solo event & stage appearances",
        "queries": [
            "Shah Rukh Khan event",
            "Shah Rukh Khan awards",
            "Shah Rukh Khan press conference",
            "Shah Rukh Khan festival",
            "Shah Rukh Khan red carpet",
        ],
        "quota": 60,
    },
    # ── Category 2: Two-Person Event / Wedding / Couple Photographs ───────────
    {
        "category": "two_person_events",
        "description": "Couples, duos, and pairs at celebrations",
        "queries": [
            "Shah Rukh Khan Gauri Khan",
            "Virat Kohli Anushka Sharma wedding",
            "Ranveer Singh Deepika Padukone reception",
            "Abhishek Bachchan Aishwarya Rai event",
            "Kareena Kapoor Saif Ali Khan event",
            "Sundar Pichai Satya Nadella",
        ],
        "quota": 110,
    },
    # ── Category 3: Group & Crowd Event Photographs (3+ persons) ─────────────
    {
        "category": "group_event_photos",
        "description": "Multi-person group photos, award stages, and gatherings",
        "queries": [
            "Bollywood celebrities at event",
            "Filmfare awards stage group",
            "Ambani wedding reception guests",
            "Indian wedding ceremony crowd",
            "Celebrities at award ceremony",
            "IIFA awards group stage",
            "Tech conference panel discussion",
        ],
        "quota": 150,
    },
]


def search_commons_images(query: str, limit: int = 50) -> list[dict]:
    """Search Wikimedia Commons for images matching a query."""
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,  # 6 is the File namespace
        "gsrlimit": min(limit, 50),
        "prop": "imageinfo",
        "iiprop": "url|size|mime",
    }
    headers = {"User-Agent": USER_AGENT}

    try:
        response = requests.get(WIKI_API_URL, params=params, headers=headers, timeout=12)
        if response.status_code != 200:
            return []
        data = response.json()
        pages = data.get("query", {}).get("pages", {})

        results = []
        for pid, page in pages.items():
            imageinfo = page.get("imageinfo", [])
            if not imageinfo:
                continue
            info = imageinfo[0]
            url = info.get("url", "")
            mime = info.get("mime", "")
            size = info.get("size", 0)

            # Filter for JPEG/PNG and reasonable size (> 30KB, < 15MB)
            if mime in ["image/jpeg", "image/png"] and 30_000 < size < 15_000_000:
                results.append(
                    {
                        "title": page.get("title", ""),
                        "url": url,
                        "size": size,
                    }
                )
        return results
    except Exception as exc:
        print(f"  [WARN] Commons API query failed for '{query}': {exc}")
        return []


def download_image(url: str, save_path: Path) -> bool:
    """Download image, verify valid dimensions with OpenCV, and save to disk."""
    headers = {"User-Agent": USER_AGENT}
    try:
        resp = requests.get(url, headers=headers, timeout=15, stream=True)
        if resp.status_code != 200:
            return False

        with open(save_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)

        # Validate with OpenCV
        img = cv2.imread(str(save_path))
        if img is None or img.shape[0] < 120 or img.shape[1] < 120:
            if save_path.exists():
                save_path.unlink()
            return False

        return True
    except Exception:
        if save_path.exists():
            save_path.unlink()
        return False


def build_dataset(output_dir: str, target_total: int = 300) -> int:
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    query_dir = Path("dataset/query")
    query_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "═" * 65)
    print("  F I N D Z O R A   –   E V E N T   D A T A S E T   B U I L D E R")
    print(f"  Target: ~{target_total} Real Event & Celebration Photographs")
    print("═" * 65)
    print(f"  Output directory : {out_path.resolve()}")
    print("  Source           : Public-Domain & Creative-Commons Archives")
    print("─" * 65 + "\n")

    downloaded_urls = set()
    total_downloaded = 0
    reference_query_saved = False

    for cat_spec in DATASET_CATEGORIES:
        cat_name = cat_spec["category"]
        cat_quota = cat_spec["quota"]
        cat_count = 0

        print(f"  ▶ Gathering: {cat_spec['description']} (Quota: {cat_quota})")

        for query in cat_spec["queries"]:
            if cat_count >= cat_quota or total_downloaded >= target_total:
                break

            images = search_commons_images(query, limit=50)
            time.sleep(0.5)  # Be polite to the API

            for img_meta in images:
                if cat_count >= cat_quota or total_downloaded >= target_total:
                    break

                url = img_meta["url"]
                if url in downloaded_urls:
                    continue
                downloaded_urls.add(url)

                file_ext = ".jpg" if "png" not in url.lower() else ".png"
                file_name = f"{cat_name}_{cat_count + 1:04d}{file_ext}"
                file_path = out_path / file_name

                success = download_image(url, file_path)
                if success:
                    cat_count += 1
                    total_downloaded += 1

                    # Save first clean solo shot as reference query image
                    if cat_name == "target_person_solo" and not reference_query_saved:
                        ref_query_path = query_dir / "target_srk_query.jpg"
                        try:
                            import shutil
                            shutil.copyfile(str(file_path), str(ref_query_path))
                            reference_query_saved = True
                            print(f"      ★ Saved reference query photo -> {ref_query_path}")
                        except Exception:
                            pass

                    print(f"      ✓ [{total_downloaded:>3}/{target_total}] Saved: {file_name}")

        print(f"    Completed category: {cat_count}/{cat_quota} images.\n")

    print("═" * 65)
    print("  D A T A S E T   B U I L D   C O M P L E T E   ✓")
    print("═" * 65)
    print(f"  Total photographs saved : {total_downloaded}")
    print(f"  Gallery location        : {out_path.resolve()}")
    if reference_query_saved:
        print(f"  Reference query saved   : dataset/query/target_srk_query.jpg")
    print("═" * 65 + "\n")

    return total_downloaded


def main():
    parser = argparse.ArgumentParser(description="FindZora Event Dataset Downloader")
    parser.add_argument("--output-dir", default="dataset/gallery", help="Target gallery directory")
    parser.add_argument("--target-count", type=int, default=300, help="Target total images")
    args = parser.parse_args()

    build_dataset(output_dir=args.output_dir, target_total=args.target_count)


if __name__ == "__main__":
    main()
