"""Every code check of CI in one command: lint, formatting, tests with branch coverage, requirements.txt against uv.lock.

usage: uv run --frozen python scripts/check.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE = ("src", "tests", "scripts")
STEPS = {
    "lint": ("ruff", "check", *CODE),
    "formatting": ("ruff", "format", "--check", *CODE),
    "tests": ("pytest", "--cov=src", "--cov-branch", "--cov-report=term-missing"),
}


def pins(text: str) -> list[str]:
    """The export's header names its own command and output file, so comments are left out."""
    return [line for line in text.splitlines() if not line.startswith("#")]


def requirements_match_lock() -> bool:
    export = ["uv", "export", "--frozen", "--no-dev", "--no-hashes"]
    locked = subprocess.run(export, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return pins(locked) == pins((ROOT / "requirements.txt").read_text(encoding="utf-8"))


def main() -> int:
    failed = []
    for name, command in STEPS.items():
        if subprocess.run([sys.executable, "-m", *command], cwd=ROOT).returncode:
            failed.append(name)
    if not requirements_match_lock():
        failed.append("requirements.txt differs from uv.lock (scripts/sync_requirements.sh)")
    sys.stdout.write(f"check: {'FAILED: ' + ', '.join(failed) if failed else 'all passed'}\n")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
