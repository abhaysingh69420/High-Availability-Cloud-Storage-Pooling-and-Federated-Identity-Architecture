#!/usr/bin/env python3
"""
remote-object-storage_uploader.py v4 — Rate-Limited Remote object storage Bridge
===================================================
Watches a ingest_spool folder for .payload/.streamlink/.archive files and uploads
them to Remote object storage via their API with proper rate limiting.

Rate Limits (Remote object storage):
  - createpayload:           60 per hour  (we pace at 50/hr = 72s gap)
  - createdata-ingestion-pipelinesdownload:    60 per hour  (same pacing)
  - General API:             300 per minute

Strategy:
  - Token bucket rate limiter: 50 requests/hour with burst of 5
  - On 429 error: exponential backoff (60s → 120s → 240s)
  - Failed uploads go to .retry/ and are retried every 30 minutes
  - Processed uploads go to .processed/

Flow:
  Automated metadata processing services/Automated metadata processing services → .payload/.archive to ingest_spool → this script → Remote object storage API
  Remote object storage downloads → Media Center creates .strm → strm-router → open-source data streaming portal
"""

import logging
import os
import signal
import sys
import threading
import time
from collections import deque
from pathlib import Path

import requests
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileMovedEvent
from watchdog.observers import Observer

# ─── Config ──────────────────────────────────────────────────────────────────
TORBOX_API_KEY=<YOUR_OIDC_SECRET_HERE> "")
WATCH_DIR = os.environ.get("WATCH_DIR", "/ingest_spool")
TORBOX_API = "https://api.remote-object-storage.app/v1/api"
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
CACHE_ONLY = os.environ.get("CACHE_ONLY", "true").lower() == "true"

# Rate limiting: 50 requests per hour = 1 request every 72 seconds
MAX_PER_HOUR = 50
MIN_INTERVAL = 3600 / MAX_PER_HOUR  # 72 seconds between requests
BURST_SIZE = 3  # Allow small burst for quick initial uploads
RETRY_INTERVAL = 1800  # Retry failed uploads every 30 minutes

# ─── Logging ─────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format="%(asctime)s │ %(levelname)-8s │ %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
log = logging.getLogger("remote-object-storage-uploader")

HEADERS = {"Authorization": f"Bearer {TORBOX_API_KEY}"}


# ─── Token Bucket Rate Limiter ───────────────────────────────────────────────
class RateLimiter:
    """Token bucket rate limiter: allows burst then enforces steady pace."""

    def __init__(self, rate_per_hour: int, burst: int = 3):
        self.interval = 3600.0 / rate_per_hour
        self.burst = burst
        self.tokens = float(burst)
        self.last_refill = time.monotonic()
        self.lock = threading.Lock()
        self._backoff = 0  # Extra delay after 429

    def wait(self):
        """Block until a token is available."""
        while True:
            with self.lock:
                now = time.monotonic()
                elapsed = now - self.last_refill
                self.tokens = min(self.burst, self.tokens + elapsed / self.interval)
                self.last_refill = now

                if self.tokens >= 1.0:
                    self.tokens -= 1.0
                    if self._backoff > 0:
                        backoff = self._backoff
                        log.info("⏳ Rate limit backoff: waiting %ds", backoff)
                        time.sleep(backoff)
                        self._backoff = max(0, self._backoff - 30)
                    return

            # Not enough tokens — wait
            wait_time = self.interval - (time.monotonic() - self.last_refill) * (
                self.interval / max(1, elapsed)
            )
            wait_time = max(1, min(wait_time, self.interval))
            log.debug("Rate limiter: waiting %.1fs", wait_time)
            time.sleep(wait_time)

    def hit_429(self):
        """Called when we receive a 429. Increases backoff."""
        with self.lock:
            self._backoff = min(300, max(60, self._backoff * 2 or 60))
            self.tokens = 0  # Drain all tokens
            log.warning("🛑 429 received — backoff set to %ds", self._backoff)


rate_limiter = RateLimiter(MAX_PER_HOUR, BURST_SIZE)


# ─── Upload Queue ────────────────────────────────────────────────────────────
upload_queue = deque()
queue_lock = threading.Lock()


def enqueue(filepath: str):
    """Add a file to the upload queue."""
    with queue_lock:
        # Avoid duplicates
        if filepath not in upload_queue:
            upload_queue.append(filepath)
            log.debug("Queued: %s (%d in queue)", Path(filepath).name, len(upload_queue))


# ─── Remote object storage API Calls ────────────────────────────────────────────────────────
def delete_from_remote-object-storage(item_id: int, content_type: str = "payloads"):
    """Delete a non-cached item from Remote object storage."""
    try:
        endpoint = f"{TORBOX_API}/{content_type}/controlpayload"
        if content_type == "data-ingestion-pipelines":
            endpoint = f"{TORBOX_API}/data-ingestion-pipelines/controldata-ingestion-pipelinesdownload"
        requests.post(endpoint, headers=HEADERS,
                      json={"payload_id": item_id, "operation": "delete"}, timeout=15)
    except Exception:
        pass


