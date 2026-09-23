"""Version bundled with the installed skill, independent of the repo root."""
from pathlib import Path

VERSION = (Path(__file__).resolve().parent.parent / "VERSION").read_text(
    encoding="utf-8"
).strip()
