"""Shared text-normalization helpers for ingestion and retrieval."""

from __future__ import annotations

import html
import re
import unicodedata


def normalize_text(value: object, *, preserve_paragraphs: bool = True) -> str:
    """Return stable Unicode text without changing its semantic content."""
    if value is None:
        return ""

    text = html.unescape(str(value))
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\xa0", " ").replace("\u200b", "")

    if not preserve_paragraphs:
        return re.sub(r"\s+", " ", text).strip()

    lines = [re.sub(r"[ \t\f\v]+", " ", line).strip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_metadata_value(value: object) -> str:
    """Normalize a short metadata value onto one line."""
    return normalize_text(value, preserve_paragraphs=False)
