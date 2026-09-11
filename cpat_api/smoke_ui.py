"""Panel cert para desarrolladores y líder técnico: flujos vivos + mapa del ambiente."""

from __future__ import annotations

import html
from collections import defaultdict

from cpat_api.smoke_catalog import TUTORIAL_STEPS

KUBECTL_TOKEN = (
    "kubectl -n cpat-cert exec deploy/cpat-smoke -- "
    "/opt/pysetup/.venv/bin/python -c "
    "\"from cpat_api.smoke import mint_access_token; print(mint_access_token('44444444'))\""
)

CSS = """
:root {
  --ink: #1a1a1a;
  --muted: #555;
  --line: #d8d6d0;
  --paper: #fff;
  --bg: #f4f4f1;
  --navy: #16324f;
  --ok: #0d6b3a;
  --fail: #a32020;
  --warn: #8a5a00;
  --drop: #7a3b3b;
  --radius: 8px;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  font-family: ui-sans-serif, system-ui, sans-serif;
  margin: 0; background: var(--bg); color: var(--ink); line-height: 1.45;
}
a { color: #0b4f8a; }
button {
  background: var(--ink); color: #fff; border: 0; padding: .55rem 1rem;
  cursor: pointer; border-radius: var(--radius); font: inherit; height: 2.35rem;
}
button:disabled { opacity: .5; cursor: wait; }
button.ghost { background: #e8e6e0; color: var(--ink); }
.btn-row { display: flex; flex-wrap: wrap; align-items: center; gap: .75rem; }
.top {
  position: sticky; top: 0; z-index: 20;
  background: rgba(244,244,241,.96);
  border-bottom: 1px solid var(--line);
  backdrop-filter: blur(8px);
}
.top-inner {
  max-width: 1120px; margin: 0 auto; padding: .7rem 1.25rem;
  display: flex; flex-wrap: wrap; gap: .65rem 1rem;
  align-items: center; justify-content: space-between;
}
.brand { font-weight: 650; font-size: .95rem; }
.nav { display: flex; flex-wrap: wrap; gap: .35rem; }
.nav a {
  text-decoration: none; color: var(--muted);
  padding: .35rem .65rem; border-radius: 6px; font-size: .86rem;
}
.nav a:hover, .nav a[aria-current="location"] { color: var(--ink); background: #e8e6e0; }
.pill {
  font-size: .82rem; font-weight: 650; padding: .25rem .65rem;
  border-radius: 999px; background: #e8e6e0; color: var(--muted);
}
.pill.ok { background: #e3f3ea; color: var(--ok); }
.pill.warn { background: #f8eedc; color: var(--warn); }
.pill.fail { background: #f8e4e4; color: var(--fail); }
main { max-width: 1120px; margin: 0 auto; padding: 1.5rem 1.25rem 4rem; }
h1 { font-size: 1.55rem; font-weight: 650; margin: 0 0 .35rem; }
h2 { font-size: 1.2rem; margin: 0 0 .5rem; }
h3 { font-size: 1rem; margin: 0 0 .45rem; }
.sub { color: var(--muted); margin: 0 0 1.1rem; max-width: 78ch; }
section { margin: 2.25rem 0 0; scroll-margin-top: 4.2rem; }
.lead, .codes, .stack-card, .card, .probe {
  background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius);
}
.lead, .codes { padding: 1rem 1.1rem; margin: 0 0 1.25rem; }
.lead summary { cursor: pointer; font-weight: 600; }
.lead p { margin: .6rem 0 0; color: var(--muted); }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.stack-card { padding: 1rem; min-width: 0; }
.stack-card.now { border-color: var(--navy); box-shadow: inset 3px 0 0 var(--navy); }
.stack-card header {
  display: flex; justify-content: space-between; align-items: baseline;
  margin-bottom: .75rem; gap: .5rem;
}
.kicker {
  font-size: .72rem; letter-spacing: .04em; text-transform: uppercase;
  color: var(--muted); font-weight: 650;
}
.flow { display: flex; flex-direction: column; }
.node {
  border: 1px solid var(--line); border-radius: 6px; padding: .45rem .65rem;
  background: #fafaf8; font-size: .86rem;
}
.node strong { display: block; font-size: .88rem; }
.node span { color: var(--muted); font-size: .8rem; }
.node.drop { background: #f6ecec; border-color: #e3c8c8; color: var(--drop); text-decoration: line-through; }
.node.keep { background: #eef5f0; }
.node.new { background: #eaf1f8; border-color: #b7c9dc; }
.node.alb { background: var(--navy); color: #fff; border-color: var(--navy); }
.node.alb span { color: #d5e4f3; }
.node.is-ok { box-shadow: inset 3px 0 0 var(--ok); }
.node.is-fail { box-shadow: inset 3px 0 0 var(--fail); }
.vbar { width: 2px; height: 12px; background: var(--line); margin: 0 auto; }
.split { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: .5rem; margin-top: .15rem; }
.order {
  font-size: .7rem; font-weight: 700; letter-spacing: .04em;
  text-transform: uppercase; color: var(--navy); margin: 0 0 .25rem;
}
.ms-grid { display: grid; grid-template-columns: 1fr 1fr; gap: .35rem; margin-top: .35rem; }
.caption, .note { color: var(--muted); font-size: .82rem; margin: .75rem 0 0; }
.legend { display: flex; flex-wrap: wrap; gap: .6rem 1rem; font-size: .8rem; color: var(--muted); margin: 0 0 1rem; }
.swatch { display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .3rem; vertical-align: -1px; }
.cmp-wrap { overflow-x: auto; margin-top: 1.25rem; }
.cmp {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  background: var(--paper);
  font-size: .88rem;
}
.cmp th, .cmp td { text-align: left; padding: .65rem .75rem; vertical-align: top; }
.cmp th {
  position: static;
  font-size: .75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: .03em;
  color: var(--ink);
  -webkit-text-fill-color: var(--ink);
  background: #e4e2dc;
  border-bottom: 2px solid var(--navy);
  white-space: nowrap;
}
.cmp td { border-bottom: 1px solid var(--line); color: var(--ink); }
.cmp td:first-child { font-weight: 600; }
.cmp td.drop { color: var(--drop); }
.cmp td.now { color: var(--navy); font-weight: 600; }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.card { padding: 1rem 1.05rem 1.05rem; }
.card p, .card li { font-size: .9rem; }
.card ul { margin: .4rem 0 0; padding-left: 1.15rem; }
.card .pair { display: grid; grid-template-columns: 1fr 1fr; gap: .5rem; margin-top: .55rem; }
.was, .is { border-radius: 6px; padding: .5rem .6rem; font-size: .82rem; }
.was { background: #f6ecec; color: var(--drop); }
.is { background: #eaf1f8; color: var(--navy); }
.tree {
  background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 1rem 1.1rem; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: .8rem; line-height: 1.55; overflow-x: auto; white-space: pre;
}
.steps { display: grid; grid-template-columns: repeat(5, 1fr); gap: .5rem; }
.step { background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); padding: .7rem; }
.step b { display: block; font-size: .72rem; color: var(--navy); margin-bottom: .25rem; }
.step p { margin: 0; font-size: .82rem; color: var(--muted); }
.codes table { width: 100%; border-collapse: collapse; font-size: .86rem; }
.codes td { padding: .35rem .4rem; vertical-align: top; border-bottom: 1px solid var(--line); }
.codes td:first-child { font-weight: 700; width: 4rem; }
.filters { display: flex; flex-wrap: wrap; gap: .4rem; margin: 0 0 1rem; }
.probe { margin: 0 0 .45rem; padding: 0; overflow: hidden; }
.probe[hidden] { display: none; }
.probe summary {
  display: grid; grid-template-columns: 4.4rem 1fr auto auto;
  gap: .5rem; align-items: center; cursor: pointer; padding: .55rem .75rem;
  list-style: none;
}
.probe summary::-webkit-details-marker { display: none; }
.mark { font-weight: 700; font-size: .78rem; }
.mark.ok { color: var(--ok); }
.mark.warn { color: var(--warn); }
.mark.fail { color: var(--fail); }
.st { font-variant-numeric: tabular-nums; color: var(--muted); font-size: .82rem; }
.probe .body { padding: 0 1rem 1rem; border-top: 1px solid var(--line); }
.probe .body p { margin: .7rem 0 .35rem; font-size: .88rem; }
.probe pre {
  background: #1a1a1a; color: #f4f4f1; padding: .7rem .8rem; border-radius: 6px;
  overflow-x: auto; font-size: .78rem; line-height: 1.45; white-space: pre-wrap;
}
.ghead {
  font-size: .75rem; font-weight: 700; letter-spacing: .04em; text-transform: uppercase;
  color: var(--muted); margin: 1.1rem 0 .4rem;
}
.meter { height: 8px; background: #e8e6e0; border-radius: 99px; overflow: hidden; margin: .4rem 0 1rem; max-width: 22rem; }
.meter i { display: block; height: 100%; background: var(--ok); }
.meter.fail i { background: var(--fail); }
.session, .guide-step, .recipe {
  background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius);
}
.session { padding: 1rem 1.1rem; margin: 0 0 1rem; }
.session.ok { box-shadow: inset 3px 0 0 var(--ok); }
.session.warn { box-shadow: inset 3px 0 0 var(--warn); }
.session.fail { box-shadow: inset 3px 0 0 var(--fail); }
.session h3 { margin: 0 0 .35rem; }
.session p { margin: .35rem 0 0; color: var(--muted); font-size: .9rem; }
.session .facts { display: flex; flex-wrap: wrap; gap: .45rem .7rem; margin-top: .7rem; font-size: .86rem; }
.session .facts span { background: #f0eee8; padding: .2rem .55rem; border-radius: 6px; }
.guide-list { display: flex; flex-direction: column; gap: .65rem; margin: 0 0 1.25rem; }
.guide-step {
  display: grid; grid-template-columns: 2.2rem 1fr auto; gap: .75rem 1rem;
  align-items: start; padding: .85rem 1rem;
}
.guide-step .num {
  width: 2.2rem; height: 2.2rem; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; background: #e8e6e0; color: var(--navy);
}
.guide-step.ok .num { background: #e3f3ea; color: var(--ok); }
.guide-step.warn .num { background: #f8eedc; color: var(--warn); }
.guide-step.fail .num { background: #f8e4e4; color: var(--fail); }
.guide-step h3 { margin: 0 0 .25rem; font-size: .98rem; }
.guide-step p { margin: 0; color: var(--muted); font-size: .86rem; }
.guide-step .actions { display: flex; flex-direction: column; gap: .35rem; align-items: flex-end; }
.guide-step a.ghost {
  display: inline-flex; align-items: center; height: 2.1rem;
  padding: 0 .75rem; background: #e8e6e0; color: var(--ink);
  text-decoration: none; border-radius: var(--radius); font-size: .86rem;
}
.recipe { padding: 1rem 1.1rem; margin: 0 0 1.25rem; }
.recipe h3 { margin: 0 0 .4rem; }
.recipe p { margin: 0 0 .55rem; color: var(--muted); font-size: .88rem; }
@media (max-width: 860px) {
  .grid-2, .cards, .split, .steps, .card .pair, .probe summary { grid-template-columns: 1fr; }
  .guide-step { grid-template-columns: 2.2rem 1fr; }
  .guide-step .actions { grid-column: 1 / -1; align-items: stretch; }
}
"""


