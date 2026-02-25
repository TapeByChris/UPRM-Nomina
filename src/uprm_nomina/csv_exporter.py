from __future__ import annotations

import csv
from pathlib import Path
from typing import Any


def _normalize(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


def load_template_headers(template_csv_path: str | Path | None) -> list[str]:
    if not template_csv_path:
        return []
    path = Path(template_csv_path)
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        try:
            return next(reader)
        except StopIteration:
            return []


def write_csv_from_parsed(
    parsed: dict[str, Any],
    output_csv_path: str | Path,
    template_headers: list[str] | None = None,
    header_aliases: dict[str, list[str]] | None = None,
) -> Path:
    output_path = Path(output_csv_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    rows = parsed.get("rows", []) or []
    metadata = parsed.get("metadata", {}) or {}
    template_headers = template_headers or []
    header_aliases = header_aliases or {}

    if template_headers:
        headers = template_headers
    elif rows:
        headers = _union_headers(rows, metadata)
    else:
        headers = list(metadata.keys())

    row_lookup_aliases = _build_lookup(header_aliases)

    with output_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()

        if rows:
            for row in rows:
                writer.writerow(_build_output_row(headers, row, metadata, row_lookup_aliases))
        else:
            writer.writerow(_build_output_row(headers, {}, metadata, row_lookup_aliases))

    return output_path


def _build_output_row(
    target_headers: list[str],
    row: dict[str, str],
    metadata: dict[str, str],
    alias_lookup: dict[str, str],
) -> dict[str, str]:
    out: dict[str, str] = {}
    row_norm = {_normalize(k): v for k, v in row.items()}
    metadata_norm = {_normalize(k): v for k, v in metadata.items()}

    for header in target_headers:
        h_norm = _normalize(header)
        canonical = alias_lookup.get(h_norm, h_norm)

        value = ""
        if canonical in row_norm and row_norm[canonical]:
            value = row_norm[canonical]
        elif h_norm in row_norm and row_norm[h_norm]:
            value = row_norm[h_norm]
        elif canonical in metadata_norm and metadata_norm[canonical]:
            value = metadata_norm[canonical]
        elif h_norm in metadata_norm and metadata_norm[h_norm]:
            value = metadata_norm[h_norm]
        out[header] = value

    return out


def _build_lookup(aliases: dict[str, list[str]]) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for canonical, values in aliases.items():
        lookup[_normalize(canonical)] = _normalize(canonical)
        for value in values:
            lookup[_normalize(value)] = _normalize(canonical)
    return lookup


def _union_headers(rows: list[dict[str, str]], metadata: dict[str, str]) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()

    for key in metadata.keys():
        if key not in seen:
            seen.add(key)
            ordered.append(key)

    for row in rows:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                ordered.append(key)

    return ordered

