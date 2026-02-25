from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from .ollama_client import OllamaError, generate_json
from .parser import NominaPdfParser, ParserConfig

WEEKDAY_INDEX = {
    "monday": 0,
    "mon": 0,
    "lunes": 0,
    "tuesday": 1,
    "tue": 1,
    "tues": 1,
    "martes": 1,
    "wednesday": 2,
    "wed": 2,
    "miercoles": 2,
    "miércoles": 2,
    "thursday": 3,
    "thu": 3,
    "thurs": 3,
    "jueves": 3,
    "friday": 4,
    "fri": 4,
    "viernes": 4,
    "saturday": 5,
    "sat": 5,
    "sabado": 5,
    "sábado": 5,
    "sunday": 6,
    "sun": 6,
    "domingo": 6,
}

MONTH_INDEX = {
    "january": 1,
    "jan": 1,
    "enero": 1,
    "february": 2,
    "feb": 2,
    "febrero": 2,
    "march": 3,
    "mar": 3,
    "marzo": 3,
    "april": 4,
    "apr": 4,
    "abril": 4,
    "may": 5,
    "mayo": 5,
    "june": 6,
    "jun": 6,
    "junio": 6,
    "july": 7,
    "jul": 7,
    "julio": 7,
    "august": 8,
    "aug": 8,
    "agosto": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "septiembre": 9,
    "october": 10,
    "oct": 10,
    "octubre": 10,
    "november": 11,
    "nov": 11,
    "noviembre": 11,
    "december": 12,
    "dec": 12,
    "diciembre": 12,
}

SPANISH_WEEK_LETTERS = ["L", "K", "M", "J", "V", "S", "D"]
SPANISH_MONTHS = {
    1: "enero",
    2: "febrero",
    3: "marzo",
    4: "abril",
    5: "mayo",
    6: "junio",
    7: "julio",
    8: "agosto",
    9: "septiembre",
    10: "octubre",
    11: "noviembre",
    12: "diciembre",
}


@dataclass
class Shift:
    start_minutes: int
    end_minutes: int
    description: str = ""

    @property
    def duration_hours(self) -> float:
        minutes = self.end_minutes - self.start_minutes
        if minutes < 0:
            minutes += 24 * 60
        return round(minutes / 60.0, 2)


def generate_month_timesheet(
    prompt: str,
    *,
    hourly_rate: float = 10.50,
    month: int | None = None,
    year: int | None = None,
    employee_name: str = "",
    template_pdf_path: str | Path | None = None,
    use_ollama: bool = True,
    ollama_model: str = "llama3.1",
    ollama_base_url: str = "http://127.0.0.1:11434",
) -> dict[str, Any]:
    warnings: list[str] = []
    parsed_intent: dict[str, Any] | None = None

    if use_ollama:
        try:
            parsed_intent = _interpret_prompt_with_ollama(
                prompt=prompt,
                template_pdf_path=template_pdf_path,
                ollama_model=ollama_model,
                ollama_base_url=ollama_base_url,
            )
        except Exception as exc:
            warnings.append(f"Ollama parse failed, using fallback parser: {exc}")

    if parsed_intent is None:
        parsed_intent = _fallback_parse_prompt(prompt)

    month = month or _coerce_month(parsed_intent.get("month"))
    year = year or _coerce_year(parsed_intent.get("year"))
    if month is None or year is None:
        raise ValueError("Could not determine month/year. Include them in the prompt or send month/year fields.")

    if parsed_intent.get("hourly_rate") not in (None, ""):
        try:
            hourly_rate = float(parsed_intent["hourly_rate"])
        except (TypeError, ValueError):
            warnings.append("Could not parse hourly rate from prompt; using provided/default hourly rate.")

    if not employee_name and isinstance(parsed_intent.get("employee_name"), str):
        employee_name = parsed_intent["employee_name"].strip()

    rules = _normalize_rules(parsed_intent.get("rules", []))
    explicit_entries = _normalize_date_entries(parsed_intent.get("date_entries", []))
    exclusions = {
        _parse_iso_date(v)
        for v in (parsed_intent.get("exclusions") or [])
        if isinstance(v, str) and _parse_iso_date(v) is not None
    }

    calendar_rows = _expand_month(
        month=month,
        year=year,
        rules=rules,
        explicit_entries=explicit_entries,
        exclusions=exclusions,
    )
    weeks = _group_weeks(calendar_rows)

    grand_total = round(sum(day["total_hours"] for day in calendar_rows), 2)
    total_owed = round(grand_total * hourly_rate, 2)

    return {
        "metadata": {
            "employee_name": employee_name,
            "month": month,
            "month_name_es": SPANISH_MONTHS[month],
            "year": year,
            "hourly_rate": round(hourly_rate, 2),
        },
        "weeks": weeks,
        "days": calendar_rows,
        "summary": {
            "grand_total_hours": grand_total,
            "hourly_rate": round(hourly_rate, 2),
            "total_owed": total_owed,
        },
        "warnings": warnings,
        "parsed_intent": parsed_intent,
    }