def _esc(value) -> str:
    return html.escape("" if value is None else str(value))


def _node_cls(result: dict | None, *needles: str) -> str:
    if not result:
        return ""
    matched = [
        row
        for row in result["rows"]
        if any(n in (row.get("group") or row.get("name") or "").lower() for n in needles)
        or any(n in (row.get("id") or "").lower() for n in needles)
    ]
    if not matched:
        return ""
    if any(not r.get("ok") for r in matched):
        return " is-fail"
    return " is-ok"


def _mark(row: dict) -> tuple[str, str]:
    if not row.get("ok"):
        return "fail", "FALLO"
    if row.get("warn"):
        return "warn", "AVISO"
    return "ok", "OK"


def _probes_html(result: dict) -> str:
    groups: dict[str, list] = defaultdict(list)
    for row in result["rows"]:
        groups[row.get("group") or "Otros"].append(row)
    chunks = []
    for group, rows in groups.items():
        chunks.append(f'<div class="ghead">{_esc(group)}</div>')
        for row in rows:
            klass, label = _mark(row)
            pid = row.get("id") or row.get("name") or ""
            status = row.get("status")
            status_txt = "" if status in (None, "") else str(status)
            curl = row.get("curl") or ""
            body = row.get("body") or row.get("detail") or ""
            headers = row.get("resp_headers") or {}
            hdr_txt = "\n".join(f"{k}: {v}" for k, v in headers.items()) or "(sin headers destacados)"
            pub = "sí" if row.get("public") else "no"
            chunks.append(
                f'<details class="probe" data-state="{klass}" id="probe-{_esc(pid)}">'
                f"<summary><span class=\"mark {klass}\">{label}</span>"
                f"<span>{_esc(row.get('title') or row.get('name'))}</span>"
                f"<span class=\"st\">{_esc(status_txt)}</span>"
                f"<span class=\"st\">{_esc(row.get('verdict') or '')}</span></summary>"
                f'<div class="body">'
                f"<p><strong>Flujo.</strong> {_esc(row.get('flow') or '')}</p>"
                f"<p><strong>Auth.</strong> {_esc(row.get('auth') or '—')}</p>"
                f"<p><strong>Pública.</strong> {pub}. <strong>¿Se bypasea?</strong> {_esc(row.get('bypass') or '')}</p>"
                f"<p><strong>Qué se espera.</strong> {_esc(row.get('why') or '')}</p>"
                f"<p><strong>Qué salió.</strong> {_esc(row.get('verdict') or row.get('detail'))}"
                f" · {_esc(row.get('method'))} {_esc(row.get('url') or row.get('path') or '')}"
                f" · {_esc(row.get('content_type'))}</p>"
                f"<p><strong>Curl</strong> "
                f'<button type="button" class="ghost" data-copy="{_esc(curl)}">Copiar</button> '
                f'<a href="/_smoke?check={_esc(pid)}">Repetir</a> · '
                f'<a href="/_smoke/probe/{_esc(pid)}.json">Log JSON</a></p>'
                f"<pre>{_esc(curl)}</pre>"
                f"<p><strong>Headers de respuesta</strong></p><pre>{_esc(hdr_txt)}</pre>"
                f"<p><strong>Cuerpo</strong></p><pre>{_esc(body)}</pre>"
                f"</div></details>"
            )
    return "".join(chunks)


