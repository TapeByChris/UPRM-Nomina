from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def _normalize_key(value: str) -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"\s+", " ", value)
    return value


def _cell_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


@dataclass
class ParserConfig:
    header_aliases: dict[str, list[str]] = field(default_factory=dict)
    metadata_patterns: dict[str, list[str]] = field(default_factory=dict)
    table_column_aliases: dict[str, list[str]] = field(default_factory=dict)
    skip_rows_if_contains: list[str] = field(default_factory=list)

    @classmethod
    def from_json(cls, path: str | Path | None) -> "ParserConfig":
        if not path:
            return cls()
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            header_aliases=data.get("header_aliases", {}),
            metadata_patterns=data.get("metadata_patterns", {}),
            table_column_aliases=data.get("table_column_aliases", {}),
            skip_rows_if_contains=data.get("skip_rows_if_contains", []),
        )


class NominaPdfParser:
    def __init__(self, config: ParserConfig | None = None) -> None:
        self.config = config or ParserConfig()

    def parse(self, pdf_path: str | Path) -> dict[str, Any]:
        pdf_path = Path(pdf_path)
        pages_text = self._extract_pages_text(pdf_path)
        full_text = "\n".join(pages_text)
        metadata = self._extract_metadata(full_text)
        table = self._extract_table(pdf_path)
        return {
            "source_pdf": str(pdf_path),
            "metadata": metadata,
            "rows": table.get("rows", []),
            "detected_table_headers": table.get("headers", []),
            "page_count": len(pages_text),
        }

    def extract_template_text(self, pdf_path: str | Path, max_chars: int = 12000) -> str:
        pages_text = self._extract_pages_text(Path(pdf_path))
        text = "\n\n".join(pages_text)
        return text[:max_chars]

    def _extract_pages_text(self, pdf_path: Path) -> list[str]:
        try:
            from pypdf import PdfReader  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "pypdf is required to read PDF text. Install dependencies from requirements.txt."
            ) from exc

        reader = PdfReader(str(pdf_path))
        pages_text: list[str] = []
        for page in reader.pages:
            text = page.extract_text() or ""
            pages_text.append(text)
        return pages_text

    def _extract_metadata(self, full_text: str) -> dict[str, str]:
        metadata: dict[str, str] = {}

        for field_name, patterns in self.config.metadata_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, full_text)
                if match:
                    metadata[field_name] = match.group(1).strip()
                    break

        # Generic fallback: pick "Label: Value" lines when custom regexes do not exist.
        if not metadata:
            for raw_line in full_text.splitlines():
                line = raw_line.strip()
                if not line or ":" not in line:
                    continue
                left, right = [part.strip() for part in line.split(":", 1)]
                if left and right and len(left) <= 40:
                    key = _normalize_key(left).replace(" ", "_")
                    metadata[key] = right
        return metadata

    def _extract_table(self, pdf_path: Path) -> dict[str, Any]:
        try:
            import pdfplumber  # type: ignore
        except ImportError:
            return {"headers": [], "rows": []}

        best_headers: list[str] = []
        best_rows: list[dict[str, str]] = []

        with pdfplumber.open(str(pdf_path)) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables() or []
                for table in tables:
                    parsed = self._table_to_rows(table)
                    rows = parsed["rows"]
                    if len(rows) > len(best_rows):
                        best_rows = rows
                        best_headers = parsed["headers"]

        return {"headers": best_headers, "rows": best_rows}

    def _table_to_rows(self, table: list[list[Any]]) -> dict[str, Any]:
        clean_rows: list[list[str]] = []
        for row in table:
            row_values = [_cell_text(cell) for cell in (row or [])]
            if any(value for value in row_values):
                clean_rows.append(row_values)

        if not clean_rows:
            return {"headers": [], "rows": []}

        header_idx = self._detect_header_row_index(clean_rows)
        headers = self._normalize_headers(clean_rows[header_idx])
        data_rows = clean_rows[header_idx + 1 :]

        result_rows: list[dict[str, str]] = []
        for row in data_rows:
            row_dict: dict[str, str] = {}
            for i, header in enumerate(headers):
                if not header:
                    continue
                row_dict[header] = row[i].strip() if i < len(row) else ""

            if not any(v for v in row_dict.values()):
                continue
            if self._should_skip_row(row_dict):
                continue

            result_rows.append(row_dict)

        return {"headers": headers, "rows": result_rows}

    def _detect_header_row_index(self, rows: list[list[str]]) -> int:
        best_idx = 0
        best_score = -1
        alias_map = self._alias_lookup(self.config.table_column_aliases)

        for idx, row in enumerate(rows[:5]):
            score = 0
            for cell in row:
                key = _normalize_key(cell)
                if not key:
                    continue
                if key in alias_map:
                    score += 3
                elif re.search(r"[a-zA-Z]", key):
                    score += 1
            if score > best_score:
                best_score = score
                best_idx = idx
        return best_idx

    def _normalize_headers(self, headers: list[str]) -> list[str]:
        alias_map = self._alias_lookup(self.config.table_column_aliases)
        normalized: list[str] = []
        used: dict[str, int] = {}

        for header in headers:
            key = _normalize_key(header)
            target = alias_map.get(key, key)
            if not target:
                normalized.append("")
                continue

            count = used.get(target, 0)
            used[target] = count + 1
            normalized.append(target if count == 0 else f"{target}_{count + 1}")
        return normalized

    def _alias_lookup(self, aliases: dict[str, list[str]]) -> dict[str, str]:
        lookup: dict[str, str] = {}
        for canonical, values in aliases.items():
            lookup[_normalize_key(canonical)] = canonical
            for value in values:
                lookup[_normalize_key(value)] = canonical
        return lookup

    def _should_skip_row(self, row: dict[str, str]) -> bool:
        if not self.config.skip_rows_if_contains:
            return False
        haystack = " ".join(v.lower() for v in row.values())
        return any(token.lower() in haystack for token in self.config.skip_rows_if_contains)