def _interpret_prompt_with_ollama(
    *,
    prompt: str,
    template_pdf_path: str | Path | None,
    ollama_model: str,
    ollama_base_url: str,
) -> dict[str, Any]:
    template_text = ""
    if template_pdf_path:
        path = Path(template_pdf_path)
        if path.exists():
            parser = NominaPdfParser(config=ParserConfig())
            try:
                template_text = parser.extract_template_text(path, max_chars=3000)
            except Exception:
                template_text = ""

    ai_prompt = f"""
You are extracting a monthly work schedule specification from a user's natural-language request.
Return ONLY valid JSON using this schema:
{{
  "employee_name": "",
  "month": 1,
  "year": 2026,
  "hourly_rate": 10.5,
  "rules": [
    {{
      "type": "weekly",
      "weekday": "tuesday",
      "start": "01:00",
      "end": "14:00",
      "description": "optional"
    }}
  ],
  "date_entries": [
    {{
      "date": "2026-02-03",
      "start": "09:00",
      "end": "11:00",
      "description": ""
    }}
  ],
  "exclusions": ["2026-02-17"]
}}

Rules:
- `month` may be number or month name if unclear, but prefer month number.
- Convert times to 24-hour HH:MM.
- Preserve the user's intent exactly.
- If user says "every Tuesday of February", use one weekly rule.
- Do not expand every date yourself; leave expansion to the server.

PDF attendance form context (optional):
\"\"\"{template_text}\"\"\"

User request:
\"\"\"{prompt}\"\"\"
""".strip()

    data = generate_json(
        prompt=ai_prompt,
        model=ollama_model,
        base_url=ollama_base_url,
        timeout_seconds=120,
    )
    if not isinstance(data, dict):
        raise OllamaError("Ollama did not return an object")
    return data


def _fallback_parse_prompt(prompt: str) -> dict[str, Any]:
    month = None
    year = None
    lowered = prompt.lower()
    for token, idx in MONTH_INDEX.items():
        if re.search(rf"\b{re.escape(token)}\b", lowered):
            month = idx
            break
    year_match = re.search(r"\b(20\d{2})\b", prompt)
    if year_match:
        year = int(year_match.group(1))

    weekday = None
    for token, idx in WEEKDAY_INDEX.items():
        if re.search(rf"\b{re.escape(token)}\b", lowered):
            if "every" in lowered or "cada" in lowered:
                weekday = idx
                weekday_name = _weekday_name_en(idx)
                break
    time_match = re.search(
        r"(?i)(?:from|de)\s+([0-9]{1,2}(?::[0-9]{2})?\s*[ap]m?)\s+(?:to|a)\s+([0-9]{1,2}(?::[0-9]{2})?\s*[ap]m?)",
        prompt,
    )
    rate_match = re.search(r"(?i)\$?\s*([0-9]+(?:\.[0-9]{1,2})?)\s*(?:/?\s*hour|por hora)", prompt)

    rules: list[dict[str, Any]] = []
    if weekday is not None and time_match:
        rules.append(
            {
                "type": "weekly",
                "weekday": _weekday_name_en(weekday),
                "start": _normalize_time_token(time_match.group(1)),
                "end": _normalize_time_token(time_match.group(2)),
                "description": "",
            }
        )

    if not rules:
        raise ValueError(
            "Fallback parser could not understand the prompt. Try a prompt like: "
            "'I worked every Tuesday of February 2026 from 1am to 2pm at $10.50/hour'"
        )

    result: dict[str, Any] = {"month": month, "year": year, "rules": rules}
    if rate_match:
        result["hourly_rate"] = float(rate_match.group(1))
    return result