def _tutorial_html(result: dict | None) -> str:
    rows = {r.get("id"): r for r in (result or {}).get("rows") or []}
    session = (result or {}).get("session") or {}
    if session.get("whoami_ok"):
        sess_cls = "ok"
    elif session.get("minted") is False or (session and not session.get("secret_present")):
        sess_cls = "fail"
    elif session.get("whoami_status"):
        sess_cls = "fail"
    else:
        sess_cls = "warn"
    verdict = session.get("verdict") or (
        "Todavía no se firmó la sesión de prueba. Pulsa «Crear sesión de prueba» o «Hacer la guía»."
    )
    facts = ""
    if session:
        facts = (
            "<div class=\"facts\">"
            f"<span>RUT {_esc(session.get('rut') or '44444444')}</span>"
            f"<span>perfil {_esc(session.get('perfil') or '1')}</span>"
            f"<span>institución {_esc(session.get('oae') or '—')}</span>"
            f"<span>JWT {('firmado' if session.get('minted') else 'sin firmar')}</span>"
            "<span>no se imprime</span>"
            "</div>"
        )
    steps = []
    for step in TUTORIAL_STEPS:
        row = rows.get(step["id"])
        if row:
            klass, label = _mark(row)
            status = "" if row.get("status") in (None, "") else str(row.get("status"))
            extra = f"{label} {status}".strip()
        else:
            klass, extra = "", "sin correr"
        pid = step["id"]
        steps.append(
            f'<article class="guide-step {klass}">'
            f'<div class="num">{step["n"]}</div>'
            f"<div><h3>{_esc(step['title'])}</h3>"
            f"<p>{_esc(step['do'])}</p>"
            f"<p><strong>Listo si.</strong> {_esc(step['ok'])}</p>"
            f"<p>{_esc(extra)}"
            + (f" · {_esc(row.get('verdict'))}" if row and row.get("verdict") else "")
            + "</p></div>"
            f'<div class="actions">'
            f'<a class="ghost" href="/_smoke?check={_esc(pid)}">Probar este paso</a>'
            f'<a href="/_smoke/probe/{_esc(pid)}.json">Log JSON</a>'
            f"</div></article>"
        )
    curl_public = (
        "TOKEN=$(kubectl -n cpat-cert exec deploy/cpat-smoke -- "
        "/opt/pysetup/.venv/bin/python -c "
        "\"from cpat_api.smoke import mint_access_token; print(mint_access_token('44444444'))\")\n"
        "curl -sS -H \"Authorization: Bearer $TOKEN\" "
        "-H \"rut: 44444444\" -H \"oae: 1\" -H \"perfil: 1\" "
        "https://cpat.cert.digital.gob.cl/usuarios/44444444"
    )
    return (
        f'<div class="session {sess_cls}">'
        "<h3>Sesión de prueba</h3>"
        f"<p>{_esc(verdict)}</p>"
        f"{facts}"
        "<p>No uses <code>POST /auth/local</code> en cert (es 404). "
        "Esta guía firma el token en el pod smoke, igual que el login real, sin ClaveÚnica.</p>"
        '<div class="btn-row" style="margin-top:.75rem">'
        '<form method="get" action="/_smoke"><input type="hidden" name="sesion" value="1">'
        '<button type="submit">Crear sesión de prueba</button></form>'
        '<form method="get" action="/_smoke"><input type="hidden" name="guia" value="1">'
        '<button type="submit" class="ghost">Hacer los 8 pasos</button></form>'
        '<a href="/_smoke/sesion.json">Estado JSON</a>'
        "</div></div>"
        f'<div class="guide-list">{"".join(steps)}</div>'
        '<details class="recipe lead"><summary>¿Quieres el JWT en tu terminal?</summary>'
        "<p>Solo en kubectl, nunca en el navegador. Caduca en 15 minutos. "
        "Sirve para pegar el API a mano. No lo pegues en chats ni en tickets.</p>"
        f"<pre>{_esc(KUBECTL_TOKEN)}</pre>"
        f'<p><button type="button" class="ghost" data-copy="{_esc(KUBECTL_TOKEN)}">Copiar comando</button></p>'
        "<p>Después:</p>"
        f"<pre>{_esc(curl_public)}</pre>"
        "</details>"
        '<div class="recipe">'
        "<h3>Probar la app con ClaveÚnica</h3>"
        "<p>La guía de arriba no entra al Vue. Para recorrer pantallas como usuario: "
        "abre la app, entra con el RUT de prueba <code>44444444</code>, "
        "vuelve a <code>/callback/claveunica</code> y el SPA canjea el code. "
        "Eso es el único login real. Esta página no lo sustituye.</p>"
        '<p><a href="https://cpat.cert.digital.gob.cl/">Abrir la app</a></p>'
        "</div>"
    )


