#!/usr/bin/env python3
"""Create a consistent SQLite backup plus data/checkpoints archive."""
from __future__ import annotations

import argparse
import sqlite3
import tarfile
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings


def main() -> int:
    parser = argparse.ArgumentParser(description="Back up the Airmox database, datasets, and checkpoints.")
    parser.add_argument("--output", default="backups", help="Output folder")
    args = parser.parse_args()
    output_dir = Path(args.output).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    database_copy = output_dir / f"airmox-{stamp}.db"
    with sqlite3.connect(settings.database_path) as source, sqlite3.connect(database_copy) as target:
        source.backup(target)
    archive_path = output_dir / f"airmox-backup-{stamp}.tar.gz"
    with tarfile.open(archive_path, "w:gz") as archive:
        archive.add(database_copy, arcname="airmox.db")
        for folder in (settings.data_dir / "users", settings.checkpoint_dir):
            if folder.exists():
                archive.add(folder, arcname=folder.name)
    database_copy.unlink(missing_ok=True)
    print(f"Backup created: {archive_path}")
    print("Store this archive securely; it can contain private training data and model weights.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
