#!/usr/bin/env python3
"""
strm_router.py — Tiered .strm File Router
==========================================
Watches the Remote object storage Media Center output directory for new .strm files and routes
them into tiered open-source data streaming portal library directories based on resolution & quality tags
parsed from the filename.

Content is also classified as Movies vs TV Shows based on season/episode patterns.

Routing Rules (Quality Tier):
  1. Contains "REMUX"            → Tier3_Max   (highest quality)
  2. Contains "2160p" OR "4K"    → Tier2_4K    (4K non-REMUX)
  3. Contains "1080p"            → Tier1_1080p (standard HD)
  4. No match                    → Tier1_1080p (safe fallback)

Media Type Detection:
  - Contains S01E01 / Season / Episode patterns → TV Show → series/ subfolder
  - Everything else → Movie → movies/ subfolder

Environment Variables:
  WATCH_DIR  — Source directory to monitor       (default: /mnt/remote-object-storage_mount)
  TIER1_DIR  — 1080p library destination         (default: /mnt/libraries/Tier1_1080p)
  TIER2_DIR  — 4K library destination            (default: /mnt/libraries/Tier2_4K)
  TIER3_DIR  — Max/REMUX library destination     (default: /mnt/libraries/Tier3_Max)
  LOG_LEVEL  — Logging verbosity                 (default: INFO)
"""

import logging
import os
import re
import shutil
import signal
import sys
import time
import threading
import urllib.request
from pathlib import Path

from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileMovedEvent
from watchdog.observers import Observer

# ─────────────────────────────────────────────────────────────────────────────
# Configuration from environment
# ─────────────────────────────────────────────────────────────────────────────
WATCH_DIR = os.environ.get("WATCH_DIR", "/mnt/remote-object-storage_mount")
TIER1_DIR = os.environ.get("TIER1_DIR", "/mnt/libraries/Tier1_1080p")
TIER2_DIR = os.environ.get("TIER2_DIR", "/mnt/libraries/Tier2_4K")
TIER3_DIR = os.environ.get("TIER3_DIR", "/mnt/libraries/Tier3_Max")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()

# ─────────────────────────────────────────────────────────────────────────────
# Compiled regex patterns (case-insensitive)
# ─────────────────────────────────────────────────────────────────────────────
RE_REMUX  = re.compile(r"\bREMUX\b", re.IGNORECASE)
RE_4K     = re.compile(r"\b(2160p|4K)\b", re.IGNORECASE)
RE_1080P  = re.compile(r"\b1080p\b", re.IGNORECASE)

# TV show detection patterns
RE_TV_EPISODE  = re.compile(r"S\d{1,2}E\d{1,2}", re.IGNORECASE)        # S01E01
RE_TV_SEASON   = re.compile(r"\bS(?:eason)?\s*\d{1,2}\b", re.IGNORECASE)  # S01, Season 1, Season 01
RE_TV_EPISODE2 = re.compile(r"\b\d{1,2}x\d{2}\b", re.IGNORECASE)       # 1x01
RE_TV_BATCH    = re.compile(r"\b(BATCH|Complete|Season\s*\d)\b", re.IGNORECASE)

# ─────────────────────────────────────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s │ %(levelname)-8s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
log = logging.getLogger("strm-router")


def classify_tier(filename: str) -> tuple[str, str]:
    """
    Determine destination tier from the filename.

    Returns:
        (destination_directory, tier_label)
    """
    # Rule 1: REMUX → always Tier3 (highest quality), regardless of resolution tag
    if RE_REMUX.search(filename):
        return TIER3_DIR, "Tier3_Max (REMUX)"

    # Rule 2: 4K / 2160p (non-REMUX) → Tier2
    if RE_4K.search(filename):
        return TIER2_DIR, "Tier2_4K"

    # Rule 3: 1080p → Tier1
    if RE_1080P.search(filename):
        return TIER1_DIR, "Tier1_1080p"

    # Fallback: default to Tier1 (safest default for unknown quality)
    return TIER1_DIR, "Tier1_1080p (fallback)"


def classify_media_type(filepath: str) -> str:
    """
    Determine if content is a TV show or movie based on filename and path.
    
    Checks both the filename and its parent directory name for TV patterns.
    
    Returns:
        "series" or "movies"
    """
    # Check filename and full path for TV patterns
    check_str = filepath  # Full path gives more context

    if RE_TV_EPISODE.search(check_str):
        return "series"
    if RE_TV_EPISODE2.search(check_str):
        return "series"
    if RE_TV_BATCH.search(check_str):
        return "series"
    if RE_TV_SEASON.search(check_str):
        return "series"

    return "movies"


# Global variables for debouncing open-source data streaming portal refreshes
refresh_timer = None
refresh_lock = threading.Lock()