def render_page(result: dict | None, running: bool, focus: str = "#guia") -> bytes:
    passed = (result or {}).get("passed") or 0
    warned = (result or {}).get("warned") or 0
    failed = (result or {}).get("failed") or 0
    if not result:
        tone = "neutral"
        summary = "sin datos"
        when = "todavía no hay una corrida"
        pct = 0
        table = "<p>Pulsa Correr ahora. El pod ejecuta los flujos contra cpat-api, frontend, Redis y S3.</p>"
    else:
        if failed:
            tone = "fail"
        elif warned:
            tone = "warn"
        else:
            tone = "ok"
        summary = f"{passed} ok · {warned} avisos · {failed} fallos · {result['elapsed_s']}s"
        when = result["when"]
        total = max(passed + warned + failed, 1)
        pct = int(100 * passed / total)
        table = _probes_html(result)

    guide = _tutorial_html(result)
    wait = (
        "<p>Ejecutando la guía… la página se recarga sola en unos segundos.</p>"
        if running
        else ""
    )
    dest = focus if (focus or "").startswith("#") else "#guia"
    refresh = f'<meta http-equiv="refresh" content="4;url=/_smoke{dest}">' if running else ""
    api_cls = _node_cls(result, "administr", "auth", "salud", "transacc", "caract")
    front_cls = _node_cls(result, "spa")
    redis_cls = _node_cls(result, "redis")
    s3_cls = _node_cls(result, "s3")
    meter_cls = "meter fail" if failed else "meter"
    disabled = "disabled" if running else ""

    page = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {refresh}
  <title>CPAT cert · guía del ambiente</title>
  <style>{CSS}</style>
