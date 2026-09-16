"""Panel cert para desarrolladores y líder técnico: flujos vivos + mapa del ambiente.

Cómo usarlo (pestañas, marcas, recuadro JSON): docs/smoke.md.
"""

from __future__ import annotations

import html
import json
from collections import defaultdict

from backend.smoke_catalog import TUTORIAL_STEPS, row_in_tab_scope, tab_for

KUBECTL_TOKEN = (
    "kubectl -n cpat-cert exec deploy/cpat-smoke -- "
    "/opt/pysetup/.venv/bin/python -c "
    "\"from backend.smoke import mint_access_token; print(mint_access_token('44444444'))\""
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
  background: var(--bg);
  border-bottom: 1px solid var(--line);
}
.top-inner {
  max-width: 1120px; margin: 0 auto; padding: .7rem 1.25rem .45rem;
  display: flex; flex-wrap: wrap; gap: .65rem 1rem;
  align-items: center; justify-content: space-between;
}
.ctx-bar {
  max-width: 1120px; margin: 0 auto; padding: 0 1.25rem .7rem;
  display: grid; grid-template-columns: minmax(12rem, 1.1fr) 8rem minmax(14rem, 1.2fr) minmax(12rem, 1fr) auto auto;
  gap: .45rem .55rem; align-items: end;
}
.ctx-bar label {
  display: flex; flex-direction: column; gap: .2rem;
  font-size: .72rem; font-weight: 650; color: var(--muted); letter-spacing: .02em;
}
.ctx-bar input {
  height: 2.35rem; border: 1px solid var(--line); border-radius: 6px;
  padding: 0 .55rem; font: inherit; background: var(--paper); color: var(--ink);
  min-width: 0;
}
#smoke-token.is-masked { -webkit-text-security: disc; }
.ctx-bar button { height: 2.35rem; white-space: nowrap; }
.combo { position: relative; min-width: 0; }
.combo .combo-q {
  width: 100%; height: 2.35rem; border: 1px solid var(--line); border-radius: 6px;
  padding: 0 .55rem; font: inherit; background: var(--paper); color: var(--ink);
}
.combo-menu {
  position: absolute; z-index: 40; left: 0; right: 0; top: calc(100% + 2px);
  max-height: 16rem; overflow: auto; background: var(--paper);
  border: 1px solid var(--line); border-radius: 6px;
  box-shadow: 0 8px 24px rgba(0,0,0,.08);
}
.combo-menu button {
  display: block; width: 100%; text-align: left; height: auto;
  background: transparent; color: var(--ink); border: 0; border-radius: 0;
  padding: .4rem .6rem; font: inherit; font-weight: 450; font-size: .86rem;
}
.combo-menu button:hover, .combo-menu button.is-on { background: #e8e6e0; }
.combo-menu .empty { padding: .5rem .6rem; color: var(--muted); font-size: .82rem; }
.probe-ctx {
  display: grid;
  grid-template-columns: minmax(6.5rem, .7fr) minmax(10rem, 1.2fr) minmax(9rem, 1fr) auto;
  gap: .45rem .65rem;
  align-items: end;
  align-content: start;
  margin: 0 0 .85rem; padding: .65rem .7rem; background: #fafaf8;
  border: 1px dashed var(--line); border-radius: 6px;
}
.probe-ctx .combo { min-width: 0; }
.probe-ctx label {
  display: flex; flex-direction: column; gap: .15rem;
  font-size: .72rem; font-weight: 650; color: var(--muted);
}
.probe-ctx.is-local { border-color: var(--navy); background: #f3f6fa; }
.probe-ctx-legend,
.probe-req,
.probe-auth,
.probe-body-wrap,
.probe-body-hint,
.probe-body-note { grid-column: 1 / -1; }
.probe-ctx-legend {
  margin: 0; font-size: .78rem; font-weight: 450; color: var(--muted); line-height: 1.4;
}
.probe-ctx .row-ctx-clear {
  height: 2.35rem; margin: 0; justify-self: start; align-self: end;
}
.probe-req {
  display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(8rem, 1fr);
  gap: .45rem .65rem; align-items: end;
}
.probe-req-line {
  margin: 0; padding: .5rem .6rem; background: #fff;
  border: 1px solid var(--line); border-radius: 6px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: .8rem; color: var(--ink); overflow-x: auto; white-space: nowrap;
}
.probe-ctx input.probe-hdr-rut,
.probe-ctx input.probe-query {
  height: 2.35rem; border: 1px solid var(--line); border-radius: 6px;
  padding: 0 .55rem; font: inherit; background: #fff; color: var(--ink); min-width: 0;
}
.probe-ctx label.probe-auth {
  flex-direction: row; align-items: center; gap: .45rem;
  font-size: .82rem; font-weight: 450; color: var(--ink);
}
.probe-ctx label.probe-auth input { width: 1rem; height: 1rem; }
.probe-body-wrap { min-width: 0; }
textarea.probe-body {
  display: block; width: 100%; min-height: 8rem; margin-top: .15rem;
  padding: .5rem .6rem; resize: vertical;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: .8rem; line-height: 1.4;
  border: 1px solid var(--line); border-radius: 6px; background: #fff; color: var(--ink);
}
.probe-body-hint {
  flex: 1 1 100%; margin: 0; font-size: .75rem; font-weight: 450; color: var(--muted);
}
.probe-body-note {
  flex: 1 1 100%; margin: 0; font-size: .8rem; color: var(--fail);
}
.ctx-help {
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 1.25rem .75rem;
  color: var(--muted);
  line-height: 1.45;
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
section { margin: 2.25rem 0 0; scroll-margin-top: 11rem; }
.lead, .codes, .stack-card, .card, .probe {
  background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius);
}
.lead, .codes { padding: 1rem 1.1rem; margin: 0 0 1.25rem; }
.lead summary { cursor: pointer; font-weight: 600; }
.lead p { margin: .6rem 0 0; color: var(--muted); }
.lead ol { margin: .55rem 0 0; padding-left: 1.25rem; color: var(--muted); }
.lead li { margin: .3rem 0; }
.lead table { width: 100%; border-collapse: collapse; font-size: .86rem; margin: .7rem 0 0; }
.lead td { padding: .35rem .4rem; vertical-align: top; border-bottom: 1px solid var(--line); }
.lead td:first-child { font-weight: 700; width: 5.5rem; white-space: nowrap; }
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
.probe { margin: 0 0 .45rem; padding: 0; overflow: hidden; scroll-margin-top: 11rem; }
.probe[hidden] { display: none; }
.probe summary {
  display: grid; grid-template-columns: 4.4rem minmax(0,1fr) 2.8rem minmax(6rem,1fr) auto;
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
.probe-run { height: 2.05rem; padding: 0 .7rem; font-size: .82rem; }
.tab-run { margin: 0 0 1rem; }
.fixbox {
  border-radius: 6px; padding: .65rem .75rem; margin: .7rem 0 0;
  background: #f0eee8;
}
.fixbox.fail { background: #f6ecec; }
.fixbox.warn { background: #f8eedc; }
.fixbox.ok { background: #eef5f0; }
.fixbox p { margin: .3rem 0 0; color: var(--ink); font-size: .88rem; }
.fixbox p:first-child { margin-top: 0; }
.probe pre {
  background: #1a1a1a; color: #f4f4f1; padding: .7rem .8rem; border-radius: 6px;
  overflow-x: auto; font-size: .78rem; line-height: 1.45; white-space: pre-wrap;
}
.ghead {
  font-size: .75rem; font-weight: 700; letter-spacing: .04em; text-transform: uppercase;
  color: var(--muted); margin: 1.1rem 0 .4rem;
}
.meter {
  display: flex; height: 10px; background: #e8e6e0; border-radius: 99px;
  overflow: hidden; margin: .45rem 0 .35rem; max-width: 40rem;
}
.meter i { display: block; height: 100%; flex: 0 0 auto; }
.meter i.seg-ok { background: var(--ok); }
.meter i.seg-warn { background: var(--warn); }
.meter i.seg-fail { background: var(--fail); }
.meter i.seg-pend { background: #e8e6e0; }
.meter-legend { font-size: .82rem; color: var(--muted); margin: 0 0 1rem; max-width: 78ch; }
.pill.run { background: #eaf1f8; color: var(--navy); }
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
.tabs {
  display: flex; flex-wrap: wrap; gap: .2rem;
  border-bottom: 1px solid var(--line); margin: 1.15rem 0 0;
}
.tabs a {
  text-decoration: none; color: var(--muted);
  padding: .55rem .9rem; border-radius: 8px 8px 0 0;
  font-size: .9rem; font-weight: 650;
}
.tabs a:hover { color: var(--ink); }
.tabs a[aria-selected="true"] {
  color: var(--ink); background: var(--paper);
  border: 1px solid var(--line); border-bottom-color: var(--paper);
  margin-bottom: -1px;
}
.panel { display: none; padding-top: 1.25rem; }
.panel.is-on { display: block; }
.panel > h2:first-child { margin-top: 0; }
@media (max-width: 860px) {
  .grid-2, .cards, .split, .steps, .card .pair, .probe summary { grid-template-columns: 1fr; }
  .ctx-bar { grid-template-columns: 1fr 1fr; }
  .ctx-bar label:first-child { grid-column: 1 / -1; }
  .guide-step .actions { grid-column: 1 / -1; align-items: stretch; }
  .probe-ctx, .probe-req { grid-template-columns: 1fr; }
  .probe-ctx .row-ctx-clear { justify-self: stretch; }
}
"""


def _esc(value) -> str:
    return html.escape("" if value is None else str(value))


def _tab_run_html(tab: str, disabled: str) -> str:
    notes = {
        "guia": "Se queda aquí. La barra cuenta solo la Guía. En estos ocho pasos el resultado bueno es 200.",
        "sesion": "Se queda aquí. La barra cuenta solo Sesión. GET /usuarios/{rut} con el JWT de prueba debe ser 200.",
        "puerta": "Se queda aquí. La barra cuenta solo Puerta. GET de listado: 200. Escritura sin Bearer: 401 es candado.",
        "negocio": "Se queda aquí. La barra cuenta solo Negocio. GET: 200. Escritura: 400 de schema (no de campo ausente).",
        "infra": "Se queda aquí. La barra cuenta solo Infra. Redis, workers y bucket; no llevan JWT.",
    }
    note = notes.get(tab, "Se queda aquí.")
    return (
        f'<div class="btn-row tab-run">'
        f'<form method="post" action="/_smoke/tab/{_esc(tab)}" data-run="tab" data-tab="{_esc(tab)}">'
        f'<button type="submit" {disabled}>Probar esta pestaña</button></form>'
        f'<span class="note" style="margin:0">{_esc(note)}</span>'
        f"</div>"
    )


def _howto_html() -> str:
    return (
        '<details class="lead" open>'
        "<summary>Cómo leer este panel</summary>"
        "<ol>"
        "<li><strong>Firmar token</strong> arriba. Queda 15 min en este navegador, no en la URL.</li>"
        "<li>Sigue la <strong>Guía</strong> (8 pasos). Un 200 ahí sí ejerce el flujo.</li>"
        "<li>Abre una fila: edita query, RUT, institución, perfil y si se envía Authorization. "
        "En POST/PUT/PATCH también el JSON. «Como arriba» vuelve a la barra.</li>"
        "<li>La barra de progreso nombra la pestaña que está corriendo (Puerta, Negocio, Guía…). "
        "No mezcla las otras.</li>"
        "</ol>"
        "<table>"
        "<tr><td>OK</td><td>El contrato de esa fila se cumplió.</td></tr>"
        "<tr><td>AVISO</td><td>Respondió, pero hay deuda (legado público, 404 de contenido, etc.).</td></tr>"
        "<tr><td>FALLO</td><td>Hay que corregir código, dato de cert, o el JSON de la fila.</td></tr>"
        "<tr><td>400</td><td>Con sesión, si nombra campos faltantes: completa el recuadro y Probar. "
        "Si es correo inválido o fechas al revés: resultado bueno, no escribe en cert.</td></tr>"
        "<tr><td>401</td><td>En Puerta, escritura sin Bearer es candado. En un GET de listado con token, falló el JWT.</td></tr>"
        "</table>"
        "<p>RNT, Superset y PATCH de proceso no envían JWT aunque el recuadro tenga body: encolar o mutar cert no es una prueba.</p>"
        "</details>"
    )


def _ctx_bar_html(result: dict | None) -> str:
    session = (result or {}).get("session") or {}
    rut = _esc(session.get("rut") or "44444444")
    oae = _esc(session.get("oae") or "578")
    perfil = _esc(session.get("perfil") or "1")
    return (
        '<form class="ctx-bar" id="smoke-ctx" autocomplete="off">'
        '<label>Token <input id="smoke-token" class="is-masked" name="token" type="text" '
        'autocomplete="off" autocapitalize="off" spellcheck="false" '
        'placeholder="Firmar token, o pega un JWT"></label>'
        f'<label>RUT <input id="smoke-rut" name="rut" value="{rut}" inputmode="numeric"></label>'
        '<label>Institución <div class="combo" data-combo="oae">'
        '<input id="smoke-oae-q" class="combo-q" type="search" placeholder="ID o nombre" '
        'autocomplete="off" spellcheck="false">'
        f'<input id="smoke-oae" name="oae" type="hidden" value="{oae}">'
        '<div class="combo-menu" hidden></div></div></label>'
        '<label>Perfil <div class="combo" data-combo="perfil">'
        '<input id="smoke-perfil-q" class="combo-q" type="search" placeholder="ID o nombre" '
        'autocomplete="off" spellcheck="false">'
        f'<input id="smoke-perfil" name="perfil" type="hidden" value="{perfil}">'
        '<div class="combo-menu" hidden></div></div></label>'
        '<button type="button" id="smoke-token-mint">Firmar token</button>'
        '<button type="button" class="ghost" id="smoke-token-toggle">Ver token</button>'
        "</form>"
        '<p class="ctx-help">Firmar deja el JWT en este campo (15 min, este navegador). '
        "Institución y perfil se buscan por ID o nombre. En cada fila puedes cambiar query, RUT, "
        "institución, perfil y si se envía Authorization; «Como arriba» vuelve a esta barra. "
        "En Puerta, un 401 de escritura con Authorization apagado es candado. "
        "En POST/PUT/PATCH el JSON se manda al pulsar Probar. "
        "Guía escrita: el contrato también está en el repo (<code>docs/smoke.md</code>).</p>"
    )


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


def _row_tab(row: dict) -> str:
    return tab_for(row)


def _row_query(row: dict) -> str:
    q = str(row.get("query") or "").strip()
    if q:
        return q if q.startswith("?") else "?" + q
    url = str(row.get("url") or "")
    if "?" in url:
        return "?" + url.split("?", 1)[1]
    return ""


def _send_auth_default(row: dict) -> str:
    if row.get("non_operate"):
        return "0"
    method = (row.get("method") or "GET").upper()
    if method in {"GET", "HEAD"}:
        return "1"
    if row.get("request_body"):
        return "1"
    return "0"


def _probes_html(result: dict, tab: str | None = None) -> str:
    groups: dict[str, list] = defaultdict(list)
    for row in result["rows"]:
        groups[row.get("group") or "Otros"].append(row)
    chunks = []
    for group, rows in groups.items():
        visible = [row for row in rows if tab is None or _row_tab(row) == tab]
        if not visible:
            continue
        chunks.append(f'<div class="ghead">{_esc(group)}</div>')
        for row in visible:
            klass, label = _mark(row)
            pid = row.get("id") or row.get("name") or ""
            status = row.get("status")
            status_txt = "" if status in (None, "") else str(status)
            curl = row.get("curl") or ""
            body = row.get("body") or row.get("detail") or ""
            headers = row.get("resp_headers") or {}
            hdr_txt = "\n".join(f"{k}: {v}" for k, v in headers.items()) or "(sin headers destacados)"
            pub = "sí" if row.get("public") else "no"
            kind = row.get("kind") or ""
            needs = "1" if row.get("authed") else "0"
            row_tab = tab or _row_tab(row)
            fundamento = row.get("fundamento") or ""
            fix = row.get("fix") or ""
            advice = ""
            if fundamento or fix:
                advice = (
                    f'<div class="fixbox {klass}">'
                    f"<p><strong>Qué pasó.</strong> {_esc(fundamento)}</p>"
                    f"<p><strong>Qué corregir.</strong> {_esc(fix)}</p>"
                    f"</div>"
                )
            method = row.get("method") or ""
            missing = row.get("missing_fields") or []
            missing_csv = ",".join(str(item) for item in missing)
            req_body = row.get("request_body")
            default_txt = "{}" if req_body is None else json.dumps(req_body, ensure_ascii=True, separators=(",", ":"))
            non_op = "1" if row.get("non_operate") else "0"
            path = row.get("path") or ""
            query = _row_query(row)
            send_default = _send_auth_default(row)
            chunks.append(
                f'<details class="probe" data-state="{klass}" data-kind="{_esc(kind)}" '
                f'data-needs-auth="{needs}" data-tab="{_esc(row_tab)}" id="probe-{_esc(pid)}" '
                f'data-method="{_esc(method)}" data-path="{_esc(path)}" data-query="{_esc(query)}" '
                f'data-missing="{_esc(missing_csv)}" data-non-operate="{non_op}" '
                f'data-send-auth-default="{send_default}" data-default-body="{_esc(default_txt)}">'
                f"<summary><span class=\"mark {klass}\">{label}</span>"
                f"<span>{_esc(row.get('title') or row.get('name'))}</span>"
                f"<span class=\"st\">{_esc(status_txt)}</span>"
                f"<span class=\"st\">{_esc(row.get('verdict') or '')}</span>"
                f'<button type="button" class="ghost probe-run" data-run-probe="{_esc(pid)}">Probar</button>'
                f"</summary>"
                f'<div class="body">'
                f"<p><strong>Flujo.</strong> {_esc(row.get('flow') or '')}</p>"
                f"<p><strong>Auth.</strong> {_esc(row.get('auth') or '—')}</p>"
                f"<p><strong>Pública.</strong> {pub}. <strong>¿Se bypasea?</strong> {_esc(row.get('bypass') or '')}</p>"
                f"<p><strong>Qué se espera.</strong> {_esc(row.get('why') or '')}</p>"
                f"<p><strong>Qué salió.</strong> {_esc(row.get('verdict') or row.get('detail'))}"
                f" · {_esc(row.get('method'))} {_esc(row.get('url') or row.get('path') or '')}"
                f" · {_esc(row.get('content_type'))}</p>"
                f"{advice}"
                f"<p><strong>Curl</strong> "
                f'<button type="button" class="ghost" data-copy="{_esc(curl)}" data-copy-label="Copiar">Copiar</button> '
                f'<a href="/_smoke?check={_esc(pid)}" data-run-probe="{_esc(pid)}">Repetir</a> · '
                f'<a href="/_smoke/probe/{_esc(pid)}.json" data-probe-json="{_esc(pid)}">Log JSON</a></p>'
                f"<pre data-curl=\"1\" data-needs-auth=\"{needs}\">{_esc(curl)}</pre>"
                f"<p><strong>Headers de respuesta</strong></p><pre>{_esc(hdr_txt)}</pre>"
                f"<p><strong>Cuerpo</strong></p><pre>{_esc(body)}</pre>"
                f"</div></details>"
            )
    if not chunks:
        return "<p class=\"note\">Todavía no hay resultados en esta pestaña. Pulsa Probar esta pestaña.</p>"
    return "".join(chunks)


def _session_banner(result: dict | None) -> tuple[str, str, str]:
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
            "<span>en el campo Token de este navegador</span>"
            "</div>"
        )
    return sess_cls, verdict, facts


def _session_html(result: dict | None) -> str:
    session = (result or {}).get("session") or {}
    sess_cls, verdict, facts = _session_banner(result)
    oae = session.get("oae") or "1"
    rut = session.get("rut") or "44444444"
    perfil = session.get("perfil") or "1"
    curl_public = (
        "TOKEN=$(kubectl -n cpat-cert exec deploy/cpat-smoke -- "
        "/opt/pysetup/.venv/bin/python -c "
        "\"from backend.smoke import mint_access_token; print(mint_access_token('44444444'))\")\n"
        f"curl -sS -H \"Authorization: Bearer $TOKEN\" "
        f"-H \"rut: {rut}\" -H \"oae: {oae}\" -H \"perfil: {perfil}\" "
        f"https://cpat.cert.digital.gob.cl/usuarios/{rut}"
    )
    return (
        f'<div class="session {sess_cls}">'
        "<h3>Sesión de prueba</h3>"
        f"<p>{_esc(verdict)}</p>"
        f"{facts}"
        "<p>Pulsa <strong>Firmar token</strong> arriba: el pod lo emite con el mismo "
        "<code>JWT_SECRET_KEY</code> que Gunicorn y lo deja en el campo (este navegador, 15 min). "
        "kubectl queda como respaldo. Después las llamadas llevan "
        "<code>Authorization: Bearer</code> + <code>rut</code> / <code>oae</code> / "
        "<code>perfil</code>. Un 401 con token es JWT/secret/TTL. "
        "Un 403 con sesión suele ser institución/perfil (usa la del whoami, no un 1 inventado).</p>"
        "<p>No uses <code>POST /auth/local</code> en cert (es 404).</p>"
        '<div class="btn-row" style="margin-top:.75rem">'
        '<form method="get" action="/_smoke" data-run="sesion"><input type="hidden" name="sesion" value="1">'
        '<button type="submit">Crear sesión de prueba</button></form>'
        '<a href="/_smoke/sesion.json">Estado JSON</a>'
        "</div></div>"
        '<details class="recipe lead"><summary>JWT por kubectl (respaldo)</summary>'
        "<p>Solo si Firmar token no puede (falta secret en el pod). Caduca en 15 minutos. "
        "Usa la institución del whoami. Copiar un curl ya lleva el Bearer si el campo tiene valor.</p>"
        f"<pre>{_esc(KUBECTL_TOKEN)}</pre>"
        f'<p><button type="button" class="ghost" data-copy="{_esc(KUBECTL_TOKEN)}">Copiar comando</button></p>'
        "<p>Después (si pegaste el token arriba, Copiar ya lleva el Bearer):</p>"
        f"<pre data-curl=\"1\">{_esc(curl_public)}</pre>"
        "</details>"
        '<div class="recipe">'
        "<h3>App Vue con ClaveÚnica</h3>"
        "<p>Esta pestaña no entra al front. Para pantallas reales: app → RUT "
        f"<code>{_esc(rut)}</code> → <code>/callback/claveunica</code>. "
        "Eso es el único login de usuario.</p>"
        '<p><a href="https://cpat.cert.digital.gob.cl/">Abrir la app</a></p>'
        "</div>"
    )


def _tutorial_html(result: dict | None) -> str:
    rows = {r.get("id"): r for r in (result or {}).get("rows") or []}
    sess_cls, verdict, facts = _session_banner(result)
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
            f'<a class="ghost" href="/_smoke?check={_esc(pid)}" data-run-probe="{_esc(pid)}">Probar este paso</a>'
            f'<a href="/_smoke/probe/{_esc(pid)}.json" data-probe-json="{_esc(pid)}">Log JSON</a>'
            f"</div></article>"
        )
    return (
        f'<div class="session {sess_cls}">'
        "<h3>Sesión de prueba</h3>"
        f"<p>{_esc(verdict)}</p>"
        f"{facts}"
        '<p>Detalle del JWT y curl a mano: pestaña <a href="#sesion">Sesión</a>.</p>'
        "</div>"
        f'<div class="guide-list">{"".join(steps)}</div>'
    )


JS = r"""
(function () {
  const STORE = "cpat-smoke-ctx";
  const PLACEHOLDER = "<jwt de prueba, no se imprime>";
  const alias = {
    contrato: "puerta",
    arquitectura: "ambiente",
    refactor: "ambiente",
    trafico: "ambiente",
  };
  const tokenEl = document.getElementById("smoke-token");
  const rutEl = document.getElementById("smoke-rut");
  const oaeEl = document.getElementById("smoke-oae");
  const perfilEl = document.getElementById("smoke-perfil");
  const oaeQ = document.getElementById("smoke-oae-q");
  const perfilQ = document.getElementById("smoke-perfil-q");
  const formEl = document.getElementById("smoke-ctx");
  const toggleEl = document.getElementById("smoke-token-toggle");
  const mintEl = document.getElementById("smoke-token-mint");
  const CATALOG_STORE = "cpat-smoke-catalog";
  const ROW_STORE = "cpat-smoke-row-ctx";
  const BODY_STORE = "cpat-smoke-row-body";
  const PERFIL_FALLBACK = [
    {id:"1", label:"1 · Administrador", q:"1 administrador admin"},
    {id:"2", label:"2 · Coordinador de transformación digital", q:"2 ctd coordinador"},
    {id:"3", label:"3 · Autoridad institucional", q:"3 autoridad ai"},
    {id:"4", label:"4 · Editor", q:"4 editor"},
    {id:"6", label:"6 · Invitado general", q:"6 invitado general"},
    {id:"7", label:"7 · Invitado institucional", q:"7 invitado institucional"},
    {id:"8", label:"8 · Apoyo", q:"8 apoyo"}
  ];
  let catalog = { instituciones: [], perfiles: PERFIL_FALLBACK.slice() };
  try {
    const savedCat = JSON.parse(sessionStorage.getItem(CATALOG_STORE) || "{}");
    if (savedCat.instituciones && savedCat.instituciones.length) catalog.instituciones = savedCat.instituciones;
    if (savedCat.perfiles && savedCat.perfiles.length) catalog.perfiles = savedCat.perfiles;
  } catch (e) {}
  let pollTimer = null;
  let pollInFlight = false;

  function optionsFor(kind) {
    return kind === "perfil" ? (catalog.perfiles.length ? catalog.perfiles : PERFIL_FALLBACK) : catalog.instituciones;
  }
  function labelFor(kind, id) {
    if (!id) return "";
    const hit = optionsFor(kind).find(function (it) { return String(it.id) === String(id); });
    return hit ? hit.label : String(id);
  }
  function loadRowMap() {
    try { return JSON.parse(sessionStorage.getItem(ROW_STORE) || "{}"); }
    catch (e) { return {}; }
  }
  function saveRowMap(map) {
    sessionStorage.setItem(ROW_STORE, JSON.stringify(map || {}));
  }
  function rowOverride(pid) {
    if (!pid) return {};
    return loadRowMap()[pid] || {};
  }
  function setRowOverride(pid, key, value) {
    const map = loadRowMap();
    const cur = Object.assign({}, map[pid] || {});
    if (value === undefined || value === null || value === "") delete cur[key];
    else cur[key] = String(value);
    if (!Object.keys(cur).length) delete map[pid];
    else map[pid] = cur;
    saveRowMap(map);
  }
  function loadBodyMap() {
    try { return JSON.parse(sessionStorage.getItem(BODY_STORE) || "{}"); }
    catch (e) { return {}; }
  }
  function saveBodyMap(map) {
    sessionStorage.setItem(BODY_STORE, JSON.stringify(map || {}));
  }
  function setRowBody(pid, text) {
    const map = loadBodyMap();
    if (!String(text || "").trim()) delete map[pid];
    else map[pid] = text;
    saveBodyMap(map);
  }
  function wantsBodyEditor(el) {
    const method = (el.getAttribute("data-method") || "GET").toUpperCase();
    return method === "POST" || method === "PUT" || method === "PATCH";
  }
  function defaultBodyOf(el) {
    try {
      const raw = el.getAttribute("data-default-body") || "";
      if (!raw) return {};
      return JSON.parse(raw);
    } catch (e) { return {}; }
  }
  function missingOf(el) {
    return (el.getAttribute("data-missing") || "").split(",").map(function (s) {
      return s.trim();
    }).filter(Boolean);
  }
  function mergeMissing(obj, missing) {
    const out = (obj && typeof obj === "object" && !Array.isArray(obj)) ? Object.assign({}, obj) : {};
    (missing || []).forEach(function (key) {
      if (!(key in out)) out[key] = null;
    });
    return out;
  }
  function seedTextarea(ta, el, pid) {
    const saved = loadBodyMap()[pid];
    if (saved) {
      try {
        ta.value = JSON.stringify(mergeMissing(JSON.parse(saved), missingOf(el)), null, 2);
      } catch (e) {
        ta.value = saved;
      }
      return;
    }
    ta.value = JSON.stringify(mergeMissing(defaultBodyOf(el), missingOf(el)), null, 2);
  }
  function showBodyNote(pid, msg) {
    const el = document.getElementById("probe-" + pid);
    const note = el && el.querySelector(".probe-body-note");
    if (!note) return;
    note.hidden = !msg;
    note.textContent = msg || "";
  }
  function packProbeBody(pid) {
    const el = document.getElementById("probe-" + pid);
    const ta = el && el.querySelector("textarea.probe-body");
    if (!ta) return { send: false, value: null, error: "" };
    const raw = ta.value.trim();
    if (!raw) return { send: true, value: {}, error: "" };
    try {
      return { send: true, value: JSON.parse(raw), error: "" };
    } catch (e) {
      return { send: false, value: null, error: "JSON inválido: corrige el recuadro y vuelve a Probar." };
    }
  }
  function probePostOpts(probeId) {
    const headers = smokeHeaders(probeId);
    headers["Content-Type"] = "application/json";
    const opts = { method: "POST", headers: headers };
    if (!probeId) return { opts: opts, error: "" };
    const el = document.getElementById("probe-" + probeId);
    const packed = packProbeBody(probeId);
    if (packed.error) return { opts: null, error: packed.error };
    const ov = rowOverride(probeId);
    const qEl = el && el.querySelector(".probe-query");
    const payload = {
      send_auth: rowSendsAuth(el, probeId),
      query: qEl ? qEl.value : (ov.query || (el && el.getAttribute("data-query")) || ""),
      headers: {
        rut: (ov.rut || (rutEl && rutEl.value) || "").trim(),
        oae: (ov.oae || (oaeEl && oaeEl.value) || "").trim(),
        perfil: (ov.perfil || (perfilEl && perfilEl.value) || "").trim()
      }
    };
    if (packed.send) payload.json_body = packed.value;
    opts.body = JSON.stringify(payload);
    return { opts: opts, error: "" };
  }
  function rowSendsAuth(el, pid) {
    if (!el || el.getAttribute("data-non-operate") === "1") return false;
    const cb = el.querySelector(".probe-send-auth");
    if (cb) return !!cb.checked;
    const ov = rowOverride(pid);
    if (ov.send_auth === "0") return false;
    if (ov.send_auth === "1") return true;
    return el.getAttribute("data-send-auth-default") === "1";
  }
  function filterOpts(kind, needle) {
    const n = String(needle || "").trim().toLowerCase();
    const all = optionsFor(kind);
    if (!n) return all.slice(0, 40);
    return all.filter(function (it) { return (it.q || it.label || "").indexOf(n) !== -1; }).slice(0, 40);
  }
  function closeMenus(except) {
    document.querySelectorAll(".combo-menu").forEach(function (m) {
      if (m !== except) m.hidden = true;
    });
  }
  function renderMenu(menu, kind, needle, onPick) {
    const rows = filterOpts(kind, needle);
    if (!rows.length) {
      menu.innerHTML = '<div class="empty">Sin coincidencias en cert. Firma el token para cargar el catálogo.</div>';
      menu.hidden = false;
      return;
    }
    menu.innerHTML = rows.map(function (it) {
      return '<button type="button" data-id="' + String(it.id).replace(/"/g, "") + '">' +
        String(it.label).replace(/</g, "&lt;") + "</button>";
    }).join("");
    menu.hidden = false;
    menu.querySelectorAll("button").forEach(function (btn) {
      btn.addEventListener("mousedown", function (e) {
        e.preventDefault();
        onPick(btn.getAttribute("data-id"));
        menu.hidden = true;
      });
    });
  }
  function bindCombo(root, kind, getId, setId) {
    if (!root || root.getAttribute("data-bound") === "1") return;
    const q = root.querySelector(".combo-q");
    const menu = root.querySelector(".combo-menu");
    if (!q || !menu) return;
    root.setAttribute("data-bound", "1");
    q.addEventListener("focus", function () {
      closeMenus(menu);
      renderMenu(menu, kind, q.value, setId);
    });
    q.addEventListener("input", function () {
      const n = q.value.trim();
      if (/^\d+$/.test(n)) setId(n, true);
      renderMenu(menu, kind, q.value, setId);
    });
    q.addEventListener("blur", function () {
      setTimeout(function () {
        menu.hidden = true;
        const id = getId();
        q.value = labelFor(kind, id) || q.value;
      }, 150);
    });
    q.addEventListener("keydown", function (e) {
      if (e.key === "Escape") menu.hidden = true;
      if (e.key === "Enter") {
        e.preventDefault();
        const first = menu.querySelector("button");
        if (first) {
          setId(first.getAttribute("data-id"));
          menu.hidden = true;
        }
      }
    });
  }
  function paintGlobalLabels() {
    if (oaeQ && oaeEl) oaeQ.value = labelFor("oae", oaeEl.value) || oaeEl.value || "";
    if (perfilQ && perfilEl) perfilQ.value = labelFor("perfil", perfilEl.value) || perfilEl.value || "";
  }
  function hydrateRowCtx() {
    document.querySelectorAll("details.probe").forEach(function (el) {
      const pid = (el.id || "").replace(/^probe-/, "");
      if (!pid) return;
      let box = el.querySelector(".probe-ctx");
      if (box && !box.querySelector(".probe-query")) {
        box.parentNode.removeChild(box);
        box = null;
      }
      if (!box) {
        const body = el.querySelector(".body");
        if (!body) return;
        box = document.createElement("div");
        box.className = "probe-ctx";
        const method = (el.getAttribute("data-method") || "GET").toUpperCase();
        const path = el.getAttribute("data-path") || "";
        const nonOp = el.getAttribute("data-non-operate") === "1";
        box.innerHTML =
          '<p class="probe-ctx-legend">Esta petición. Cambia query, cabeceras o el envío del token y pulsa Probar.</p>' +
          '<div class="probe-req">' +
          '<p class="probe-req-line">' + method + " " + (path || "—") + "</p>" +
          '<label>Query<input class="probe-query" type="text" spellcheck="false" autocomplete="off" placeholder="?oae_id=578"></label>' +
          "</div>" +
          '<label>RUT esta fila<input class="probe-hdr-rut" type="text" inputmode="numeric" autocomplete="off"></label>' +
          '<label>Institución esta fila<div class="combo" data-combo="row-oae">' +
          '<input class="combo-q row-oae-q" type="search" placeholder="La de arriba, o elige otra" autocomplete="off">' +
          '<div class="combo-menu" hidden></div></div></label>' +
          '<label>Perfil esta fila<div class="combo" data-combo="row-perfil">' +
          '<input class="combo-q row-perfil-q" type="search" placeholder="El de arriba, o elige otro" autocomplete="off">' +
          '<div class="combo-menu" hidden></div></div></label>' +
          '<button type="button" class="ghost row-ctx-clear" title="Quita los cambios de esta fila y usa la barra de arriba">Como arriba</button>' +
          '<label class="probe-auth"><input type="checkbox" class="probe-send-auth"' +
          (nonOp ? " disabled" : "") +
          "> Enviar Authorization (el token de arriba; no se pinta aquí)</label>" +
          (nonOp
            ? '<p class="probe-body-hint">Esta fila no envía JWT ni escribe: encola o muta si se ejerciera.</p>'
            : '<p class="probe-body-hint">Probar manda estos valores. En candado de escritura deja Authorization apagado.</p>') +
          '<p class="probe-body-note" hidden></p>';
        body.insertBefore(box, body.firstChild);
        if (wantsBodyEditor(el)) {
          const wrap = document.createElement("label");
          wrap.className = "probe-body-wrap";
          wrap.appendChild(document.createTextNode("JSON de esta prueba"));
          const ta = document.createElement("textarea");
          ta.className = "probe-body";
          ta.setAttribute("spellcheck", "false");
          wrap.appendChild(ta);
          const hint = box.querySelector(".probe-body-hint");
          box.insertBefore(wrap, hint || null);
          seedTextarea(ta, el, pid);
          ta.addEventListener("input", function () {
            setRowBody(pid, ta.value);
            showBodyNote(pid, "");
          });
        }
        const oaeCombo = box.querySelector("[data-combo=row-oae]");
        const perfilCombo = box.querySelector("[data-combo=row-perfil]");
        bindCombo(oaeCombo, "oae", function () {
          return rowOverride(pid).oae || (oaeEl && oaeEl.value) || "";
        }, function (id) {
          setRowOverride(pid, "oae", id);
          paintRowBox(el, pid);
          paintCurls();
        });
        bindCombo(perfilCombo, "perfil", function () {
          return rowOverride(pid).perfil || (perfilEl && perfilEl.value) || "";
        }, function (id) {
          setRowOverride(pid, "perfil", id);
          paintRowBox(el, pid);
          paintCurls();
        });
        box.querySelector(".row-ctx-clear").addEventListener("click", function () {
          const map = loadRowMap();
          delete map[pid];
          saveRowMap(map);
          paintRowBox(el, pid);
          paintCurls();
        });
        const qInp = box.querySelector(".probe-query");
        if (qInp) {
          qInp.addEventListener("input", function () {
            setRowOverride(pid, "query", qInp.value);
            paintRowBox(el, pid);
            paintCurls();
          });
        }
        const rutInp = box.querySelector(".probe-hdr-rut");
        if (rutInp) {
          rutInp.addEventListener("input", function () {
            setRowOverride(pid, "rut", rutInp.value.trim());
            paintRowBox(el, pid);
            paintCurls();
          });
        }
        const authCb = box.querySelector(".probe-send-auth");
        if (authCb) {
          authCb.addEventListener("change", function () {
            setRowOverride(pid, "send_auth", authCb.checked ? "1" : "0");
            paintRowBox(el, pid);
            paintCurls();
          });
        }
      }
      paintRowBox(el, pid);
    });
  }
  function paintRowBox(el, pid) {
    const box = el.querySelector(".probe-ctx");
    if (!box) return;
    const ov = rowOverride(pid);
    const nonOp = el.getAttribute("data-non-operate") === "1";
    box.classList.toggle("is-local", !!(ov.oae || ov.perfil || ov.rut || ov.query || ov.send_auth));
    const oaeId = ov.oae || (oaeEl && oaeEl.value) || "";
    const perfilId = ov.perfil || (perfilEl && perfilEl.value) || "";
    const oaeInp = box.querySelector(".row-oae-q");
    const perfilInp = box.querySelector(".row-perfil-q");
    if (oaeInp) oaeInp.value = labelFor("oae", oaeId) || oaeId;
    if (perfilInp) perfilInp.value = labelFor("perfil", perfilId) || perfilId;
    const rutInp = box.querySelector(".probe-hdr-rut");
    if (rutInp && document.activeElement !== rutInp) {
      rutInp.value = ov.rut || (rutEl && rutEl.value) || "";
    }
    const qInp = box.querySelector(".probe-query");
    if (qInp && document.activeElement !== qInp) {
      qInp.value = ov.query != null && ov.query !== "" ? ov.query : (el.getAttribute("data-query") || "");
    }
    const authCb = box.querySelector(".probe-send-auth");
    if (authCb) {
      if (nonOp) {
        authCb.checked = false;
        authCb.disabled = true;
      } else if (document.activeElement !== authCb) {
        if (ov.send_auth === "0") authCb.checked = false;
        else if (ov.send_auth === "1") authCb.checked = true;
        else authCb.checked = el.getAttribute("data-send-auth-default") === "1";
      }
    }
  }
  async function loadCatalog() {
    if (!restoreTokenField()) {
      paintGlobalLabels();
      return;
    }
    try {
      const res = await fetch("/_smoke/catalog.json", { headers: smokeHeaders() });
      const data = await res.json();
      if (data.instituciones && data.instituciones.length) catalog.instituciones = data.instituciones;
      if (data.perfiles && data.perfiles.length) catalog.perfiles = data.perfiles;
      sessionStorage.setItem(CATALOG_STORE, JSON.stringify({
        instituciones: catalog.instituciones,
        perfiles: catalog.perfiles,
      }));
    } catch (e) {}
    paintGlobalLabels();
    hydrateRowCtx();
  }

  function currentId() {
    let id = (location.hash || "#guia").slice(1);
    if (id.indexOf("probe-") === 0) {
      const el = document.getElementById(id);
      if (el && el.getAttribute("data-tab")) return el.getAttribute("data-tab");
      return "puerta";
    }
    return alias[id] || id;
  }
  function show() {
    const id = currentId();
    document.querySelectorAll(".panel").forEach(function (p) {
      p.classList.toggle("is-on", p.id === id);
    });
    document.querySelectorAll(".nav a, .tabs a").forEach(function (a) {
      const on = a.getAttribute("href") === "#" + id;
      a.setAttribute("aria-current", on ? "location" : "false");
      a.setAttribute("aria-selected", on ? "true" : "false");
    });
  }
  function loadCtx() {
    try { return JSON.parse(sessionStorage.getItem(STORE) || "{}"); }
    catch (e) { return {}; }
  }
  function tokenExp(t) {
    try {
      const parts = String(t || "").split(".");
      if (parts.length < 2) return 0;
      const b64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
      const pad = "=".repeat((4 - (b64.length % 4)) % 4);
      const json = JSON.parse(atob(b64 + pad));
      return Number(json.exp) || 0;
    } catch (e) { return 0; }
  }
  function restoreTokenField() {
    if (!tokenEl) return "";
    const saved = loadCtx();
    if (!tokenEl.value.trim() && saved.token) tokenEl.value = saved.token;
    return (tokenEl.value || "").trim();
  }
  function paintMintButton() {
    if (!mintEl) return;
    const t = restoreTokenField();
    if (!t) {
      mintEl.textContent = "Firmar token";
      return;
    }
    const left = tokenExp(t) - Math.floor(Date.now() / 1000);
    if (left <= 0) mintEl.textContent = "Venció · firmar de nuevo";
    else mintEl.textContent = "Firmado · " + Math.max(1, Math.round(left / 60)) + " min";
  }
  function saveCtx() {
    if (!tokenEl) return;
    const prev = loadCtx();
    const token = tokenEl.value.trim() || prev.token || "";
    sessionStorage.setItem(STORE, JSON.stringify({
      token: token,
      rut: rutEl && rutEl.value,
      oae: oaeEl && oaeEl.value,
      perfil: perfilEl && perfilEl.value,
    }));
  }
  function fillCtx() {
    const saved = loadCtx();
    if (!tokenEl) return;
    if (saved.token) tokenEl.value = saved.token;
    if (saved.rut && rutEl) rutEl.value = saved.rut;
    if (saved.oae && oaeEl) oaeEl.value = saved.oae;
    if (saved.perfil && perfilEl) perfilEl.value = saved.perfil;
    paintGlobalLabels();
    paintCurls();
    paintMintButton();
    bindCombo(document.querySelector('[data-combo="oae"]'), "oae", function () {
      return oaeEl ? oaeEl.value : "";
    }, function (id) {
      if (oaeEl) oaeEl.value = id;
      if (oaeQ) oaeQ.value = labelFor("oae", id);
      saveCtx();
      paintCurls();
      hydrateRowCtx();
    });
    bindCombo(document.querySelector('[data-combo="perfil"]'), "perfil", function () {
      return perfilEl ? perfilEl.value : "";
    }, function (id) {
      if (perfilEl) perfilEl.value = id;
      if (perfilQ) perfilQ.value = labelFor("perfil", id);
      saveCtx();
      paintCurls();
      hydrateRowCtx();
    });
    loadCatalog();
  }
  function shellH(name, value) {
    return "-H '" + String(name + ": " + value).replace(/'/g, "'\\''") + "'";
  }
  function injectAuth(curl, force, probeEl) {
    const t = restoreTokenField();
    if (!curl) return "";
    let out = curl.split(PLACEHOLDER).join(t || PLACEHOLDER).split("$TOKEN").join(t || "$TOKEN");
    if (!t) return out;
    if (/Authorization:/i.test(out)) return out;
    if (!force) return out;
    const pid = probeEl && probeEl.id ? probeEl.id.replace(/^probe-/, "") : "";
    const ov = rowOverride(pid);
    const hdrs = [shellH("Authorization", "Bearer " + t)];
    const rut = (ov.rut || (rutEl && rutEl.value) || "").trim();
    const oae = (ov.oae || (oaeEl && oaeEl.value) || "").trim();
    const perfil = (ov.perfil || (perfilEl && perfilEl.value) || "").trim();
    if (rut && !/(^|[\s'"])rut:/i.test(out)) hdrs.push(shellH("rut", rut));
    if (oae && !/(^|[\s'"])oae:/i.test(out)) hdrs.push(shellH("oae", oae));
    if (perfil && !/(^|[\s'"])perfil:/i.test(out)) hdrs.push(shellH("perfil", perfil));
    const m = out.match(/^(.*)(\s(?:'[^']+'|"[^"]+"|\S+))\s*$/);
    if (m) return m[1] + " " + hdrs.join(" ") + m[2];
    return out + " " + hdrs.join(" ");
  }
  function paintCurls() {
    document.querySelectorAll("pre[data-curl]").forEach(function (pre) {
      if (!pre.getAttribute("data-src")) pre.setAttribute("data-src", pre.textContent || "");
      const probe = pre.closest(".probe");
      const pid = probe && probe.id ? probe.id.replace(/^probe-/, "") : "";
      const need = rowSendsAuth(probe, pid);
      pre.textContent = injectAuth(pre.getAttribute("data-src") || "", need, probe);
    });
  }
  function smokeHeaders(probeId) {
    const h = {};
    const t = restoreTokenField();
    if (t) h.Authorization = "Bearer " + t;
    const ov = rowOverride(probeId);
    const rut = (ov.rut || (rutEl && rutEl.value) || "").trim();
    if (rut) h["X-Smoke-Rut"] = rut;
    const oae = (ov.oae || (oaeEl && oaeEl.value) || "").trim();
    const perfil = (ov.perfil || (perfilEl && perfilEl.value) || "").trim();
    if (oae) h["X-Smoke-Oae"] = oae;
    if (perfil) h["X-Smoke-Perfil"] = perfil;
    return h;
  }
  function openProbeIds() {
    return Array.prototype.map.call(
      document.querySelectorAll("details.probe[open]"),
      function (el) { return el.id; }
    ).filter(Boolean);
  }
  function restoreOpen(ids) {
    (ids || []).forEach(function (id) {
      const el = document.getElementById(id);
      if (el && el.tagName === "DETAILS") el.open = true;
    });
  }
  function currentFilters() {
    const out = {};
    document.querySelectorAll(".panel").forEach(function (panel) {
      if (panel.id) out[panel.id] = panel.getAttribute("data-filter-current") || "all";
    });
    return out;
  }
  function applyFilter(panel, want) {
    want = want || "all";
    panel.setAttribute("data-filter-current", want);
    panel.querySelectorAll(".probe").forEach(function (el) {
      el.hidden = want !== "all" && el.getAttribute("data-state") !== want;
    });
  }
  function restoreFilters(map) {
    document.querySelectorAll(".panel").forEach(function (panel) {
      applyFilter(panel, (map && map[panel.id]) || panel.getAttribute("data-filter-current") || "all");
    });
  }
  function setBusy(on, msg) {
    document.querySelectorAll("form[data-run] button, [data-run-probe]").forEach(function (b) {
      b.disabled = !!on;
    });
    const wait = document.getElementById("smoke-wait");
    if (wait) {
      wait.hidden = !on;
      if (on) {
        wait.textContent = msg || "Ejecutando las pruebas… la barra y las filas se actualizan aquí, sin recargar.";
      }
    }
  }
  function applyMeter(data) {
    const meter = document.getElementById("smoke-meter");
    if (meter) {
      const map = { "seg-ok": "ok_pct", "seg-warn": "warn_pct", "seg-fail": "fail_pct", "seg-pend": "pend_pct" };
      meter.querySelectorAll("i").forEach(function (seg) {
        const key = map[seg.className];
        if (key) seg.style.width = (data[key] || 0) + "%";
      });
    }
    const legend = document.getElementById("smoke-meter-legend");
    if (legend && data.label) legend.textContent = data.label;
    const pill = document.getElementById("smoke-pill");
    if (pill) {
      pill.className = "pill " + (data.tone || "neutral");
      pill.textContent = data.summary || "";
    }
    const when = document.getElementById("smoke-when");
    if (when && data.when) when.textContent = "Última corrida: " + data.when;
    const wait = document.getElementById("smoke-wait");
    if (wait && data.running && data.wait) {
      wait.hidden = false;
      wait.textContent = data.wait;
    }
  }
  function applyView(data) {
    if (!data) return;
    const opened = openProbeIds();
    const filters = currentFilters();
    const html = data.html || {};
    ["guia", "sesion", "puerta", "negocio", "infra"].forEach(function (tab) {
      const box = document.getElementById("rows-" + tab);
      if (box && html[tab] != null) box.innerHTML = html[tab];
    });
    applyMeter(data);
    restoreOpen(opened);
    restoreFilters(filters);
    paintCurls();
    hydrateRowCtx();
    show();
    setBusy(!!data.running, data.wait);
  }
  async function fetchView() {
    const res = await fetch("/_smoke/view.json", { cache: "no-store" });
    return res.json();
  }
  function stopPoll() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }
  function startPoll() {
    if (pollTimer) return;
    pollTimer = setInterval(function () {
      if (pollInFlight) return;
      pollInFlight = true;
      fetchView().then(function (data) {
        applyView(data);
        if (!data.running) stopPoll();
      }).catch(function () {}).finally(function () {
        pollInFlight = false;
      });
    }, 700);
  }
  async function mintIntoField() {
    const res = await fetch("/_smoke/token.json", {
      method: "POST",
      headers: {
        "X-Smoke-Rut": (rutEl && rutEl.value.trim()) || "",
        "X-Smoke-Oae": (oaeEl && oaeEl.value.trim()) || "",
        "X-Smoke-Perfil": (perfilEl && perfilEl.value.trim()) || "",
      },
    });
    const data = await res.json();
    if (data.token && tokenEl) {
      tokenEl.value = data.token;
      if (data.oae && oaeEl) oaeEl.value = String(data.oae);
      if (data.rut && rutEl) rutEl.value = String(data.rut);
      if (data.perfil && perfilEl) perfilEl.value = String(data.perfil);
      saveCtx();
      paintCurls();
      paintMintButton();
      paintGlobalLabels();
      loadCatalog();
    }
    return data;
  }
  async function ensureToken() {
    if (restoreTokenField()) return true;
    try {
      const data = await mintIntoField();
      return !!(data && data.token);
    } catch (e) {
      return false;
    }
  }
  async function kickoff(url, hash, probeId) {
    if (hash) location.hash = hash;
    const TAB_NAMES = {
      guia: "Guía", sesion: "Sesión", puerta: "Puerta", negocio: "Negocio",
      infra: "Infra", run: "todo el contrato",
    };
    let waitMsg = "Ejecutando las pruebas… la barra y las filas se actualizan aquí, sin recargar.";
    if (url.indexOf("/_smoke/tab/") === 0) {
      const tab = (hash || "").replace("#", "");
      waitMsg = "Ejecutando " + (TAB_NAMES[tab] || tab) + "… la barra cuenta solo esta pestaña.";
    } else if (url.indexOf("/_smoke/guia") === 0) {
      waitMsg = "Ejecutando Guía… la barra cuenta solo esta pestaña.";
    } else if (url.indexOf("/_smoke/sesion") === 0) {
      waitMsg = "Ejecutando Sesión… la barra cuenta solo esta pestaña.";
    } else if (url.indexOf("/_smoke/run") === 0) {
      waitMsg = "Ejecutando todo el contrato…";
    }
    setBusy(true, waitMsg);
    startPoll();
    try {
      await ensureToken();
      const posted = probePostOpts(probeId);
      if (posted.error) {
        showBodyNote(probeId, posted.error);
        setBusy(false);
        stopPoll();
        return;
      }
      await fetch(url, posted.opts);
      const data = await fetchView();
      applyView(data);
      if (data.running) startPoll();
      else stopPoll();
    } catch (e) {
      setBusy(false);
      stopPoll();
    }
  }

  addEventListener("hashchange", show);
  show();
  if (formEl) {
    formEl.addEventListener("input", function () { saveCtx(); paintCurls(); });
    formEl.addEventListener("change", function () { saveCtx(); paintCurls(); });
    formEl.addEventListener("submit", function (e) { e.preventDefault(); });
  }
  if (toggleEl && tokenEl) {
    toggleEl.addEventListener("click", function () {
      const masked = tokenEl.classList.toggle("is-masked");
      toggleEl.textContent = masked ? "Ver token" : "Ocultar";
    });
  }
  if (mintEl) {
    mintEl.addEventListener("click", async function () {
      mintEl.disabled = true;
      mintEl.textContent = "Firmando…";
      try {
        const data = await mintIntoField();
        if (!(data && data.token)) mintEl.textContent = (data && data.verdict) || "No se pudo firmar";
        else paintMintButton();
      } catch (e) {
        mintEl.textContent = "No se pudo firmar";
      }
      mintEl.disabled = false;
    });
  }
  try { fillCtx(); } catch (e) {}
  setInterval(paintMintButton, 15000);
  document.addEventListener("click", function (e) {
    if (!(e.target.closest && e.target.closest(".combo"))) closeMenus();
    const copyBtn = e.target.closest && e.target.closest("[data-copy]");
    if (copyBtn) {
      e.preventDefault();
      const probe = copyBtn.closest(".probe");
      const pid = probe && probe.id ? probe.id.replace(/^probe-/, "") : "";
      const force = rowSendsAuth(probe, pid);
      navigator.clipboard.writeText(injectAuth(copyBtn.getAttribute("data-copy") || "", force, probe));
      copyBtn.textContent = "Copiado";
      setTimeout(function () {
        copyBtn.textContent = copyBtn.getAttribute("data-copy-label") || "Copiar";
      }, 1200);
      return;
    }
    const filterBtn = e.target.closest && e.target.closest("[data-filter]");
    if (filterBtn) {
      const panel = filterBtn.closest(".panel") || document;
      applyFilter(panel, filterBtn.getAttribute("data-filter"));
      return;
    }
    const runProbe = e.target.closest && e.target.closest("[data-run-probe]");
    if (runProbe) {
      e.preventDefault();
      e.stopPropagation();
      const id = runProbe.getAttribute("data-run-probe");
      kickoff("/_smoke/probe/" + id + ".json", "#probe-" + id, id);
      return;
    }
    const probeJson = e.target.closest && e.target.closest("[data-probe-json]");
    if (probeJson) {
      e.preventDefault();
      const id = probeJson.getAttribute("data-probe-json");
      ensureToken().then(function () {
        const posted = probePostOpts(id);
        if (posted.error) {
          showBodyNote(id, posted.error);
          return null;
        }
        return fetch("/_smoke/probe/" + id + ".json", posted.opts);
      })
        .then(function (res) { return res ? res.text() : null; })
        .then(function (text) {
          if (!text) return null;
          const blob = new Blob([text], { type: "application/json" });
          window.open(URL.createObjectURL(blob), "_blank");
          return fetchView();
        })
        .then(function (data) { if (data) applyView(data); });
    }
  });
  document.addEventListener("pointerdown", function (e) {
    const runProbe = e.target.closest && e.target.closest("[data-run-probe]");
    if (runProbe) e.stopPropagation();
  }, true);
  document.addEventListener("submit", function (e) {
    const form = e.target.closest && e.target.closest("form[data-run]");
    if (!form) return;
    e.preventDefault();
    const kind = form.getAttribute("data-run");
    if (kind === "tab") {
      const tab = form.getAttribute("data-tab") || currentId();
      kickoff("/_smoke/tab/" + tab + ".json", "#" + tab);
      return;
    }
    const map = {
      guia: ["/_smoke/guia.json", "#guia"],
      sesion: ["/_smoke/sesion.json", "#sesion"],
      run: ["/_smoke/run.json", "#" + currentId()],
    };
    const pair = map[kind];
    if (pair) kickoff(pair[0], pair[1]);
  });
  fetchView().then(function (data) {
    applyView(data);
    if (data && data.running) startPoll();
  }).catch(function () {});
})();
"""



SCOPE_LABELS = {
    "all": "Todo el contrato",
    "guia": "Guía",
    "sesion": "Sesión",
    "puerta": "Puerta",
    "negocio": "Negocio",
    "infra": "Infra",
}


def meter_stats(result: dict | None, running: bool = False) -> dict:
    """Porcentajes fieles a las filas de la pestaña en curso, no de todo el contrato."""
    data = result or {}
    scope = (data.get("meter_scope") or "all").strip().lower().replace("sesión", "sesion")
    if scope in ("", "run"):
        scope = "all"
    if scope not in SCOPE_LABELS:
        scope = "all"
    scope_label = SCOPE_LABELS[scope]
    rows = [r for r in (data.get("rows") or []) if row_in_tab_scope(r, scope)]
    passed = sum(1 for r in rows if r.get("ok") and not r.get("warn"))
    warned = sum(1 for r in rows if r.get("ok") and r.get("warn"))
    failed = sum(1 for r in rows if not r.get("ok"))
    done = passed + warned + failed
    expected = int(data.get("expected") or 0) or done
    den = max(expected, done, 1)
    pending = max(expected - done, 0)

    def pct(n: int) -> float:
        return round(100.0 * n / den, 1)

    elapsed = data.get("elapsed_s")
    counts = f"{passed} ok · {warned} avisos · {failed} fallos"
    if running:
        tone = "run"
        summary = f"{scope_label} · ejecutando {done}/{expected} · {counts}"
        wait = (
            f"Ejecutando {scope_label}… {done}/{expected}. "
            "La barra cuenta solo esta pestaña; las otras no se mezclan."
        )
    elif not rows:
        tone = "neutral"
        summary = f"{scope_label} · sin datos"
        wait = ""
    elif failed:
        tone = "fail"
        summary = f"{scope_label} · {counts}"
        wait = ""
    elif warned:
        tone = "warn"
        summary = f"{scope_label} · {counts}"
        wait = ""
    else:
        tone = "ok"
        summary = f"{scope_label} · {counts}"
        wait = ""
    if elapsed not in (None, "") and rows:
        summary += f" · {elapsed}s"
    pending_txt = f" · {pending} pendientes" if pending else ""
    label = (
        f"{scope_label} · {passed} ok ({pct(passed)}%) · {warned} avisos ({pct(warned)}%) · "
        f"{failed} fallos ({pct(failed)}%) · {done}/{expected}{pending_txt}"
    )
    return {
        "passed": passed,
        "warned": warned,
        "failed": failed,
        "done": done,
        "expected": expected,
        "pending": pending,
        "ok_pct": pct(passed),
        "warn_pct": pct(warned),
        "fail_pct": pct(failed),
        "pend_pct": pct(pending),
        "tone": tone,
        "summary": summary,
        "label": label,
        "wait": wait,
        "meter_scope": scope,
        "running": running,
        "when": data.get("when") or "todavía no hay una corrida",
    }


def view_payload(result: dict | None, running: bool, focus: str = "#guia") -> dict:
    """JSON para pintar el panel sin recargar la página."""
    stats = meter_stats(result, running)
    empty = "<p class=\"note\">Todavía no hay resultados en esta pestaña. Pulsa Probar esta pestaña.</p>"
    rows = (result or {}).get("rows") or []
    data = result or {}
    return {
        "when": stats["when"],
        "elapsed_s": data.get("elapsed_s"),
        "ok": data.get("ok"),
        "session": data.get("session") or {},
        "html": {
            "puerta": _probes_html(data, "puerta") if rows else empty,
            "negocio": _probes_html(data, "negocio") if rows else empty,
            "infra": _probes_html(data, "infra") if rows else empty,
            "guia": _tutorial_html(data),
            "sesion": _session_html(data),
        },
        **stats,
        "focus": focus,
        "wait": stats.get("wait") or "",
        "meter_scope": stats.get("meter_scope") or "all",
    }


def _meter_html(stats: dict) -> str:
    return (
        f'<div id="smoke-meter" class="meter" aria-hidden="true">'
        f'<i class="seg-ok" style="width:{stats["ok_pct"]}%"></i>'
        f'<i class="seg-warn" style="width:{stats["warn_pct"]}%"></i>'
        f'<i class="seg-fail" style="width:{stats["fail_pct"]}%"></i>'
        f'<i class="seg-pend" style="width:{stats["pend_pct"]}%"></i>'
        f"</div>"
        f'<p id="smoke-meter-legend" class="meter-legend">{html.escape(stats["label"])}</p>'
    )


def render_page(result: dict | None, running: bool, focus: str = "#guia") -> bytes:
    stats = meter_stats(result, running)
    tone = stats["tone"]
    summary = stats["summary"]
    when = stats["when"]
    empty = "<p class=\"note\">Todavía no hay resultados en esta pestaña. Pulsa Probar esta pestaña.</p>"
    rows = (result or {}).get("rows") or []
    puerta = _probes_html(result, "puerta") if rows else empty
    negocio = _probes_html(result, "negocio") if rows else empty
    infra = _probes_html(result, "infra") if rows else empty
    guide = _tutorial_html(result)
    sesion = _session_html(result)
    wait_txt = stats.get("wait") or (
        "Ejecutando las pruebas… la barra y las filas se actualizan aquí, sin recargar."
    )
    wait = (
        f'<p id="smoke-wait">{html.escape(wait_txt)}</p>'
        if running
        else '<p id="smoke-wait" hidden></p>'
    )
    dest = focus if (focus or "").startswith("#") else "#guia"
    refresh = (
        f'<noscript><meta http-equiv="refresh" content="8;url=/_smoke{dest}"></noscript>'
        if running
        else ""
    )
    api_cls = _node_cls(result, "administr", "auth", "salud", "transacc", "caract")
    front_cls = _node_cls(result, "spa")
    redis_cls = _node_cls(result, "redis")
    s3_cls = _node_cls(result, "s3")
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
      <nav class="nav" aria-label="Pestañas">
        <a href="#guia">Guía</a>
        <a href="#sesion">Sesión</a>
        <a href="#puerta">Puerta</a>
        <a href="#negocio">Negocio</a>
        <a href="#infra">Infra</a>
        <a href="#ambiente">Ambiente</a>
      </nav>
      <span id="smoke-pill" class="pill {tone}">{html.escape(summary)}</span>
    </div>
    {_ctx_bar_html(result)}
  </div>
  <main>
    <h1>Cert, tal como corre hoy</h1>
    <p class="sub">
      Empieza por <strong>Firmar token</strong> (o la guía). El JWT queda en este navegador, no en la URL.
      Abre una fila para editar query, cabeceras y —en escrituras— el JSON, y pulsa Probar.
      La barra de progreso nombra la pestaña que está corriendo; no mezcla las otras.
      La corrida cruda está en <a href="/_smoke/json">/_smoke/json</a>.
    </p>
    <div class="btn-row">
      <form method="get" action="/_smoke" data-run="guia">
        <input type="hidden" name="guia" value="1">
        <button type="submit" {disabled}>Hacer la guía</button>
      </form>
      <form method="get" action="/_smoke" data-run="sesion">
        <input type="hidden" name="sesion" value="1">
        <button type="submit" class="ghost" {disabled}>Crear sesión de prueba</button>
      </form>
      <form method="get" action="/_smoke" data-run="run">
        <input type="hidden" name="run" value="1">
        <button type="submit" class="ghost" {disabled}>Correr todo</button>
      </form>
      <a href="https://cpat.cert.digital.gob.cl/">Ir a la app</a>
      <a href="/_smoke/json">JSON de la corrida</a>
      <span id="smoke-when" class="note" style="margin:0">Última corrida: {html.escape(when)}</span>
    </div>
    {wait}
    {_meter_html(stats)}
    <nav class="tabs" aria-label="Procedimientos">
      <a href="#guia">Guía</a>
      <a href="#sesion">Sesión</a>
      <a href="#puerta">Puerta</a>
      <a href="#negocio">Negocio</a>
      <a href="#infra">Infra</a>
      <a href="#ambiente">Ambiente</a>
    </nav>

    <section class="panel is-on" id="guia">
      <h2>Cómo probarlo</h2>
      <p class="sub">
        Ocho pasos. Firmar token (arriba) deja el JWT en este navegador. Un 200 aquí sí significa
        que el flujo se puede ejercer. El servidor no pinta el JWT en el HTML.
      </p>
      {_howto_html()}
      {_tab_run_html("guia", disabled)}
      <div id="rows-guia">{guide}</div>
    </section>

    <section class="panel" id="sesion">
      <h2>Sesión y JWT</h2>
      <p class="sub">
        Cómo se firma el token de prueba. Pulsa Firmar token arriba: queda en el campo, caduca en 15 min.
        Probar esta pestaña pide la ficha (<code>GET /usuarios/{{rut}}</code>) y espera 200.
        El login real de la app sigue siendo ClaveÚnica; esto no la sustituye.
      </p>
      {_tab_run_html("sesion", disabled)}
      <div id="rows-sesion">{sesion}</div>
    </section>

    <section class="panel" id="puerta">
      <h2>Puerta</h2>
      <p class="sub">
        Candado y listados. <strong>Probar esta pestaña</strong> firma si el campo está vacío y se queda aquí.
        Los GET de listado con sesión deben ser <strong>200</strong>. Las filas de escritura
        <strong>no envían</strong> el token: un 401 ahí es candado, no “la firma falló”.
        Si una escritura con sesión nombra campos faltantes, edita el JSON de esa fila y vuelve a Probar.
      </p>
      {_tab_run_html("puerta", disabled)}
      <div class="codes">
        <table>
          <tr><td>200</td><td>Con sesión, la ruta opera. Es el objetivo de Probar en GET.</td></tr>
          <tr><td>400</td><td>Schema. Campos ausentes → FALLO (completa el recuadro JSON). Correo/fechas inválidos → OK, no se escribe.</td></tr>
          <tr><td>401</td><td>Candado: esa fila no envía el token (escrituras). Si un GET de listado da 401 con el campo firmado, ahí sí falló el JWT.</td></tr>
          <tr><td>403</td><td>La sesión llegó; institución o perfil no alcanzan (prueba real: 578 / 1).</td></tr>
          <tr><td>422</td><td>Faltan headers rut / oae / perfil, o no son enteros.</td></tr>
          <tr><td>500</td><td>Excepción del handler. Abre la fila: fundamento y corrección.</td></tr>
        </table>
      </div>
      <div class="filters">
        <button type="button" class="ghost" data-filter="all">Todos</button>
        <button type="button" class="ghost" data-filter="fail">Fallos</button>
        <button type="button" class="ghost" data-filter="warn">Avisos</button>
        <button type="button" class="ghost" data-filter="ok">Ok</button>
      </div>
      <div id="rows-puerta">{puerta}</div>
    </section>

    <section class="panel" id="negocio">
      <h2>Negocio (con sesión)</h2>
      <p class="sub">
        Mismas URLs que el SPA, con JWT + rut/oae/perfil. Un GET 200 confirma que opera.
        En POST/PUT/PATCH el recuadro JSON cubre el formulario: el resultado bueno es un 400 de
        regla de negocio (no un campo ausente) para no escribir en cert.
        Si falla, la fila dice qué pasó, qué campo falta y qué corregir.
      </p>
      {_tab_run_html("negocio", disabled)}
      <div class="filters">
        <button type="button" class="ghost" data-filter="all">Todos</button>
        <button type="button" class="ghost" data-filter="fail">Fallos</button>
        <button type="button" class="ghost" data-filter="warn">Avisos</button>
        <button type="button" class="ghost" data-filter="ok">Ok</button>
      </div>
      <div id="rows-negocio">{negocio}</div>
    </section>

    <section class="panel" id="infra">
      <h2>Infra</h2>
      <p class="sub">Redis, workers RQ, IRSA y el bucket. No llevan JWT.</p>
      {_tab_run_html("infra", disabled)}
      <div id="rows-infra">{infra}</div>
    </section>

    <section class="panel" id="ambiente">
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
                <div class="node new{front_cls}"><strong>/</strong><span>frontend nginx · /auth/callback</span></div>
              </div>
            </div>
            <div class="vbar"></div>
            <div class="node new{api_cls}"><strong>backend · un Flask</strong><span>modules/ del negocio + autenticacion · misma imagen que workers</span></div>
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
            <tr><td>Auth</td><td>MS autenticacion en devel</td><td class="now">GET /oauth · /callback/claveunica · POST /refresh</td><td>Módulo autenticacion. El SPA no canjea code. /auth/local es 404.</td></tr>
            <tr><td>API</td><td>6 imágenes :8443</td><td class="now">cpat-api :8000</td><td>URLs internas http://cpat-api:8000. Mismos paths de negocio.</td></tr>
            <tr><td>Front</td><td class="drop">bucket + sync</td><td class="now">nginx en el clúster</td><td>/auth/callback es Vue. /callback/claveunica es el API.</td></tr>
            <tr><td>Workers</td><td>imagen por módulo</td><td class="now">4 releases, misma imagen</td><td>WORKER_MODULE + cola. Chart worker, sondas exec.</td></tr>
            <tr><td>DB</td><td>Aurora</td><td class="now">RDS 15 · cpat.*</td><td>No se reescribió el modelo. Perfiles 1/2/3/4/6/7.</td></tr>
            <tr><td>S3</td><td>varios buckets</td><td class="now">un bucket + prefijos</td><td>SA cpat-api → rol cpat-cert-api-s3. Env vacío no aplica default.</td></tr>
            <tr><td>TLS</td><td>HTTPS en cada MS</td><td class="now">TLS en el ALB, HTTP en el pod</td><td>FORCE_HTTPS=false o /health no queda Ready.</td></tr>
          </tbody>
        </table>
      </div>

    <h2>Qué se unificó en el código</h2>
      <p class="sub">
        El negocio no se reescribió. Se juntó el empaquetado para que un desarrollador
        pegue los mismos paths que ya conoce, contra un solo proceso.
      </p>
      <div class="cards">
        <article class="card">
          <h3>Un proceso, seis módulos</h3>
          <p><code>backend</code> registra los blueprints de administración, auditoría, caracterización, contenidos, reportes, transacciones y autenticación. Gunicorn :8000. Las variables <code>CARACTERIZACION_URL</code> y hermanas apuntan a <code>http://cpat-api:8000</code>.</p>
          <div class="pair"><div class="was">6 imágenes · :8443</div><div class="is">ECR cpat-cert-api · un tag para API, workers y smoke</div></div>
        </article>
        <article class="card">
          <h3>Auth (módulo autenticacion)</h3>
          <ul>
            <li><code>GET /oauth</code> — redirige a ClaveÚnica.</li>
            <li><code>GET /callback/claveunica</code> — canje del code, JWT, redirect al SPA.</li>
            <li><code>POST /refresh</code> — refresh JWT → {access_token}.</li>
            <li><code>POST /auth/local</code> — 404 en cert (solo laptop).</li>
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
          <p><code>python -m backend.worker</code>. Tokens <code>__WORKER_*__</code> por sed.</p>
        </article>
      </div>

    <h2>Cómo pegarle</h2>
      <p class="sub">Copia el curl de un flujo arriba. Contra el host público usa el mismo path; el ALB enruta. Contra el clúster: cpat-api:8000 y frontend.</p>
      <div class="tree">cpat.cert.digital.gob.cl
│
├── 15  /_smoke*                         este panel
├── 20  /health /ready /docs /openapi.json
│       /oauth /callback/claveunica /refresh /auth/local
│       /usuarios /instituciones /perfiles /periodos
│       /estado-periodo /estado-cumplimiento /grupos
│       /carga-masiva /tareas-programadas /envio_notificacion
│       /transacciones /auditoria /caracterizacion
│       /integracion /superset /contenidos /ayuda /reports
│       /proceso                         → cpat-api:8000
└── 100 /                                → frontend
        /auth/callback  (SPA, ?token=&rut=)
        /home /records /management /auth/error
</div>
      <h3 style="margin-top:1.25rem">Login</h3>
      <div class="steps">
        <div class="step"><b>1</b><p>SPA → GET /oauth (API).</p></div>
        <div class="step"><b>2</b><p>ClaveÚnica vuelve a GET /callback/claveunica (API, order 20).</p></div>
        <div class="step"><b>3</b><p>El API emite JWT y redirige a /auth/callback?token=&rut=.</p></div>
        <div class="step"><b>4</b><p>El SPA guarda token y rut.</p></div>
        <div class="step"><b>5</b><p>Las llamadas llevan Bearer + rut/oae/perfil.</p></div>
      </div>
      <p class="note">JSON crudo de la última corrida: <a href="/_smoke/json">/_smoke/json</a>. Redis interno: redis:6379.</p>
    </section>
  </main>
  <script>
    {JS}
  </script>
</body>
</html>
"""
    return page.encode("utf-8")
