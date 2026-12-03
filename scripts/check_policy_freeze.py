#!/usr/bin/env python3
"""Fail if the frozen policy files changed before the unlock date (2026-12-10 00:00 America/New_York)."""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TZ = ZoneInfo("America/New_York")
FREEZE = datetime(2026, 12, 3, tzinfo=TZ)
UNLOCK = datetime(2026, 12, 10, tzinfo=TZ)


def main() -> int:
    now = datetime.now(TZ)
    pins = (ROOT / "policy" / "FROZEN_POLICY.sha256").read_text().split("\n")
    bad = []
    for line in filter(None, pins):
        want, path = line.split(maxsplit=1)
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        print(f"{'OK  ' if got == want else 'DIFF'} {path} {got}")
        if got != want:
            bad.append(path)
    if bad and now < UNLOCK:
        print(f"FAIL: frozen policy changed before unlock ({UNLOCK.isoformat()}); now {now.isoformat()}")
        return 1
    if bad:
        print(f"NOTE: hashes changed, but the freeze window ended at {UNLOCK.isoformat()}")
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
