# UPRM-Nomina

Python project to extract payroll ("nomina") data from a PDF and fill a CSV using a template's column order.

This includes:

- A CLI (`python -m uprm_nomina.cli`)
- An optional FastAPI app (`uvicorn uprm_nomina.api:app --reload`)
- A web UI at `http://127.0.0.1:8000/` that mimics the UPRM attendance form and includes an AI text box
- Configurable mapping rules so the parser can be adapted to your exact PDF format
- An Ollama mode that uses the PDF as a journal/example template and structures your monthly hours input with AI

## License

MIT (`LICENSE`)

## What "template-based CSV" means

If you provide a CSV template file, the output CSV will use the same headers and column order.

Because CSV is plain text, it cannot look visually identical to a PDF. This project preserves the data structure (columns/order), not the PDF design.

## Folder structure

- `src/uprm_nomina/parser.py` - PDF extraction and parsing
- `src/uprm_nomina/csv_exporter.py` - Writes template-based CSV files
- `src/uprm_nomina/cli.py` - Command-line interface
- `src/uprm_nomina/api.py` - FastAPI endpoint
- `sample_mapping.json` - Example mapping configuration

## Install

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## CLI usage

Basic:

```bash
python -m uprm_nomina.cli --pdf "C:\Users\itszi\Downloads\Diciembre Nomina.pdf" --out ".\output\nomina.csv"
```

Use Ollama to structure a monthly journal from your hours:

```bash
python -m uprm_nomina.cli ^
  --mode ollama ^
  --pdf "C:\Users\itszi\Downloads\Diciembre Nomina.pdf" ^
  --template-csv ".\template.csv" ^
  --hours-text "Jan 3 - 4 hours cataloging; Jan 5 - 6.5 hours front desk + inventory" ^
  --ollama-model llama3.1 ^
  --out ".\output\journal.csv" ^
  --json-out ".\output\journal.json"
```

Or read the hours input from a file:

```bash
python -m uprm_nomina.cli --mode ollama --pdf ".\journal_template.pdf" --hours-file ".\hours_month.txt" --out ".\output\journal.csv"
```

Using a CSV template (recommended):

```bash
python -m uprm_nomina.cli ^
  --pdf "C:\Users\itszi\Downloads\Diciembre Nomina.pdf" ^
  --template-csv ".\template.csv" ^
  --mapping ".\sample_mapping.json" ^
  --out ".\output\nomina.csv"
```

Save parsed JSON too (for debugging):

```bash
python -m uprm_nomina.cli --pdf "C:\Users\itszi\Downloads\Diciembre Nomina.pdf" --out ".\output\nomina.csv" --json-out ".\output\nomina.json"
```

## FastAPI usage

Run API:

```bash
uvicorn uprm_nomina.api:app --app-dir src --reload
```

Open UI in browser:

```bash
http://127.0.0.1:8000/
```

POST with local file paths:

```bash
curl -X POST "http://127.0.0.1:8000/convert" ^
  -H "Content-Type: application/json" ^
  -d "{\"pdf_path\":\"C:\\\\Users\\\\itszi\\\\Downloads\\\\Diciembre Nomina.pdf\",\"template_csv_path\":\"C:\\\\path\\\\template.csv\",\"output_csv_path\":\"C:\\\\path\\\\nomina_out.csv\"}"
```

Or upload files:

- `POST /convert-upload`
- form fields:
  - `pdf` (required)
  - `template_csv` (optional)
  - `mapping_json` (optional)

Ollama journal mode (path-based):

```bash
curl -X POST "http://127.0.0.1:8000/convert-ollama" ^
  -H "Content-Type: application/json" ^
  -d "{\"pdf_path\":\"C:\\\\Users\\\\itszi\\\\Downloads\\\\Diciembre Nomina.pdf\",\"output_csv_path\":\"C:\\\\temp\\\\journal.csv\",\"hours_input\":\"Jan 3: 4h shelving; Jan 5: 5h circulation\",\"ollama_model\":\"llama3.1\"}"
```

## Ollama setup

1. Install Ollama locally.
2. Start Ollama (default endpoint is `http://127.0.0.1:11434`).
3. Pull a model, for example:

```bash
ollama pull llama3.1
```

## Next step to finalize your exact PDF

1. If using direct PDF extraction mode, run once with `--json-out`.
2. If using Ollama mode, start with simple `--hours-text` and inspect `journal.json`.
3. Adjust `sample_mapping.json` and/or your CSV template headers to match your exact journal format.