def _normalize_rules(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        if str(item.get("type", "")).lower() != "weekly":
            continue
        weekday = item.get("weekday")
        weekday_idx = _coerce_weekday(weekday)
        start = _parse_hhmm(str(item.get("start", "")))
        end = _parse_hhmm(str(item.get("end", "")))
        if weekday_idx is None or start is None or end is None:
            continue
        out.append(
            {
                "type": "weekly",
                "weekday_idx": weekday_idx,
                "start_minutes": start,
                "end_minutes": end,
                "description": str(item.get("description", "")).strip(),
            }
        )
    return out


def _normalize_date_entries(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    out: list[dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        d = _parse_iso_date(str(item.get("date", "")))
        start = _parse_hhmm(str(item.get("start", "")))
        end = _parse_hhmm(str(item.get("end", "")))
        if d is None or start is None or end is None:
            continue
        out.append(
            {
                "date": d,
                "start_minutes": start,
                "end_minutes": end,
                "description": str(item.get("description", "")).strip(),
            }
        )
    return out


def _expand_month(
    *,
    month: int,
    year: int,
    rules: list[dict[str, Any]],
    explicit_entries: list[dict[str, Any]],
    exclusions: set[date],
) -> list[dict[str, Any]]:
    _, last_day = calendar.monthrange(year, month)
    explicit_by_date: dict[date, list[Shift]] = {}
    for entry in explicit_entries:
        d = entry["date"]
        explicit_by_date.setdefault(d, []).append(
            Shift(entry["start_minutes"], entry["end_minutes"], entry.get("description", ""))
        )

    rows: list[dict[str, Any]] = []
    for day_num in range(1, last_day + 1):
        d = date(year, month, day_num)
        shifts: list[Shift] = []

        if d in explicit_by_date:
            shifts.extend(explicit_by_date[d])
        else:
            for rule in rules:
                if d.weekday() == rule["weekday_idx"] and d not in exclusions:
                    shifts.append(
                        Shift(
                            start_minutes=rule["start_minutes"],
                            end_minutes=rule["end_minutes"],
                            description=rule.get("description", ""),
                        )
                    )

        total_hours = round(sum(s.duration_hours for s in shifts), 2)
        rows.append(
            {
                "date": d.isoformat(),
                "year": year,
                "month": month,
                "day": day_num,
                "weekday_index": d.weekday(),
                "weekday_letter": SPANISH_WEEK_LETTERS[d.weekday()],
                "shifts": [
                    {
                        "start": _format_time_display(s.start_minutes),
                        "end": _format_time_display(s.end_minutes),
                        "start_hhmm": _format_time_hhmm(s.start_minutes),
                        "end_hhmm": _format_time_hhmm(s.end_minutes),
                        "hours": s.duration_hours,
                        "description": s.description,
                    }
                    for s in shifts[:3]
                ],
                "total_hours": total_hours,
                "worked": bool(shifts),
            }
        )
    return rows


def _group_weeks(days: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not days:
        return []
    year = days[0]["year"]
    month = days[0]["month"]
    cal = calendar.Calendar(firstweekday=0)  # Monday
    day_lookup = {d["day"]: d for d in days}
    weeks: list[dict[str, Any]] = []
    for week in cal.monthdayscalendar(year, month):
        rows: list[dict[str, Any]] = []
        week_total = 0.0
        week_days_in_month: list[int] = []
        for weekday_idx, day_num in enumerate(week):
            if day_num == 0:
                rows.append(
                    {
                        "weekday_index": weekday_idx,
                        "weekday_letter": SPANISH_WEEK_LETTERS[weekday_idx],
                        "day": "",
                        "month": month,
                        "year_2digit": str(year)[-2:],
                        "shifts": [],
                        "total_hours": 0.0,
                        "worked": False,
                        "in_month": False,
                    }
                )
                continue
            row = dict(day_lookup[day_num])
            row["year_2digit"] = str(year)[-2:]
            row["in_month"] = True
            rows.append(row)
            week_total += float(row["total_hours"])
            week_days_in_month.append(day_num)
        weeks.append(
            {
                "start_day": week_days_in_month[0] if week_days_in_month else "",
                "end_day": week_days_in_month[-1] if week_days_in_month else "",
                "month": month,
                "month_name_es": SPANISH_MONTHS[month],
                "year": year,
                "rows": rows,
                "week_total_hours": round(week_total, 2),
            }
        )
    return weeks


def _coerce_month(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        m = int(value)
        return m if 1 <= m <= 12 else None
    s = str(value).strip().lower()
    if s.isdigit():
        m = int(s)
        return m if 1 <= m <= 12 else None
    return MONTH_INDEX.get(s)


def _coerce_year(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        y = int(value)
        return y if 1900 <= y <= 2100 else None
    s = str(value).strip()
    if s.isdigit():
        y = int(s)
        return y if 1900 <= y <= 2100 else None
    return None


def _coerce_weekday(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        idx = int(value)
        return idx if 0 <= idx <= 6 else None
    s = str(value).strip().lower()
    return WEEKDAY_INDEX.get(s)


def _parse_iso_date(value: str) -> date | None:
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", value.strip())
    if not match:
        return None
    try:
        return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return None


def _parse_hhmm(value: str) -> int | None:
    value = value.strip()
    match = re.fullmatch(r"(\d{1,2}):(\d{2})", value)
    if not match:
        return None
    h = int(match.group(1))
    m = int(match.group(2))
    if not (0 <= h <= 23 and 0 <= m <= 59):
        return None
    return h * 60 + m


def _normalize_time_token(token: str) -> str:
    token = " ".join(token.strip().lower().split())
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*([ap])m?", token)
    if not match:
        raise ValueError(f"Unsupported time token: {token}")
    hour = int(match.group(1))
    minute = int(match.group(2) or "00")
    ampm = match.group(3)
    if hour == 12:
        hour = 0
    if ampm == "p":
        hour += 12
    return f"{hour:02d}:{minute:02d}"


def _format_time_display(total_minutes: int) -> str:
    hour = (total_minutes // 60) % 24
    minute = total_minutes % 60
    suffix = "AM" if hour < 12 else "PM"
    h12 = hour % 12
    if h12 == 0:
        h12 = 12
    return f"{h12}:{minute:02d} {suffix}"


def _format_time_hhmm(total_minutes: int) -> str:
    hour = (total_minutes // 60) % 24
    minute = total_minutes % 60
    return f"{hour:02d}:{minute:02d}"


def _weekday_name_en(idx: int) -> str:
    return ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"][idx]

