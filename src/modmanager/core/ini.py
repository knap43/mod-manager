"""Minimal editing of Bethesda game INI files.

Only the keys asked for change: every other line, comment and the file's line
endings stay as they were. Section and key names match case-insensitively, as
the game reads them.
"""

from __future__ import annotations

import re
from pathlib import Path

from modmanager.core import paths

SECTION = re.compile(r"^\s*\[(?P<name>[^\]]*)\]\s*$")
ENCODING = "latin-1"  # Round-trips any byte, unlike UTF-8.


def _read(path: Path) -> tuple[list[str], str]:
    try:
        text = path.read_bytes().decode(ENCODING)
    except FileNotFoundError:
        return [], "\r\n"
    newline = "\r\n" if "\r\n" in text else "\n"
    return text.splitlines(), newline


def read_section(path: Path, section: str) -> dict[str, str]:
    """Lower-cased keys of ``section`` with their values; later duplicates win."""
    lines, _ = _read(path)
    values: dict[str, str] = {}
    inside = False
    for line in lines:
        m = SECTION.match(line)
        if m:
            inside = m["name"].strip().lower() == section.lower()
        elif inside and "=" in line and not line.lstrip().startswith((";", "#")):
            key, value = line.split("=", 1)
            values[key.strip().lower()] = value.strip()
    return values


def set_values(path: Path, section: str, settings: list[tuple[str, str]]) -> None:
    """Set ``key=value`` pairs in ``section``, adding the section if it is missing."""
    lines, newline = _read(path)
    pending = dict((k.lower(), (k, v)) for k, v in settings)
    out: list[str] = []
    inside = False
    insert_at: int | None = None

    for line in lines:
        m = SECTION.match(line)
        if m:
            if inside:
                insert_at = len(out)
            inside = m["name"].strip().lower() == section.lower()
        elif inside and "=" in line and not line.lstrip().startswith((";", "#")):
            key = line.split("=", 1)[0].strip().lower()
            if key in pending:
                name, value = pending.pop(key)
                out.append(f"{name}={value}")
                continue
        out.append(line)
    if inside:
        insert_at = len(out)

    added = [f"{name}={value}" for name, value in pending.values()]
    if added:
        if insert_at is None:
            if out and out[-1].strip():
                out.append("")
            out += [f"[{section}]", *added]
        else:
            while insert_at > 0 and not out[insert_at - 1].strip():
                insert_at -= 1  # Keep the keys together, above any blank lines.
            out[insert_at:insert_at] = added
    paths.write_text(path, newline.join(out) + newline, encoding=ENCODING, newline="")