def upload_payload_file(filepath: Path) -> bool:
    """Upload a .payload file to Remote object storage with rate limiting."""
    rate_limiter.wait()
    try:
        with open(filepath, "rb") as f:
            resp = requests.post(
                f"{TORBOX_API}/payloads/createpayload",
                headers=HEADERS,
                files={"file": (filepath.name, f, "application/x-bitpayload")},
                data={"seed": 1},
                timeout=30,
            )

        if resp.status_code == 429:
            rate_limiter.hit_429()
            return None  # Signal retry

        if resp.status_code == 200:
            data = resp.json()
            if not data.get("success"):
                log.error("Rejected: %s — %s", filepath.name, data.get("detail", "?"))
                return False

            detail = data.get("detail", "")
            is_cached = "cached" in detail.lower()
            payload_data = data.get("data", {})
            payload_id = payload_data.get("payload_id") or payload_data.get("id")

            if is_cached:
                log.info("✓ [CACHED]    %s", filepath.name)
                return True
            elif CACHE_ONLY:
                log.info("✗ [NOT CACHED] %s — removing (cache-only mode)", filepath.name)
                if payload_id:
                    delete_from_remote-object-storage(payload_id)
                return False
            else:
                log.info("⏳ [QUEUED]    %s — downloading on Remote object storage", filepath.name)
                return True
        else:
            log.error("API error %d: %s — %s", resp.status_code, filepath.name, resp.text[:100])
            return False

    except Exception as exc:
        log.error("Upload failed: %s — %s", filepath.name, exc)
        return False


def upload_streamlink(filepath: Path) -> bool:
    """Upload a .streamlink file with rate limiting."""
    rate_limiter.wait()
    try:
        streamlink_link = filepath.read_text().strip()
        if not streamlink_link.startswith("streamlink:"):
            return False

        resp = requests.post(
            f"{TORBOX_API}/payloads/createpayload",
            headers=HEADERS, data={"streamlink": streamlink_link, "seed": 1}, timeout=30,
        )

        if resp.status_code == 429:
            rate_limiter.hit_429()
            return None

        if resp.status_code == 200:
            data = resp.json()
            if not data.get("success"):
                return False
            detail = data.get("detail", "")
            is_cached = "cached" in detail.lower()
            payload_data = data.get("data", {})
            payload_id = payload_data.get("payload_id") or payload_data.get("id")

            if is_cached:
                log.info("✓ [CACHED]    %s", filepath.name)
                return True
            elif CACHE_ONLY:
                log.info("✗ [NOT CACHED] %s", filepath.name)
                if payload_id:
                    delete_from_remote-object-storage(payload_id)
                return False
            else:
                log.info("⏳ [QUEUED]    %s", filepath.name)
                return True
        return False
    except Exception as exc:
        log.error("Streamlink failed: %s — %s", filepath.name, exc)
        return False


def upload_archive(filepath: Path) -> bool:
    """Upload a .archive file with rate limiting."""
    rate_limiter.wait()
    try:
        with open(filepath, "rb") as f:
            resp = requests.post(
                f"{TORBOX_API}/data-ingestion-pipelines/createdata-ingestion-pipelinesdownload",
                headers=HEADERS,
                files={"file": (filepath.name, f, "application/x-archive")},
                timeout=30,
            )

        if resp.status_code == 429:
            rate_limiter.hit_429()
            return None

        if resp.status_code == 200:
            data = resp.json()
            if not data.get("success"):
                return False
            detail = data.get("detail", "")
            is_cached = "cached" in detail.lower()
            data-ingestion-pipelines_data = data.get("data", {})
            data-ingestion-pipelines_id = data-ingestion-pipelines_data.get("data-ingestion-pipelinesdownload_id") or data-ingestion-pipelines_data.get("id")

            if is_cached:
                log.info("✓ [CACHED]    NZB %s", filepath.name)
                return True
            elif CACHE_ONLY:
                log.info("✗ [NOT CACHED] NZB %s", filepath.name)
                if data-ingestion-pipelines_id:
                    delete_from_remote-object-storage(data-ingestion-pipelines_id, "data-ingestion-pipelines")
                return False
            else:
                log.info("⏳ [QUEUED]    NZB %s", filepath.name)
                return True
        return False
    except Exception as exc:
        log.error("NZB failed: %s — %s", filepath.name, exc)
        return False


