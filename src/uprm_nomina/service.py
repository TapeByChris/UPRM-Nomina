from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .csv_exporter import load_template_headers, write_csv_from_parsed
from .journal_ai import convert_hours_with_ollama
from .parser import NominaPdfParser, ParserConfig


def convert_pdf_to_csv(
    pdf_path: str | Path,
    output_csv_path: str | Path,
    template_csv_path: str | Path | None = None,
    mapping_path: str | Path | None = None,
    json_output_path: str | Path | None = None,
) -> dict[str, Any]:
    config = ParserConfig.from_json(mapping_path)
    parser = NominaPdfParser(config=config)
    parsed = parser.parse(pdf_path)

    template_headers = load_template_headers(template_csv_path)
    output_path = write_csv_from_parsed(
        parsed=parsed,
        output_csv_path=output_csv_path,
        template_headers=template_headers,
        header_aliases=config.header_aliases,
    )

    if json_output_path:
        json_path = Path(json_output_path)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "pdf_path": str(pdf_path),
        "output_csv_path": str(output_path),
        "template_csv_path": str(template_csv_path) if template_csv_path else None,
        "json_output_path": str(json_output_path) if json_output_path else None,
        "rows_written": len(parsed.get("rows", []) or []),
        "parsed": parsed,
    }


__all__ = ["convert_pdf_to_csv", "convert_hours_with_ollama"]