</head>
<body>
  <div class="top">
    <div class="top-inner">
      <div class="brand">CPAT cert · guía para desarrollo</div>
      <nav class="nav" aria-label="Secciones">
        <a href="#guia">Guía</a>
        <a href="#contrato">Flujos vivos</a>
        <a href="#arquitectura">Arquitectura</a>
        <a href="#refactor">Qué se unificó</a>
        <a href="#trafico">Cómo pegarle</a>
      </nav>
      <span class="pill {tone}">{html.escape(summary)}</span>
    </div>
  </div>
  <main>
    <h1>Cert, tal como corre hoy</h1>
    <p class="sub">
      Empieza por la guía: crea una sesión de prueba y recorre ocho llamadas reales.
      No hace falta entrar a ClaveÚnica para esta página. El JWT se firma en el pod
      y no se muestra (el panel es público).
    </p>
    <div class="btn-row">
      <form method="get" action="/_smoke">
        <input type="hidden" name="guia" value="1">
        <button type="submit" {disabled}>Hacer la guía</button>
      </form>
      <form method="get" action="/_smoke">
        <input type="hidden" name="sesion" value="1">
        <button type="submit" class="ghost" {disabled}>Crear sesión de prueba</button>
      </form>
      <form method="get" action="/_smoke">
        <input type="hidden" name="run" value="1">
        <button type="submit" class="ghost" {disabled}>Correr todo</button>
      </form>
      <a href="https://cpat.cert.digital.gob.cl/">Ir a la app</a>
      <a href="/_smoke.json">JSON de la corrida</a>
      <span class="note" style="margin:0">Última corrida: {html.escape(when)}</span>
    </div>
    {wait}
    <div class="{meter_cls}" aria-hidden="true"><i style="width:{pct}%"></i></div>

    <section id="guia">
      <h2>Cómo probarlo</h2>
      <p class="sub">
        Ocho pasos. El 3 genera el token de prueba. Un 200 en esos pasos
        sí significa que el flujo se puede ejercer, no solo que el candado existe.
      </p>
      {guide}
    </section>

    <section id="contrato">
      <h2>Flujos vivos</h2>
      <p class="sub">
        Hay dos capas. <strong>Puerta</strong> (401/400/422) solo dice que el decorador existe:
        no prueba el negocio. <strong>Sesión</strong> firma un JWT con el mismo secret del API
        (RUT de prueba 44444444, perfil admin) y pega las mismas llamadas que el SPA:
        ahí un 200 con JSON sí confirma que el flujo opera. El token no se imprime.
        Cada fila se abre: auth, si es pública, si se bypasea, curl, headers y cuerpo.
        Individual: <code>/_smoke?check=ses-whoami</code> o <code>/_smoke/probe/ses-whoami.json</code>.
      </p>
      <div class="codes">
        <table>
          <tr><td>200</td><td>Salud, Swagger o SPA. En una ruta de negocio sin JWT suele ser un problema.</td></tr>
          <tr><td>400</td><td>Body inválido. Login exige code y state. Refresh exige token.</td></tr>
          <tr><td>401</td><td>Falta JWT. flask-jwt_extended. El cuerpo suele decir Missing Authorization Header.</td></tr>
          <tr><td>403</td><td>Verify / refresh inválido / check_permission.</td></tr>
          <tr><td>404</td><td>/auth/local apagado en cert, o path que no existe (GET /contenidos no existe).</td></tr>
          <tr><td>405</td><td>Verbo incorrecto. /integracion/tramites y /superset son POST.</td></tr>
          <tr><td>422</td><td>webargs: faltan headers rut, oae, perfil (auditoría, caracterización).</td></tr>
          <tr><td>500</td><td>Fallo real, o el errorhandler del módulo convirtió un 401. Se marca aviso si el cuerpo habla de auth.</td></tr>
        </table>
      </div>
      <div class="filters">
        <button type="button" class="ghost" data-filter="all">Todos</button>
        <button type="button" class="ghost" data-filter="fail">Fallos</button>
        <button type="button" class="ghost" data-filter="warn">Avisos</button>
        <button type="button" class="ghost" data-filter="ok">Ok</button>
      </div>
      {table}
    </section>

    <section id="arquitectura">
      <h2>Arquitectura de esta versión</h2>
      <p class="sub">
        Devel y prod siguen el borde histórico: CDN, API Gateway, Lambdas de auth y un
        balanceador por microservicio, con el front en un bucket. Cert es otra topología:
        el mismo producto, empaquetado para operarlo y desarrollarlo sobre un solo host.
      </p>
      <p class="legend">
        <span><i class="swatch" style="background:#f6ecec;border:1px solid #e3c8c8"></i>Ya no está en cert</span>
        <span><i class="swatch" style="background:#eef5f0;border:1px solid #c5d9cc"></i>Se mantiene el concepto</span>
        <span><i class="swatch" style="background:#eaf1f8;border:1px solid #b7c9dc"></i>Así corre cert</span>
      </p>
      <div class="grid-2">
        <article class="stack-card">
          <header>
            <div>
              <div class="kicker">Devel / prod</div>
              <h3>Referencia histórica</h3>
            </div>
          </header>
          <div class="flow">
            <div class="node">Internet · usuario</div>
            <div class="vbar"></div>
            <div class="node drop"><strong>CDN + API Gateway</strong><span>Lambdas de login / refresh / authorizer</span></div>
            <div class="vbar"></div>
            <div class="node drop"><strong>6 balanceadores internos</strong><span>uno por módulo</span></div>
            <div class="vbar"></div>
            <div class="node keep"><strong>6 procesos Flask :8443</strong></div>
            <div class="ms-grid">
              <div class="node">administracion</div>
              <div class="node">auditoria</div>
              <div class="node">caracterizacion</div>
              <div class="node">contenidos</div>
              <div class="node">reportes</div>
              <div class="node">transacciones</div>
            </div>
            <div class="vbar"></div>
            <div class="node drop"><strong>Front estático en bucket</strong><span>sync a mano</span></div>
            <div class="vbar"></div>
            <div class="node keep"><strong>Aurora · Redis · varios buckets</strong></div>
          </div>
        </article>
        <article class="stack-card now">
          <header>
            <div>
              <div class="kicker">Cert · esta versión</div>
              <h3>eks-cpat-cert-2026 · ns cpat-cert</h3>
            </div>
          </header>
          <div class="flow">
            <div class="node">Internet · usuario</div>
            <div class="vbar"></div>
            <div class="node new"><strong>Route 53</strong><span>cpat.cert.digital.gob.cl</span></div>
            <div class="vbar"></div>
            <div class="node alb"><strong>ALB · TLS ACM</strong><span>IngressClass cpat-cert-external · group cpat-cert</span></div>
            <div class="split">
              <div>
                <div class="order">order 15</div>
                <div class="node new"><strong>/_smoke</strong><span>este panel</span></div>
              </div>
              <div>
                <div class="order">order 20</div>
                <div class="node new{api_cls}"><strong>paths de API</strong><span>cpat-api :8000</span></div>
              </div>
              <div>
                <div class="order">order 100</div>
                <div class="node new{front_cls}"><strong>/</strong><span>frontend nginx · callback</span></div>
              </div>
            </div>
            <div class="vbar"></div>
            <div class="node new{api_cls}"><strong>cpat_api · un Flask</strong><span>modules/ del negocio + auth.py · misma imagen que workers</span></div>
            <div class="vbar"></div>
            <div class="split">
              <div class="node keep"><strong>RDS Postgres 15</strong><span>schema cpat.*</span></div>
              <div class="node keep{redis_cls}"><strong>Redis</strong><span>4 colas RQ</span></div>
              <div class="node new{s3_cls}"><strong>bucket-cpat-cert</strong><span>prefijos, no 6 buckets</span></div>
            </div>
          </div>
          <p class="caption">El borde de color sigue el resultado de la última corrida.</p>
        </article>
      </div>
      <h3 style="margin-top:1.5rem">Qué pieza cambió</h3>
      <div class="cmp-wrap">
        <table class="cmp">
          <thead>
            <tr>
              <th scope="col">Pieza</th>
              <th scope="col">Devel / prod</th>
              <th scope="col">Cert (este ambiente)</th>
              <th scope="col">Por qué</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>Host</td><td>cpat.devel.digital.gob.cl · cpat.gob.cl</td><td class="now">cpat.cert.digital.gob.cl</td><td>Un origen. Sin subdominio de API.</td></tr>
            <tr><td>Borde</td><td class="drop">CDN → API Gateway → 6 NLB</td><td class="now">ALB + tres Ingress (15 / 20 / 100)</td><td>El path decide. /reports es API, no la página Vue.</td></tr>
            <tr><td>Auth</td><td class="drop">Lambdas en el borde</td><td class="now">POST /auth/login · /auth/refresh · /auth/verify</td><td>JWT Flask. El SPA canjea el code. /auth/local es 404.</td></tr>
            <tr><td>API</td><td>6 imágenes :8443</td><td class="now">cpat-api :8000</td><td>URLs internas http://cpat-api:8000. Mismos paths de negocio.</td></tr>
            <tr><td>Front</td><td class="drop">bucket + sync</td><td class="now">nginx en el clúster</td><td>/callback/claveunica es Vue. No la publiques en el Ingress del API.</td></tr>
            <tr><td>Workers</td><td>imagen por módulo</td><td class="now">4 releases, misma imagen</td><td>WORKER_MODULE + cola. Chart worker, sondas exec.</td></tr>
            <tr><td>DB</td><td>Aurora</td><td class="now">RDS 15 · cpat.*</td><td>No se reescribió el modelo. Perfiles 1/2/3/4/6/7.</td></tr>
            <tr><td>S3</td><td>varios buckets</td><td class="now">un bucket + prefijos</td><td>SA cpat-api → rol cpat-cert-api-s3. Env vacío no aplica default.</td></tr>
            <tr><td>TLS</td><td>HTTPS en cada MS</td><td class="now">TLS en el ALB, HTTP en el pod</td><td>FORCE_HTTPS=false o /health no queda Ready.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section id="refactor">
      <h2>Qué se unificó en el código</h2>
      <p class="sub">
        El negocio no se reescribió. Se juntó el empaquetado para que un desarrollador
        pegue los mismos paths que ya conoce, contra un solo proceso.
      </p>
      <div class="cards">
        <article class="card">
          <h3>Un proceso, seis módulos</h3>
          <p><code>cpat_api</code> registra los blueprints de administración, auditoría, caracterización, contenidos, reportes, transacciones y autenticación. Gunicorn :8000. Las variables <code>CARACTERIZACION_URL</code> y hermanas apuntan a <code>http://cpat-api:8000</code>.</p>
          <div class="pair"><div class="was">6 imágenes · :8443</div><div class="is">ECR cpat-cert-api · un tag para API, workers y smoke</div></div>
        </article>
        <article class="card">
          <h3>Auth en el mismo Flask</h3>
          <ul>
            <li><code>POST /auth/login</code> — {{code, state}} → JWT Flask + rut.</li>
            <li><code>POST /auth/refresh</code> — reemite con access vencido.</li>
            <li><code>POST /auth/verify</code> — headers Authorization, rut, oae, perfil.</li>
            <li><code>POST /auth/local</code> — 404 en cert.</li>
          </ul>
        </article>
        <article class="card">
          <h3>Headers que el front ya manda</h3>
          <p>Casi todo el negocio exige <code>Authorization: Bearer</code> y, encima, <code>rut</code>, <code>oae</code>, <code>perfil</code> (enteros). Auditoría y caracterización validan esos headers con webargs: sin ellos es 422, no 401.</p>
        </article>
        <article class="card">
          <h3>Workers</h3>
          <ul>
            <li>administracion → administracion_process</li>
            <li>auditoria → auditoria</li>
            <li>caracterizacion → rnt_integracion</li>
            <li>reporte → reportes</li>
          </ul>
          <p><code>python -m cpat_api.worker</code>. Tokens <code>__WORKER_*__</code> por sed.</p>
        </article>
      </div>
    </section>

    <section id="trafico">
      <h2>Cómo pegarle</h2>
      <p class="sub">Copia el curl de un flujo arriba. Contra el host público usa el mismo path; el ALB enruta. Contra el clúster: cpat-api:8000 y frontend.</p>
      <div class="tree">cpat.cert.digital.gob.cl