def trigger_data-streaming-portal_refresh():
    """Trigger a lightweight library scan in open-source data streaming portal via the Admin API token."""
    try:
        url = "http://data-streaming-portal:8096/Library/Refresh"
        req = urllib.request.Request(
            url,
            method="POST",
            headers={"X-Emby-Token": "89d6cdbf151d4818994eed7103273909"}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status == 204 or response.status == 200:
                log.info("⚡ Automatically triggered open-source data streaming portal library scan successfully!")
            else:
                log.warning("⚠️ open-source data streaming portal library scan returned status: %d", response.status)
    except Exception as exc:
        log.error("❌ Failed to trigger open-source data streaming portal library scan: %s", exc)


def schedule_data-streaming-portal_refresh(delay=10.0):
    """Schedule a debounced open-source data streaming portal refresh."""
    global refresh_timer
    with refresh_lock:
        if refresh_timer is not None:
            refresh_timer.cancel()
            log.debug("Resetting open-source data streaming portal refresh debounced timer")
        refresh_timer = threading.Timer(delay, trigger_data-streaming-portal_refresh)
        refresh_timer.start()
        log.info("⏰ Scheduled debounced open-source data streaming portal library scan in %.1f seconds...", delay)


def route_strm(src_path: str) -> None:
    """Copy a .strm file to its classified tier directory, with movies/series separation."""
    src = Path(src_path)

    if not src.is_file():
        log.warning("File vanished before routing: %s", src)
        return

    if src.suffix.lower() != ".strm":
        log.debug("Ignoring non-.strm file: %s", src.name)
        return

    dest_base, tier_label = classify_tier(src.name)
    media_type = classify_media_type(src_path)

    # Build the relative path, stripping the source "movies/" or "series/" prefix
    # so we can re-classify correctly
    try:
        relative = src.relative_to(WATCH_DIR)
    except ValueError:
        relative = Path(src.name)

    # Strip the first component if it's "movies" or "series" (from Remote object storage structure)
    parts = relative.parts
    if parts and parts[0] in ("movies", "series", "tv"):
        relative = Path(*parts[1:]) if len(parts) > 1 else Path(src.name)

    # Route to the correct media type subdirectory
    dest = Path(dest_base) / media_type / relative
    dest.parent.mkdir(parents=True, exist_ok=True)

    # Copy with retry (Remote object storage may still be writing the file)
    max_retries = 3
    for attempt in range(1, max_retries + 1):
        try:
            shutil.copy2(str(src), str(dest))
            log.info(
                "✓ Routed → %-25s │ [%s] %s",
                tier_label,
                media_type.upper(),
                src.name,
            )
            schedule_data-streaming-portal_refresh(10.0)
            return
        except (OSError, IOError) as exc:
            if attempt < max_retries:
                log.warning(
                    "Retry %d/%d for %s: %s",
                    attempt, max_retries, src.name, exc,
                )
                time.sleep(0.5 * attempt)
            else:
                log.error("Failed to route %s after %d attempts: %s", src.name, max_retries, exc)


class StrmEventHandler(FileSystemEventHandler):
    """Handles filesystem events for .strm files."""

    def on_created(self, event: FileCreatedEvent) -> None:
        if event.is_directory:
            return
        # Small delay to let Remote object storage finish writing
        time.sleep(0.3)
        route_strm(event.src_path)

    def on_moved(self, event: FileMovedEvent) -> None:
        """Handle files moved INTO the watch directory."""
        if event.is_directory:
            return
        time.sleep(0.3)
        route_strm(event.dest_path)


def scan_existing() -> int:
    """Scan and route any .strm files already present at startup."""
    count = 0
    watch_path = Path(WATCH_DIR)
    if not watch_path.exists():
        return count

    for strm_file in watch_path.rglob("*.strm"):
        route_strm(str(strm_file))
        count += 1

    return count


def main() -> None:
    log.info("=" * 70)
    log.info("  STRM ROUTER — Tiered Media File Router (v2 — Movies/TV split)")
    log.info("=" * 70)
    log.info("  Watch Directory : %s", WATCH_DIR)
    log.info("  Tier1 (1080p)   : %s", TIER1_DIR)
    log.info("  Tier2 (4K)      : %s", TIER2_DIR)
    log.info("  Tier3 (Max)     : %s", TIER3_DIR)
    log.info("  Media Types     : movies/ , series/")
    log.info("=" * 70)

    # Ensure all directories exist (including movies/series subdirs)
    for d in [WATCH_DIR, TIER1_DIR, TIER2_DIR, TIER3_DIR]:
        Path(d).mkdir(parents=True, exist_ok=True)
        for sub in ["movies", "series"]:
            (Path(d) / sub).mkdir(parents=True, exist_ok=True)
        log.debug("Ensured directory: %s", d)

    # Process any files already present from before this container started
    existing = scan_existing()
    if existing:
        log.info("Processed %d pre-existing .strm file(s)", existing)

    # Start filesystem watcher
    handler = StrmEventHandler()
    observer = Observer()
    observer.schedule(handler, WATCH_DIR, recursive=True)
    observer.start()
    log.info("▶ Watching for new .strm files...")

    # Graceful shutdown on SIGTERM / SIGINT
    def shutdown(signum, frame):
        sig_name = signal.Signals(signum).name
        log.info("Received %s — shutting down gracefully...", sig_name)
        observer.stop()
        observer.join(timeout=5)
        log.info("Goodbye.")
        sys.exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    # Keep the main thread alive
    try:
        while observer.is_alive():
            observer.join(timeout=1)
    except KeyboardInterrupt:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    main()
