from __future__ import annotations


def get_index_html() -> str:
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>UPRM Registro de Asistencia (AI)</title>
  <style>
    :root {
      --ink: #111;
      --paper: #d9d9d9;
      --box: #e8e8e8;
      --line: #222;
      --accent: #0d4ea6;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background: #cfcfcf;
      color: var(--ink);
      font-family: "Arial Narrow", Arial, sans-serif;
    }
    .page {
      width: min(1100px, 96vw);
      margin: 16px auto;
      background: var(--paper);
      border: 3px solid var(--line);
      padding: 12px;
    }
    .header-grid {
      display: grid;
      grid-template-columns: 2.4fr 1fr;
      gap: 8px;
      margin-bottom: 8px;
    }
    .panel {
      border: 2px solid var(--line);
      background: #ddd;
    }
    .panel .phead {
      font-weight: 700;
      padding: 4px 8px;
      border-bottom: 2px solid var(--line);
      background: #e5e5e5;
    }
    .panel .pbody { padding: 6px 8px; }
    .center-title {
      text-align: center;
      border: 2px solid var(--line);
      padding: 4px 8px;
      font-weight: 700;
      font-style: italic;
      font-size: 17px;
      margin-bottom: 8px;
    }
    .meta-grid {
      display: grid;
      grid-template-columns: 1.2fr 1fr;
      gap: 10px;
      margin-bottom: 10px;
    }
    .fields .row {
      display: grid;
      grid-template-columns: 175px 1fr;
      gap: 8px;
      align-items: center;
      margin-bottom: 4px;
    }
    .fields .row.two {
      grid-template-columns: 175px 1fr 130px 100px;
    }
    .box {
      min-height: 24px;
      border: 2px solid var(--line);
      background: var(--box);
      padding: 2px 6px;
      display: flex;
      align-items: center;
      justify-content: center;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .tiny-checks label {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      margin: 3px 0;
    }
    .tiny-box {
      width: 14px;
      height: 14px;
      border: 2px solid var(--line);
      display: inline-block;
      text-align: center;
      line-height: 10px;
      font-weight: 700;
      font-size: 12px;
    }
    .ai-panel {
      border: 2px solid var(--line);
      padding: 8px;
      background: #dedede;
      margin-bottom: 10px;
    }
    .ai-grid {
      display: grid;
      grid-template-columns: 1.2fr 1fr 1fr 1fr 1fr;
      gap: 8px;
      margin-bottom: 8px;
    }
    .ai-grid label, .controls label {
      display: flex;
      flex-direction: column;
      gap: 4px;
      font-size: 12px;
      font-weight: 700;
    }
    .ai-grid input, .controls input, .controls textarea {
      width: 100%;
      border: 2px solid var(--line);
      background: #f4f4f4;
      padding: 6px;
      font: inherit;
    }
    #prompt {
      min-height: 84px;
      resize: vertical;
      width: 100%;
      border: 2px solid var(--line);
      background: #f4f4f4;
      padding: 6px;
      font: inherit;
    }
    .actions {
      margin-top: 8px;
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }
    button {
      border: 2px solid var(--line);
      background: #efefef;
      padding: 6px 12px;
      font-weight: 700;
      cursor: pointer;
    }
    button:hover { background: #f7f7f7; }
    .status { font-size: 12px; color: #222; }
    .warn { color: #8a4b00; font-weight: 700; }
    .week-block {
      border-top: 2px solid var(--line);
      margin-top: 10px;
      padding-top: 8px;
    }
    .week-title {
      text-align: center;
      font-weight: 700;
      margin-bottom: 4px;
    }
    .week-title span { border-bottom: 2px solid var(--line); display: inline-block; min-width: 80px; text-align:center; }
    table.attendance {
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
      font-size: 12px;
      background: #ececec;
    }
    table.attendance th, table.attendance td {
      border: 2px solid var(--line);
      padding: 1px 3px;
      text-align: center;
      height: 20px;
      overflow: hidden;
      white-space: nowrap;
    }
    table.attendance th { font-weight: 700; background: #f1f1f1; }
    .left { text-align: left !important; }
    .week-total {
      display: grid;
      grid-template-columns: 1fr 140px;
      align-items: center;
      gap: 8px;
      margin-top: 2px;
      font-weight: 700;
    }
    .week-total .value {
      border: 2px solid var(--line);
      background: #f0f0f0;
      padding: 2px 6px;
      text-align: right;
    }
    .summary {
      margin-top: 14px;
      display: grid;
      grid-template-columns: 1.2fr 320px;
      gap: 10px;
      align-items: start;
    }
    .cert {
      border: 2px solid var(--line);
      min-height: 180px;
      padding: 10px;
      background: #e2e2e2;
      font-weight: 700;
      line-height: 1.35;
    }
    .totals {
      border: 2px solid var(--line);
      background: #e2e2e2;
      padding: 8px;
    }
    .totals .r {
      display: grid;
      grid-template-columns: 1fr 120px 1fr;
      gap: 6px;
      align-items: center;
      margin-bottom: 6px;
      font-weight: 700;
    }
    .money {
      border: 2px solid var(--line);
      background: #f5f5f5;
      padding: 4px 6px;
      text-align: right;
      min-height: 26px;
    }
    .footer-note {
      margin-top: 8px;
      font-size: 11px;
      color: #333;
    }
    .blue { color: var(--accent); text-decoration: underline; }
    @media (max-width: 900px) {
      .header-grid, .meta-grid, .summary { grid-template-columns: 1fr; }
      .ai-grid { grid-template-columns: 1fr 1fr; }
      .fields .row.two { grid-template-columns: 120px 1fr; }
      .week-total { grid-template-columns: 1fr; }
      table.attendance { font-size: 11px; }
    }
  </style>
</head>
<body>
  <div class="page">
    <div class="header-grid">
      <div class="panel">
        <div class="pbody" style="text-align:center; font-weight:700;">
          <div style="font-size:15px;">UNIVERSIDAD DE PUERTO RICO</div>
          <div style="font-size:14px;">RECINTO DE: <span class="blue">MAYAGÜEZ</span></div>
          <div style="font-size:12px;"><span class="blue">ASUNTOS ACADÉMICOS</span> / Oficina de la Decana</div>
          <div style="font-size:14px;">Facultad u Oficina</div>
        </div>
      </div>
      <div class="panel">
        <div class="phead">Elemento de Pago</div>
        <div class="pbody tiny-checks">
          <label><span class="tiny-box">x</span> JORNAL</label>
          <label><span class="tiny-box"></span> JORNAL VERANO</label>
          <label><span class="tiny-box"></span> PRIMERA EXPERIENCIA LABORAL INTERNA</label>
          <label><span class="tiny-box"></span> PRIMERA EXPERIENCIA LABORAL EXTERNA</label>
        </div>
      </div>
    </div>

    <div class="center-title">FORMULARIO REGISTRO DE ASISTENCIA</div>

    <div class="meta-grid">
      <div class="fields">
        <div class="row two"><div>Nombre</div><div class="box" id="vName">-</div><div>Num. Oracle</div><div class="box" id="vOracle"></div></div>
        <div class="row"><div>Núm. Seguro Social</div><div class="box" id="vSSN">-</div></div>
        <div class="row"><div>Núm. de Estudiante</div><div class="box" id="vStudent">-</div></div>
        <div class="row"><div>Numero de Cuenta Ufis</div><div class="box" id="vUfis">-</div></div>
      </div>
      <div class="panel">
        <div class="phead">AI Text Box (Ollama)</div>
        <div class="pbody" style="font-size:12px; line-height:1.3;">
          Describe your schedule in plain English/Spanish and the app fills each date of the month.
          Example: <b>I worked every Tuesday of February 2026 from 1am to 2pm at $10.50/hour</b>
        </div>
      </div>
    </div>

    <div class="ai-panel controls">
      <div class="ai-grid">
        <label>Nombre
          <input id="employee_name" placeholder="Christian Berberena Lugo" />
        </label>
        <label>Mes (1-12)
          <input id="month" type="number" min="1" max="12" value="2" />
        </label>
        <label>Año
          <input id="year" type="number" min="2000" max="2100" value="2026" />
        </label>
        <label>$ por hora
          <input id="hourly_rate" type="number" step="0.01" value="10.50" />
        </label>
        <label>Template PDF path (optional)
          <input id="template_pdf_path" placeholder="C:\\Users\\...\\Diciembre Nomina.pdf" />
        </label>
      </div>
      <label style="display:block; font-weight:700; margin-bottom:4px;">AI Prompt</label>
      <textarea id="prompt" placeholder="I worked every Tuesday of February 2026 from 1am to 2pm at $10.50/hour"></textarea>
      <div class="actions">
        <button id="generateBtn" type="button">Generate Attendance Form</button>
        <button id="exampleBtn" type="button">Load Example Prompt</button>
        <span class="status" id="status">Ready.</span>
      </div>
      <div id="warnings" class="status warn"></div>
    </div>

    <div id="weeksContainer"></div>

    <div class="summary">
      <div class="cert">
        Certifico que este estudiante ha sido nombrado de acuerdo a las leyes y reglamentos institucionales y que prestó servicios satisfactorios en el sitio y horas indicados, no siendo efectuado pago alguno por dichos servicios anteriormente.
        <div class="footer-note">Interfaz generada por AI (Ollama) + reglas de calendario mensual. Se rellenan horas 0.00 en los días no trabajados del mes.</div>
      </div>
      <div class="totals">
        <div class="r"><div>GRAN TOTAL DE HORAS</div><div class="money" id="grandHours">0.00</div><div></div></div>
        <div class="r"><div>SALARIO POR HORA</div><div class="money" id="hourlyRate">$ 0.00</div><div></div></div>
        <div class="r"><div>TOTAL A PAGAR</div><div class="money" id="totalOwed">$ 0.00</div><div></div></div>
      </div>
    </div>
  </div>

  <script>
    const el = (id) => document.getElementById(id);
    const fmt = (n) => Number(n || 0).toFixed(2);
    const money = (n) => '$ ' + Number(n || 0).toFixed(2);

    function firstShift(row, idx) {
      return (row.shifts && row.shifts[idx]) ? row.shifts[idx] : null;
    }

    function renderWeeks(data) {
      const container = el('weeksContainer');
      container.innerHTML = '';
      const meta = data.metadata || {};
      el('vName').textContent = meta.employee_name || el('employee_name').value || '-';
      el('grandHours').textContent = fmt(data.summary?.grand_total_hours);
      el('hourlyRate').textContent = money(data.summary?.hourly_rate);
      el('totalOwed').textContent = money(data.summary?.total_owed);
      el('warnings').textContent = (data.warnings || []).join(' | ');

      for (const week of (data.weeks || [])) {
        const block = document.createElement('div');
        block.className = 'week-block';
        const title = document.createElement('div');
        title.className = 'week-title';
        title.innerHTML = `Semana del <span>${week.start_day || ''}</span> al <span>${week.end_day || ''}</span> de <span>${week.month_name_es || ''}</span> <span>${week.year || ''}</span>`;
        block.appendChild(title);

        const tbl = document.createElement('table');
        tbl.className = 'attendance';
        tbl.innerHTML = `
          <thead>
            <tr>
              <th style="width:28px">DIA</th>
              <th style="width:36px">Día</th>
              <th style="width:36px">Mes</th>
              <th style="width:40px">Año</th>
              <th>ENTRADA</th>
              <th>SALIDA</th>
              <th>ENTRADA</th>
              <th>SALIDA</th>
              <th>ENTRADA</th>
              <th>SALIDA</th>
              <th style="width:66px">TOTAL</th>
              <th style="width:160px">FIRMA</th>
            </tr>
          </thead>
          <tbody></tbody>`;

        const tbody = tbl.querySelector('tbody');
        for (const row of (week.rows || [])) {
          const s1 = firstShift(row, 0);
          const s2 = firstShift(row, 1);
          const s3 = firstShift(row, 2);
          const tr = document.createElement('tr');
          const inMonth = !!row.in_month;
          tr.innerHTML = `
            <td>${row.weekday_letter || ''}</td>
            <td>${inMonth ? (row.day ?? '') : ''}</td>
            <td>${inMonth ? (row.month ?? '') : ''}</td>
            <td>${inMonth ? (row.year_2digit ?? '') : ''}</td>
            <td>${s1 ? s1.start_hhmm.replace(/^0/, '') : ''}</td>
            <td>${s1 ? s1.end_hhmm.replace(/^0/, '') : ''}</td>
            <td>${s2 ? s2.start_hhmm.replace(/^0/, '') : ''}</td>
            <td>${s2 ? s2.end_hhmm.replace(/^0/, '') : ''}</td>
            <td>${s3 ? s3.start_hhmm.replace(/^0/, '') : ''}</td>
            <td>${s3 ? s3.end_hhmm.replace(/^0/, '') : ''}</td>
            <td>${inMonth ? fmt(row.total_hours) : ''}</td>
            <td></td>`;
          tbody.appendChild(tr);
        }
        block.appendChild(tbl);

        const wt = document.createElement('div');
        wt.className = 'week-total';
        wt.innerHTML = `<div style="text-align:right;">TOTAL</div><div class="value">${fmt(week.week_total_hours)}</div>`;
        block.appendChild(wt);
        container.appendChild(block);
      }
    }

    async function generate() {
      el('status').textContent = 'Generating...';
      el('warnings').textContent = '';
      const payload = {
        prompt: el('prompt').value,
        employee_name: el('employee_name').value,
        month: Number(el('month').value),
        year: Number(el('year').value),
        hourly_rate: Number(el('hourly_rate').value),
        template_pdf_path: el('template_pdf_path').value || null,
        use_ollama: true,
        ollama_model: 'llama3.1',
        ollama_base_url: 'http://127.0.0.1:11434'
      };
      try {
        const resp = await fetch('/timesheet/generate', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify(payload)
        });
        const data = await resp.json();
        if (!resp.ok) {
          throw new Error(data.detail || JSON.stringify(data));
        }
        renderWeeks(data);
        el('status').textContent = 'Done.';
      } catch (err) {
        el('status').textContent = 'Error.';
        el('warnings').textContent = String(err);
      }
    }

    el('generateBtn').addEventListener('click', generate);
    el('exampleBtn').addEventListener('click', () => {
      el('prompt').value = 'I worked every Tuesday of February 2026 from 1am to 2pm at $10.50/hour';
      el('month').value = '2';
      el('year').value = '2026';
      el('hourly_rate').value = '10.50';
    });
  </script>
</body>
</html>"""