│
├── 15  /_smoke*                         este panel
├── 20  /health /ready /docs /auth/login|refresh|verify|local
│       /usuarios /instituciones /perfiles /periodos
│       /estado-periodo /estado-cumplimiento /grupos
│       /carga-masiva /tareas-programadas /envio_notificacion
│       /transacciones /auditoria /caracterizacion
│       /integracion /superset /contenidos /ayuda /reports
│       /proceso /token /oauth            → cpat-api:8000
└── 100 /                                → frontend
        /callback/claveunica  (SPA)
        /home /records /management /auth/error
</div>
      <h3 style="margin-top:1.25rem">Login</h3>
      <div class="steps">
        <div class="step"><b>1</b><p>SPA → ClaveÚnica con redirect_uri /callback/claveunica.</p></div>
        <div class="step"><b>2</b><p>La vuelta pinta Vue (order 100), no Flask.</p></div>
        <div class="step"><b>3</b><p>POST /auth/login {{code, state}}.</p></div>
        <div class="step"><b>4</b><p>El API canjea y emite JWT Flask.</p></div>
        <div class="step"><b>5</b><p>El SPA guarda token y rut; las llamadas llevan Bearer + rut/oae/perfil.</p></div>
      </div>
      <p class="note">JSON crudo de la última corrida: <a href="/_smoke.json">/_smoke.json</a>. Redis interno: redis:6379.</p>
    </section>
  </main>
  <script>
    (function () {{
      const links = document.querySelectorAll(".nav a");
      function mark() {{
        const id = (location.hash || "#guia").slice(1);
        links.forEach((a) => {{
          a.setAttribute("aria-current", a.getAttribute("href") === "#" + id ? "location" : "false");
        }});
      }}
      addEventListener("hashchange", mark);
      mark();
      document.querySelectorAll("[data-copy]").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          navigator.clipboard.writeText(btn.getAttribute("data-copy") || "");
          btn.textContent = "Copiado";
          setTimeout(() => {{ btn.textContent = "Copiar"; }}, 1200);
        }});
      }});
      document.querySelectorAll("[data-filter]").forEach((btn) => {{
        btn.addEventListener("click", () => {{
          const want = btn.getAttribute("data-filter");
          document.querySelectorAll(".probe").forEach((el) => {{
            el.hidden = want !== "all" && el.getAttribute("data-state") !== want;
          }});
        }});
      }});
    }})();
  </script>
</body>
</html>
"""
    return page.encode("utf-8")