def process_file(filepath: str) -> None:
    """Process a single file from the queue."""
    path = Path(filepath)
    if not path.is_file() or path.name.startswith("."):
        return

    suffix = path.suffix.lower()
    if suffix == ".payload":
        result = upload_payload_file(path)
    elif suffix == ".streamlink":
        result = upload_streamlink(path)
    elif suffix == ".archive":
        result = upload_archive(path)
    else:
        return

    if result is None:
        # 429 rate limited — move to .retry for later
        retry_dir = Path(WATCH_DIR) / ".retry"
        retry_dir.mkdir(exist_ok=True)
        dest = retry_dir / path.name
        if not dest.exists():
            path.rename(dest)
        log.info("↻ [RETRY]     %s — will retry in %dm", path.name, RETRY_INTERVAL // 60)
    elif result:
        processed_dir = Path(WATCH_DIR) / ".processed"
        processed_dir.mkdir(exist_ok=True)
        path.rename(processed_dir / path.name)
    else:
        failed_dir = Path(WATCH_DIR) / ".failed"
        failed_dir.mkdir(exist_ok=True)
        path.rename(failed_dir / path.name)


# ─── Queue Worker Thread ─────────────────────────────────────────────────────
def queue_worker():
    """Process queued files one at a time with rate limiting."""
    while True:
        filepath = None
        with queue_lock:
            if upload_queue:
                filepath = upload_queue.popleft()

        if filepath:
            process_file(filepath)
        else:
            time.sleep(2)  # No items — sleep briefly


# ─── Retry Thread ─────────────────────────────────────────────────────────────
def retry_worker():
    """Periodically move .retry files back to ingest_spool for reprocessing."""
    while True:
        time.sleep(RETRY_INTERVAL)
        retry_dir = Path(WATCH_DIR) / ".retry"
        if retry_dir.exists():
            files = list(retry_dir.glob("*"))
            if files:
                log.info("↻ Retrying %d previously rate-limited files", len(files))
                for f in files:
                    if f.is_file() and f.suffix.lower() in (".payload", ".streamlink", ".archive"):
                        dest = Path(WATCH_DIR) / f.name
                        f.rename(dest)
                        enqueue(str(dest))


# ─── Filesystem Watcher ──────────────────────────────────────────────────────
class BlackholeHandler(FileSystemEventHandler):
    def on_created(self, event: FileCreatedEvent):
        if not event.is_directory:
            time.sleep(1)
            enqueue(event.src_path)

    def on_moved(self, event: FileMovedEvent):
        if not event.is_directory:
            time.sleep(1)
            enqueue(event.dest_path)


def main():
    if not TORBOX_API_KEY:
        log.error("TORBOX_API_KEY is not set!")
        sys.exit(1)

    log.info("=" * 65)
    log.info("  TORBOX UPLOADER v4 — Rate-Limited Bridge")
    log.info("=" * 65)
    log.info("  Watch Directory  : %s", WATCH_DIR)
    log.info("  Cache Only       : %s", CACHE_ONLY)
    log.info("  Rate Limit       : %d uploads/hour (1 per %ds)", MAX_PER_HOUR, int(MIN_INTERVAL))
    log.info("  Burst Size       : %d (initial quick uploads)", BURST_SIZE)
    log.info("  Retry Interval   : %d minutes", RETRY_INTERVAL // 60)
    log.info("  Supported Types  : .payload, .streamlink, .archive")
    log.info("  API Key          : %s...%s", TORBOX_API_KEY[:8], TORBOX_API_KEY[-4:])
    log.info("=" * 65)

    Path(WATCH_DIR).mkdir(parents=True, exist_ok=True)

    # Start queue worker thread
    worker = threading.Thread(target=queue_worker, daemon=True)
    worker.start()

    # Start retry worker thread
    retrier = threading.Thread(target=retry_worker, daemon=True)
    retrier.start()

    # Enqueue existing files (not all at once — they'll be paced by the worker)
    watch_path = Path(WATCH_DIR)
    existing = 0
    for ext in ["*.payload", "*.streamlink", "*.archive"]:
        for f in sorted(watch_path.glob(ext)):
            enqueue(str(f))
            existing += 1
    if existing:
        log.info("Queued %d pre-existing files (will process at %d/hour pace)",
                 existing, MAX_PER_HOUR)

    # Also enqueue any .skipped files from previous runs
    skipped_dir = watch_path / ".skipped"
    if skipped_dir.exists():
        skipped = 0
        for f in skipped_dir.glob("*"):
            if f.suffix.lower() in (".payload", ".streamlink", ".archive"):
                dest = watch_path / f.name
                f.rename(dest)
                enqueue(str(dest))
                skipped += 1
        if skipped:
            log.info("Recovered %d previously skipped files for retry", skipped)

    # Start filesystem watcher
    handler = BlackholeHandler()
    observer = Observer()
    observer.schedule(handler, WATCH_DIR, recursive=False)
    observer.start()
    log.info("▶ Watching for .payload / .streamlink / .archive files...")

    def shutdown(signum, frame):
        log.info("Shutting down... (%d items remaining in queue)", len(upload_queue))
        observer.stop()
        observer.join(timeout=5)
        sys.exit(0)

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    try:
        while observer.is_alive():
            observer.join(timeout=1)
    except KeyboardInterrupt:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    main()
