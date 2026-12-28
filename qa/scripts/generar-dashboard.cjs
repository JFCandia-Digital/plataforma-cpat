const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const p = path.join(__dirname, '..', 'playwright-report', 'results.json');
if (!fs.existsSync(p)) {
  console.error('No existe results.json');
  process.exit(1);
}

let raw = fs.readFileSync(p);
if (raw.length >= 2 && raw[0] === 0xff && raw[1] === 0xfe) {
  raw = Buffer.from(raw.toString('utf16le'), 'utf8');
}
const txt = raw.toString('utf8').replace(/^\uFEFF/, '').trim();
const i = txt.indexOf('{');
if (i === -1) {
  console.error('results.json sin JSON válido');
  process.exit(1);
}

const d = JSON.parse(txt.slice(i));
const stats = d.stats || {};
const passed = stats.expected || 0;
const failed = stats.unexpected || 0;
const flaky = stats.flaky || 0;
const skipped = stats.skipped || 0;
const total = passed + failed + flaky + skipped || 1;
const pct = Math.round((passed / total) * 100);
const isPass = failed === 0 && flaky === 0;

function tryGit(cmd) {
  try {
    return execSync(cmd, { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim();
  } catch {
    return '';
  }
}
const gitBranch = tryGit('git rev-parse --abbrev-ref HEAD') || 'n/a';
const gitCommit = tryGit('git rev-parse --short HEAD') || 'n/a';

const items = [];
function walk(suites, file = '') {
  for (const s of suites || []) {
    const cf = s.file || file;
    for (const sp of s.specs || []) {
      for (const t of sp.tests || []) {
        const last = (t.results || []).slice(-1)[0] || {};
        const rawErr = (last.error && (last.error.message || last.error.value) || '')
          .replace(/\u001b\[[0-9;]*m/g, '')
          .trim();
        const attachments = (last.attachments || [])
          .filter(a => a && a.path)
          .map(a => ({ name: a.name || path.basename(a.path), path: a.path }));
        items.push({
          file: cf,
          title: sp.title,
          status: t.status || 'expected',
          dur: last.duration || 0,
          err: rawErr,
          attachments,
        });
      }
    }
    walk(s.suites, cf);
  }
}
walk(d.suites);

const totalDurMs = items.reduce((acc, x) => acc + (x.dur || 0), 0);

function classifyError(msg, title, file) {
  const hay = `${msg} ${title} ${file}`.toLowerCase();
  if (/wcag|axe|color-contrast|aria-|accesibilidad/.test(hay)) {
    return { cat: 'WCAG 2.1 AA', hint: 'Revisar contraste, roles ARIA o etiquetas visibles en el componente.' };
  }
  if (/expected:\s*(4\d\d|5\d\d)|received:\s*(4\d\d|5\d\d)|problem\+json|rfc\s*9457|status\(\)/.test(hay)) {
    return { cat: 'Contrato API', hint: 'Validar status code, validación de query params y payload application/problem+json.' };
  }
  if (/timeout|etimedout|econnrefused|enotfound|fetch failed|navigation/.test(hay)) {
    return { cat: 'Red / Timeout', hint: 'Confirmar que el backend/staging responda y revisar esperas o CORS.' };
  }
  return { cat: 'Aserción', hint: 'Inspeccionar Expected vs. Received y abrir el Trace Viewer del caso.' };
}

const byFile = {};
for (const it of items) {
  const k = it.file || 'general';
  if (!byFile[k]) byFile[k] = { file: k, total: 0, fail: 0, dur: 0 };
  byFile[k].total++;
  byFile[k].dur += it.dur;
  if (it.status === 'unexpected' || it.status === 'flaky') byFile[k].fail++;
}
const files = Object.values(byFile).sort((a, b) => b.dur - a.dur);
const maxDur = Math.max(1, ...files.map(f => f.dur));

const esc = s => String(s || '')
  .replace(/&/g, '&amp;')
  .replace(/</g, '&lt;')
  .replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;');

const failItems = items.filter(x => x.status === 'unexpected' || x.status === 'flaky');
const batchCmd = [...new Set(failItems.map(x => x.file))]
  .map(f => `npx playwright test ${f}`)
  .join(' && ');
const fullBatchCmd = batchCmd ? `cd qa && ${batchCmd}` : '';

const failRows = failItems.map(x => {
  const cmd = `cd qa && npx playwright test ${x.file}`;
  const lines = x.err.split('\n').map(l => l.trim()).filter(Boolean);
  const summary = lines[0] || 'Error sin detalle';
  const diag = classifyError(x.err, x.title, x.file);
  const evLinks = x.attachments.slice(0, 2).map(a => {
    const rel = a.path.replace(/\\/g, '/');
    return `<a class="ev-link" href="${esc(rel)}" target="_blank">${esc(a.name)}</a>`;
  }).join(' ');

  return `<tr data-status="${esc(x.status)}" data-search="${esc(`${x.file} ${x.title} ${x.err} ${diag.cat}`.toLowerCase())}">
    <td>
      <span class="badge ${x.status === 'flaky' ? 'warn' : 'fail'}">${esc(x.status.toUpperCase())}</span>
      <div class="cat-tag">${esc(diag.cat)}</div>
    </td>
    <td class="mono">${esc(x.file)}</td>
    <td>
      <div class="test-title">${esc(x.title)}</div>
      <div class="hint">${esc(diag.hint)}</div>
    </td>
    <td>
      <details class="err-box">
        <summary class="mono err-sum">${esc(summary)}</summary>
        <pre class="mono err-pre">${esc(x.err || 'Sin stack disponible')}</pre>
      </details>
      ${evLinks ? `<div class="ev-row">${evLinks}</div>` : ''}
    </td>
    <td class="cmd-cell">
      <code class="mono">${esc(cmd)}</code>
      <button class="copy-btn" onclick="copyCmd(this)" data-cmd="${esc(cmd)}">Copiar</button>
    </td>
  </tr>`;
}).join('');

const bars = files.map(f => {
  const w = Math.max(f.dur > 0 ? 4 : 0, Math.round((f.dur / maxDur) * 100));
  const avgSec = ((f.dur / Math.max(1, f.total)) / 1000).toFixed(2);
  const grad = f.fail
    ? 'linear-gradient(90deg,#ef4444,#b91c1c)'
    : 'linear-gradient(90deg,#0ea5e9,#0f766e)';
  return `<div class="bar-row" title="Promedio por test: ${avgSec}s">
    <div class="bar-lbl mono" title="${esc(f.file)}">${esc(f.file)}</div>
    <div class="bar-track"><div class="bar-fill" style="width:${w}%;background:${grad}"></div></div>
    <div class="bar-val">${(f.dur / 1000).toFixed(2)}s <span class="muted">(${f.total} · ~${avgSec}s)</span></div>
  </div>`;
}).join('');

const r = 72;
const circ = 2 * Math.PI * r;
const pLen = (passed / total) * circ;
const fLen = (failed / total) * circ;
const kLen = (flaky / total) * circ;
const sLen = (skipped / total) * circ;
const nowStr = new Date().toLocaleString('es-CL', { dateStyle: 'medium', timeStyle: 'short' });

const html = `<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <title>Dashboard QA Corporativo — Plataforma CPAT</title>
  <style>
    :root{
      --surface:#ffffff; --surface-2:#f1f5f9; --ink:#0f172a; --muted:#475569;
      --line:#e2e8f0; --ok:#0f766e; --bad:#991b1b; --bad-bg:#fecaca;
      --warn:#92400e; --warn-bg:#fde68a; --navy:#0b1f3a; --accent:#0284c7;
    }
    *{box-sizing:border-box}
    body{
      margin:0; font-family:Inter,'Segoe UI',system-ui,-apple-system,sans-serif; color:var(--ink);
      background:
        radial-gradient(950px 440px at 85% -5%, rgba(14,165,233,.24), transparent 60%),
        radial-gradient(750px 380px at 10% 0%, rgba(15,118,110,.18), transparent 55%),
        linear-gradient(180deg, #0b1320 0px, #0b1320 232px, #eef2f6 232px, #eef2f6 100%);
      min-height:100vh;
    }
    .wrap{max-width:1380px; margin:0 auto; padding:26px 28px 56px}
    .hero{
      background:linear-gradient(135deg, rgba(11,31,58,.97), rgba(22,58,99,.95));
      border:1px solid rgba(255,255,255,.14); border-radius:16px; padding:24px 30px; color:#fff;
      display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:16px;
      box-shadow:0 20px 45px rgba(2,6,23,.35);
    }
    .hero-kicker{font-size:12px; letter-spacing:.12em; text-transform:uppercase; color:#7dd3fc; font-weight:700}
    .hero h1{margin:6px 0 4px; font-size:27px; font-weight:700; letter-spacing:-.02em}
    .hero p{margin:0; color:#cbd5e1; font-size:13.5px}
    .hero-actions{display:flex; align-items:center; gap:10px; flex-wrap:wrap}
    .pill{padding:7px 14px; border-radius:999px; font-weight:700; font-size:12.5px; letter-spacing:.04em}
    .pill.pass{background:#10b981; color:#052e16}
    .pill.fail{background:#e11d48; color:#fff}
    .btn{
      display:inline-flex; align-items:center; gap:6px; padding:8px 14px; border-radius:10px;
      background:rgba(255,255,255,.12); color:#fff; text-decoration:none; font-size:13px; font-weight:600;
      border:1px solid rgba(255,255,255,.22); cursor:pointer;
    }
    .btn:hover{background:rgba(255,255,255,.2)}
    .grid-top{display:grid; grid-template-columns:1.35fr 1fr; gap:18px; margin-top:20px; align-items:stretch}
    .kpis{display:grid; grid-template-columns:repeat(3,1fr); gap:14px}
    .kpi{
      background:var(--surface); border:1px solid var(--line); border-radius:14px; padding:18px 20px;
      box-shadow:0 8px 24px rgba(15,23,42,.06); position:relative; overflow:hidden;
      display:flex; flex-direction:column; justify-content:center;
    }
    .kpi::before{content:''; position:absolute; top:0; left:0; right:0; height:4px; background:var(--accent)}
    .kpi.ok::before{background:#0d9488}
    .kpi.bad::before{background:#dc2626}
    .kpi.warn::before{background:#d97706}
    .kpi .lbl{font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); font-weight:600}
    .kpi .val{font-size:32px; font-weight:800; margin-top:6px; font-variant-numeric:tabular-nums}
    .kpi.ok .val{color:var(--ok)}
    .kpi.bad .val{color:#b91c1c}
    .kpi.warn .val{color:#b45309}
    .card{
      background:var(--surface); border:1px solid var(--line); border-radius:14px; padding:22px 24px;
      box-shadow:0 8px 24px rgba(15,23,42,.06); margin-top:18px;
    }
    .grid-top .card{margin-top:0; display:flex; flex-direction:column; justify-content:space-between}
    .card-head{display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:12px; margin-bottom:14px}
    .card-head h2{margin:0; font-size:16px; font-weight:700; color:var(--navy)}
    .toolbar{display:flex; flex-wrap:wrap; gap:8px; align-items:center}
    .search{
      border:1px solid #cbd5e1; border-radius:8px; padding:6px 11px; font-size:12.5px; min-width:220px;
      background:#fff; color:var(--ink);
    }
    .flt{
      border:1px solid #cbd5e1; background:#fff; color:#334155; border-radius:8px;
      padding:6px 10px; font-size:12px; font-weight:600; cursor:pointer;
    }
    .flt.active{background:var(--navy); color:#fff; border-color:var(--navy)}
    .donut-wrap{display:flex; align-items:center; justify-content:center; gap:32px; padding:8px 6px; flex:1}
    .donut-svg{width:190px; height:190px; flex-shrink:0}
    .legend{display:grid; gap:11px; font-size:14px; min-width:190px}
    .legend-item{
      display:flex; justify-content:space-between; align-items:center; gap:16px;
      padding:8px 12px; border-radius:10px; background:var(--surface-2);
    }
    .legend-item b{font-variant-numeric:tabular-nums; font-size:15px}
    .dot{width:11px; height:11px; border-radius:50%; display:inline-block; margin-right:9px}
    .mono{font-family:'Cascadia Code','JetBrains Mono',Consolas,monospace; font-size:12.5px}
    table{width:100%; border-collapse:collapse; font-size:13px}
    th{background:var(--surface-2); color:var(--muted); font-size:11.5px; text-transform:uppercase; letter-spacing:.05em; padding:11px 12px; text-align:left; border-bottom:1px solid var(--line)}
    td{padding:12px; border-bottom:1px solid var(--line); vertical-align:top}
    .badge{padding:4px 10px; border-radius:999px; font-size:11px; font-weight:800; display:inline-block}
    .badge.fail{background:var(--bad-bg); color:var(--bad)}
    .badge.warn{background:var(--warn-bg); color:var(--warn)}
    .cat-tag{margin-top:6px; font-size:11px; font-weight:700; color:#0369a1; background:#e0f2fe; padding:2px 8px; border-radius:6px; display:inline-block}
    .test-title{font-weight:700; color:#0f172a}
    .hint{margin-top:4px; font-size:12px; color:#475569}
    .err-box summary{cursor:pointer; color:#991b1b; font-weight:600; list-style:none}
    .err-box summary::-webkit-details-marker{display:none}
    .err-pre{
      margin:8px 0 0; padding:10px 12px; border-radius:8px; background:#0f172a; color:#f8fafc;
      font-size:11.5px; line-height:1.45; white-space:pre-wrap; max-height:190px; overflow:auto;
    }
    .ev-row{margin-top:6px; display:flex; gap:6px; flex-wrap:wrap}
    .ev-link{font-size:11.5px; color:#0369a1; text-decoration:none; background:#f0f9ff; border:1px solid #bae6fd; padding:2px 8px; border-radius:6px}
    .cmd-cell{display:flex; align-items:center; gap:10px; white-space:nowrap}
    .copy-btn{background:#0f172a; color:#fff; border:none; border-radius:7px; padding:6px 11px; font-size:12px; cursor:pointer; font-weight:600}
    .copy-btn:hover{background:#1e293b}
    .scale{display:flex; justify-content:space-between; font-size:11.5px; color:var(--muted); margin:0 0 8px 294px; font-variant-numeric:tabular-nums}
    .bar-row{display:grid; grid-template-columns:280px 1fr 165px; align-items:center; gap:14px; margin:11px 0; font-size:13px}
    .bar-lbl{white-space:nowrap; overflow:hidden; text-overflow:ellipsis; color:#1e293b}
    .bar-track{background:#e2e8f0; height:18px; border-radius:999px; overflow:hidden}
    .bar-fill{height:100%; border-radius:999px}
    .bar-val{text-align:right; font-variant-numeric:tabular-nums; font-weight:600}
    .muted{color:var(--muted); font-weight:400}
    .empty{padding:14px 16px; border-radius:10px; background:#f0fdfa; border:1px solid #99f6e4; color:#115e59; font-size:13.5px}
    @media (max-width:1060px){.grid-top{grid-template-columns:1fr}.donut-wrap{flex-direction:column; gap:20px}.scale{margin-left:0}}
    @media (max-width:760px){.kpis{grid-template-columns:repeat(2,1fr)}.bar-row{grid-template-columns:1fr}.cmd-cell{white-space:normal}}
  </style>
</head>
<body>
  <div class="wrap">
    <header class="hero">
      <div>
        <div class="hero-kicker">Guía Técnica SGD · Aseguramiento de Calidad</div>
        <h1>Dashboard QA — Plataforma CPAT</h1>
        <p>
          ${esc(nowStr)} · Rama <span class="mono">${esc(gitBranch)}</span> (<span class="mono">${esc(gitCommit)}</span>)
          · Duración acumulada <span class="mono">${(totalDurMs / 1000).toFixed(2)}s</span>
        </p>
      </div>
      <div class="hero-actions">
        <span class="pill ${isPass ? 'pass' : 'fail'}">${isPass ? 'PASS · LISTO PARA PR' : 'FAIL · ACCIÓN REQUERIDA'}</span>
        ${fullBatchCmd ? `<button class="btn" onclick="copyCmd(this)" data-cmd="${esc(fullBatchCmd)}">Copiar lote de fallos</button>` : ''}
        <a class="btn" href="index.html">Abrir Trace Viewer Playwright</a>
      </div>
    </header>

    <section class="grid-top">
      <div class="kpis">
        <div class="kpi ok"><div class="lbl">Aprobación</div><div class="val">${pct}%</div></div>
        <div class="kpi ok"><div class="lbl">Passed</div><div class="val">${passed}</div></div>
        <div class="kpi ${failed ? 'bad' : ''}"><div class="lbl">Failed</div><div class="val">${failed}</div></div>
        <div class="kpi ${flaky ? 'warn' : ''}"><div class="lbl">Flaky</div><div class="val">${flaky}</div></div>
        <div class="kpi"><div class="lbl">Skipped</div><div class="val">${skipped}</div></div>
        <div class="kpi"><div class="lbl">Total</div><div class="val">${total}</div></div>
      </div>

      <div class="card">
        <div class="card-head"><h2>Distribución de resultados</h2></div>
        <div class="donut-wrap">
          <svg class="donut-svg" viewBox="0 0 190 190" aria-label="Gráfico de resultados">
            <circle cx="95" cy="95" r="${r}" fill="none" stroke="#e2e8f0" stroke-width="22"/>
            <circle cx="95" cy="95" r="${r}" fill="none" stroke="#0d9488" stroke-width="22"
              stroke-dasharray="${pLen} ${circ}" transform="rotate(-90 95 95)"/>
            <circle cx="95" cy="95" r="${r}" fill="none" stroke="#dc2626" stroke-width="22"
              stroke-dasharray="${fLen} ${circ}" stroke-dashoffset="${-pLen}" transform="rotate(-90 95 95)"/>
            <circle cx="95" cy="95" r="${r}" fill="none" stroke="#d97706" stroke-width="22"
              stroke-dasharray="${kLen} ${circ}" stroke-dashoffset="${-(pLen + fLen)}" transform="rotate(-90 95 95)"/>
            <circle cx="95" cy="95" r="${r}" fill="none" stroke="#94a3b8" stroke-width="22"
              stroke-dasharray="${sLen} ${circ}" stroke-dashoffset="${-(pLen + fLen + kLen)}" transform="rotate(-90 95 95)"/>
            <text x="95" y="90" text-anchor="middle" font-size="30" font-weight="800" fill="#0f172a">${pct}%</text>
            <text x="95" y="114" text-anchor="middle" font-size="11.5" font-weight="600" letter-spacing="1.2" fill="#64748b">APROBADO</text>
          </svg>
          <div class="legend">
            <div class="legend-item"><span><i class="dot" style="background:#0d9488"></i>Passed</span><b>${passed}</b></div>
            <div class="legend-item"><span><i class="dot" style="background:#dc2626"></i>Failed</span><b>${failed}</b></div>
            <div class="legend-item"><span><i class="dot" style="background:#d97706"></i>Flaky</span><b>${flaky}</b></div>
            <div class="legend-item"><span><i class="dot" style="background:#94a3b8"></i>Skipped</span><b>${skipped}</b></div>
          </div>
        </div>
      </div>
    </section>

    <section class="card">
      <div class="card-head">
        <h2>Acción requerida (fallos / flaky)</h2>
        ${failRows ? `<div class="toolbar">
          <input id="q" class="search" type="search" placeholder="Filtrar por archivo, endpoint o error..." oninput="applyFilters()">
          <button class="flt active" data-f="all" onclick="setFilter(this)">Todos (${failItems.length})</button>
          <button class="flt" data-f="unexpected" onclick="setFilter(this)">Failed (${failed})</button>
          <button class="flt" data-f="flaky" onclick="setFilter(this)">Flaky (${flaky})</button>
        </div>` : ''}
      </div>
      ${failRows
        ? `<table id="failTable"><thead><tr><th>Estado / Tipo</th><th>Archivo</th><th>Test y diagnóstico</th><th>Detalle (clic para expandir)</th><th>Reproducir</th></tr></thead><tbody>${failRows}</tbody></table>`
        : '<div class="empty">Sin errores ni inestabilidades en la última corrida. Listo para revisión de PR.</div>'}
    </section>

    <section class="card">
      <div class="card-head"><h2>Duración por archivo de prueba</h2></div>
      <div class="scale"><span>0s</span><span>~${((maxDur / 2) / 1000).toFixed(2)}s</span><span>máx ${(maxDur / 1000).toFixed(2)}s</span></div>
      ${bars || '<p class="muted">Sin datos de duración.</p>'}
    </section>
  </div>
  <script>
    let activeFilter = 'all';
    function setFilter(btn){
      document.querySelectorAll('.flt').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeFilter = btn.dataset.f;
      applyFilters();
    }
    function applyFilters(){
      const q = (document.getElementById('q')?.value || '').trim().toLowerCase();
      document.querySelectorAll('#failTable tbody tr').forEach(tr => {
        const okStatus = activeFilter === 'all' || tr.dataset.status === activeFilter;
        const okText = !q || (tr.dataset.search || '').includes(q);
        tr.style.display = (okStatus && okText) ? '' : 'none';
      });
    }
    function copyCmd(btn){
      navigator.clipboard?.writeText(btn.dataset.cmd || '');
      const prev = btn.textContent;
      btn.textContent = 'Copiado';
      setTimeout(() => btn.textContent = prev, 1200);
    }
  </script>
</body>
</html>`;

const out = path.join(__dirname, '..', 'playwright-report', 'dashboard-dev.html');
fs.writeFileSync(out, html, 'utf8');
console.log('Dashboard PRO generado:', out);