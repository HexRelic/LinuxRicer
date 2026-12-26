#!/usr/bin/env python3
"""Copy the legal documents into the app (linuxricer/data/legal), where Settings, Legal reads them.

Sources: docs/legal/*.md, LICENSE, NOTICE, TRADEMARKS.md, THIRD_PARTY_LICENSES.md.
Run it after editing any of them; tests/test_legal.py fails while the copies differ.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "linuxricer" / "data" / "legal"


def sources() -> list[Path]:
    return sorted((ROOT / "docs" / "legal").glob("*.md")) + [
        ROOT / n for n in ("LICENSE", "NOTICE", "TRADEMARKS.md", "THIRD_PARTY_LICENSES.md")]


def main() -> int:
    DEST.mkdir(parents=True, exist_ok=True)
    wanted = {p.name for p in sources()}
    for p in sources():
        shutil.copyfile(p, DEST / p.name)
    for stale in DEST.iterdir():
        if stale.name not in wanted:
            stale.unlink()
    print(f"{len(wanted)} files in {DEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
