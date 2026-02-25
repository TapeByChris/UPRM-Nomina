from __future__ import annotations

import argparse
import json
from pathlib import Path

from .service import convert_hours_with_ollama, convert_pdf_to_csv


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PDF template + CSV generator for nomina/journal workflows.")
    parser.add_argument(
        "--mode",
        choices=["extract", "ollama"],
        default="extract",
        help="extract = parse PDF table directly, ollama = use PDF as template and AI-structure hours input",
    )
    parser.add_argument("--pdf", required=True, help="Path to payroll PDF")
    parser.add_argument("--out", required=True, help="Output CSV path")
    parser.add_argument("--template-csv", help="Template CSV path (uses its headers/order)")
    parser.add_argument("--mapping", help="JSON mapping config path")
    parser.add_argument("--json-out", help="Optional path to save parsed JSON")
    parser.add_argument("--hours-text", help="Monthly hours text (for --mode ollama)")
    parser.add_argument("--hours-file", help="Path to text file containing monthly hours (for --mode ollama)")
    parser.add_argument("--ollama-model", default="llama3.1", help="Ollama model name")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434", help="Ollama base URL")
    return parser


def main() -> None:
    args = build_parser().parse_args()

    if args.mode == "ollama":
        hours_input = args.hours_text
        if args.hours_file:
            hours_input = Path(args.hours_file).read_text(encoding="utf-8")
        if not hours_input:
            raise SystemExit("For --mode ollama, provide --hours-text or --hours-file")

        result = convert_hours_with_ollama(
            template_pdf_path=args.pdf,
            hours_input=hours_input,
            output_csv_path=args.out,
            template_csv_path=args.template_csv,
            mapping_path=args.mapping,
            json_output_path=args.json_out,
            ollama_model=args.ollama_model,
            ollama_base_url=args.ollama_url,
        )
    else:
        result = convert_pdf_to_csv(
            pdf_path=args.pdf,
            output_csv_path=args.out,
            template_csv_path=args.template_csv,
            mapping_path=args.mapping,
            json_output_path=args.json_out,
        )

    print(json.dumps(
        {
            "output_csv_path": result["output_csv_path"],
            "rows_written": result["rows_written"],
            "detected_table_headers": result["parsed"].get("detected_table_headers", []),
            "metadata_keys": sorted((result["parsed"].get("metadata") or {}).keys()),
        },
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
