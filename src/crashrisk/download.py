"""Download the Victoria Road Crash Data CSVs.

Files are skipped if they already exist (use force=True to re-download), and
a MANIFEST.json records when each file was fetched, its size and SHA-256 hash,
so you can say exactly which snapshot of the data your results came from.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from crashrisk import config

CHUNK = 1 << 20  # 1 MiB
HEADERS = {"User-Agent": "crashrisk-portfolio-project/0.1 (+https://github.com)"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def download_file(url: str, dest: Path, retries: int = 3, timeout: int = 60) -> Path:
    """Stream `url` to `dest`, writing to a .part file first so a failed
    download never leaves a half-written CSV behind."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, timeout=timeout, headers=HEADERS) as r:
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0))
                done = 0
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(CHUNK):
                        f.write(chunk)
                        done += len(chunk)
                        if total:
                            print(f"\r  {dest.name}: {done / total:6.1%}", end="", flush=True)
                print(f"\r  {dest.name}: {done / 1e6:.1f} MB")
            tmp.replace(dest)
            return dest
        except requests.RequestException as exc:
            print(f"  attempt {attempt}/{retries} failed for {dest.name}: {exc}")
            if attempt == retries:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(2 * attempt)
    raise RuntimeError("unreachable")


def download_all(
    raw_dir: Path = config.RAW_DIR,
    tables: list[str] | None = None,
    force: bool = False,
) -> dict[str, dict]:
    """Download the given tables (default: the six the pipeline needs, ~172 MB).
    Pass e.g. tables=["accident_event"] to fetch one of the extra tables too."""
    tables = tables or list(config.REQUIRED_TABLES)
    manifest_path = raw_dir / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}

    for name in tables:
        url = config.SOURCES[name]
        dest = raw_dir / f"{name}.csv"
        if dest.exists() and not force:
            print(f"  {dest.name}: already downloaded (use --force to refresh)")
            continue
        download_file(url, dest)
        manifest[name] = {
            "url": url,
            "file": dest.name,
            "bytes": dest.stat().st_size,
            "sha256": _sha256(dest),
            "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2))
    return manifest
