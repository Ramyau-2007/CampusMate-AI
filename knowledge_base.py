"""Loads the university facts used to ground model answers."""

from pathlib import Path

_INFO_FILE = Path(__file__).with_name("campus_information.md")
_raw = _INFO_FILE.read_text(encoding="utf-8") if _INFO_FILE.exists() else ""
_placeholder = "<!-- Add verified university information below this line. -->"
KNOWLEDGE_BASE = _raw.split(_placeholder, 1)[-1].strip() if _placeholder in _raw else _raw.strip()
KNOWLEDGE_STATUS = "ready" if KNOWLEDGE_BASE else "empty"
