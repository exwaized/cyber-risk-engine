"""
data_ingestion/parsers/document_parser.py
Unified parser: routes files to the right extraction strategy by type/extension.
"""
from __future__ import annotations
import io
import json
import csv
import base64
from pathlib import Path


def parse_text(raw: bytes) -> str:
    return raw.decode("utf-8", errors="replace")


def parse_pdf(raw: bytes) -> str:
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(raw))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(p.strip() for p in pages if p.strip())
    except Exception as e:
        raise ValueError(f"PDF parse failed: {e}")


def parse_json(raw: bytes) -> str:
    data = json.loads(raw.decode("utf-8"))
    # Flatten JSON to readable text for embedding
    def flatten(obj: object, prefix: str = "") -> list[str]:
        lines = []
        if isinstance(obj, dict):
            for k, v in obj.items():
                lines.extend(flatten(v, f"{prefix}{k}: "))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                lines.extend(flatten(v, f"{prefix}[{i}] "))
        else:
            lines.append(f"{prefix}{obj}")
        return lines
    return "\n".join(flatten(data))


def parse_csv(raw: bytes) -> str:
    text = raw.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for row in reader:
        rows.append(", ".join(f"{k}: {v}" for k, v in row.items() if v))
    return "\n".join(rows)


def parse_document(
    raw: bytes | None = None,
    file_base64: str | None = None,
    file_path: str | None = None,
    filename: str = "",
) -> str:
    """
    Main entry point. Accepts raw bytes, base64, or file path.
    Auto-detects format from filename extension.
    """
    if file_base64:
        raw = base64.b64decode(file_base64)
    elif file_path:
        raw = Path(file_path).read_bytes()
    if not raw:
        raise ValueError("No content provided")

    ext = Path(filename).suffix.lower() if filename else ""
    # Detect PDF by magic bytes if no extension
    if not ext and raw[:4] == b"%PDF":
        ext = ".pdf"

    if ext == ".pdf":
        return parse_pdf(raw)
    elif ext in (".json",):
        return parse_json(raw)
    elif ext in (".csv",):
        return parse_csv(raw)
    else:
        return parse_text(raw)
