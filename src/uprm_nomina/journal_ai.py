from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .csv_exporter import load_template_headers, write_csv_from_parsed
from .ollama_client import generate_json
from .parser import NominaPdfParser, ParserConfig


def build_journal_prompt(
    template_pdf_text: str,
    hours_input: str,
    template_headers: list[str] | None = None,
) -> str:
    headers_block = json.dumps(template_headers or [], ensure_ascii=False)
    return f"""
You are converting monthly worked-hours notes into a structured work journal based on a PDF example template.

Use the PDF text as a style/content example only (same type of entries/fields), but produce clean structured data.

Return ONLY valid JSON with this exact shape:
{{
  "metadata": {{
    "month": "...",
    "employee_name": "...",
    "department": "..."
  }},
  "rows": [
    {{
      "date": "YYYY-MM-DD or original date text",
      "hours": "number/string",
      "description": "work performed",
      "project": "",
      "notes": ""
    }}
  ]
}}

Rules:
- Do not invent confidential identifiers.
- If a field is unknown, leave it as empty string.
- Preserve all hours from the user input.
- Split entries into separate rows when multiple dates/tasks are present.
- If template CSV headers are provided, align row keys semantically to those columns when possible.

Template CSV headers (if any):
{headers_block}

PDF template text excerpt:
\"\"\"
{template_pdf_text}
\"\"\"

User monthly hours input:
\"\"\"
{hours_input}
\"\"\"
""".strip()


def convert_hours_with_ollama(
    template_pdf_path: str | Path,
    hours_input: str,
    output_csv_path: str | Path,
    template_csv_path: str | Path | None = None,
    mapping_path: str | Path | None = None,
    json_output_path: str | Path | None = None,
    ollama_model: str = "llama3.1",
    ollama_base_url: str = "http://127.0.0.1:11434",
) -> dict[str, Any]:
    config = ParserConfig.from_json(mapping_path)
    parser = NominaPdfParser(config=config)
    template_pdf_text = parser.extract_template_text(template_pdf_path)
    template_headers = load_template_headers(template_csv_path)

    prompt = build_journal_prompt(
        template_pdf_text=template_pdf_text,
        hours_input=hours_input,
        template_headers=template_headers,
    )
    ai_json = generate_json(prompt=prompt, model=ollama_model, base_url=ollama_base_url)

    parsed = {
        "source_pdf": str(template_pdf_path),
        "metadata": ai_json.get("metadata") if isinstance(ai_json.get("metadata"), dict) else {},
        "rows": ai_json.get("rows") if isinstance(ai_json.get("rows"), list) else [],
        "detected_table_headers": [],
        "page_count": None,
        "generator": {"provider": "ollama", "model": ollama_model},
    }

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
        "template_pdf_path": str(template_pdf_path),
        "output_csv_path": str(output_path),
        "rows_written": len(parsed["rows"]),
        "parsed": parsed,
    }

