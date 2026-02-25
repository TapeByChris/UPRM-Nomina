from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from .service import convert_hours_with_ollama, convert_pdf_to_csv
from .timesheet_engine import generate_month_timesheet
from .web_ui import get_index_html

app = FastAPI(title="UPRM Nomina PDF to CSV", version="0.1.0")


class ConvertRequest(BaseModel):
    pdf_path: str
    output_csv_path: str
    template_csv_path: str | None = None
    mapping_path: str | None = None
    json_output_path: str | None = None


class OllamaJournalRequest(BaseModel):
    pdf_path: str
    output_csv_path: str
    hours_input: str
    template_csv_path: str | None = None
    mapping_path: str | None = None
    json_output_path: str | None = None
    ollama_model: str = "llama3.1"
    ollama_base_url: str = "http://127.0.0.1:11434"


class TimesheetGenerateRequest(BaseModel):
    prompt: str
    employee_name: str = ""
    month: int | None = None
    year: int | None = None
    hourly_rate: float = 10.50
    template_pdf_path: str | None = None
    use_ollama: bool = True
    ollama_model: str = "llama3.1"
    ollama_base_url: str = "http://127.0.0.1:11434"


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return get_index_html()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/timesheet/generate")
def timesheet_generate(req: TimesheetGenerateRequest) -> dict[str, Any]:
    if not req.prompt.strip():
        raise HTTPException(status_code=400, detail="prompt is required")
    if req.template_pdf_path and not Path(req.template_pdf_path).exists():
        raise HTTPException(status_code=404, detail=f"Template PDF not found: {req.template_pdf_path}")
    try:
        return generate_month_timesheet(
            prompt=req.prompt,
            hourly_rate=req.hourly_rate,
            month=req.month,
            year=req.year,
            employee_name=req.employee_name,
            template_pdf_path=req.template_pdf_path,
            use_ollama=req.use_ollama,
            ollama_model=req.ollama_model,
            ollama_base_url=req.ollama_base_url,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/convert")
def convert(req: ConvertRequest) -> dict[str, Any]:
    pdf_path = Path(req.pdf_path)
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"PDF not found: {pdf_path}")

    if req.template_csv_path and not Path(req.template_csv_path).exists():
        raise HTTPException(status_code=404, detail=f"Template CSV not found: {req.template_csv_path}")

    if req.mapping_path and not Path(req.mapping_path).exists():
        raise HTTPException(status_code=404, detail=f"Mapping file not found: {req.mapping_path}")

    result = convert_pdf_to_csv(
        pdf_path=req.pdf_path,
        output_csv_path=req.output_csv_path,
        template_csv_path=req.template_csv_path,
        mapping_path=req.mapping_path,
        json_output_path=req.json_output_path,
    )

    return {
        "output_csv_path": result["output_csv_path"],
        "rows_written": result["rows_written"],
        "detected_table_headers": result["parsed"].get("detected_table_headers", []),
        "metadata": result["parsed"].get("metadata", {}),
    }


@app.post("/convert-ollama")
def convert_ollama(req: OllamaJournalRequest) -> dict[str, Any]:
    pdf_path = Path(req.pdf_path)
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail=f"PDF not found: {pdf_path}")

    if req.template_csv_path and not Path(req.template_csv_path).exists():
        raise HTTPException(status_code=404, detail=f"Template CSV not found: {req.template_csv_path}")

    if req.mapping_path and not Path(req.mapping_path).exists():
        raise HTTPException(status_code=404, detail=f"Mapping file not found: {req.mapping_path}")

    try:
        result = convert_hours_with_ollama(
            template_pdf_path=req.pdf_path,
            hours_input=req.hours_input,
            output_csv_path=req.output_csv_path,
            template_csv_path=req.template_csv_path,
            mapping_path=req.mapping_path,
            json_output_path=req.json_output_path,
            ollama_model=req.ollama_model,
            ollama_base_url=req.ollama_base_url,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "output_csv_path": result["output_csv_path"],
        "rows_written": result["rows_written"],
        "metadata": result["parsed"].get("metadata", {}),
    }


@app.post("/convert-upload")
async def convert_upload(
    pdf: UploadFile = File(...),
    template_csv: UploadFile | None = File(default=None),
    mapping_json: UploadFile | None = File(default=None),
) -> dict[str, Any]:
    if not pdf.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="pdf must be a .pdf file")

    with TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        pdf_path = tmp / pdf.filename
        pdf_path.write_bytes(await pdf.read())

        template_path = None
        if template_csv is not None:
            template_path = tmp / (template_csv.filename or "template.csv")
            template_path.write_bytes(await template_csv.read())

        mapping_path = None
        if mapping_json is not None:
            mapping_path = tmp / (mapping_json.filename or "mapping.json")
            raw = await mapping_json.read()
            # Validate JSON early for clearer error.
            json.loads(raw.decode("utf-8"))
            mapping_path.write_bytes(raw)

        out_csv = tmp / "nomina_output.csv"
        out_json = tmp / "nomina_output.json"

        result = convert_pdf_to_csv(
            pdf_path=pdf_path,
            output_csv_path=out_csv,
            template_csv_path=template_path,
            mapping_path=mapping_path,
            json_output_path=out_json,
        )

        csv_text = out_csv.read_text(encoding="utf-8")
        return {
            "rows_written": result["rows_written"],
            "detected_table_headers": result["parsed"].get("detected_table_headers", []),
            "metadata": result["parsed"].get("metadata", {}),
            "csv_preview": csv_text[:4000],
        }
