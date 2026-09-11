"""Informe visual del contrato cert: arquitectura, refactor y chequeos vivos."""

from __future__ import annotations

import html

CSS = """
:root {
  --ink: #1a1a1a;
  --muted: #555;
  --line: #d8d6d0;
  --paper: #fff;
  --bg: #f4f4f1;
  --navy: #16324f;
  --navy-2: #1f4a73;
  --ok: #0d6b3a;
  --fail: #a32020;
  --drop: #7a3b3b;
  --keep: #3d5a45;
  --radius: 8px;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  font-family: ui-sans-serif, system-ui, sans-serif;
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  line-height: 1.45;
}
a { color: #0b4f8a; }
button {
  background: var(--ink);
  color: #fff;
  border: 0;
  padding: .55rem 1rem;
  cursor: pointer;
  border-radius: var(--radius);
  font: inherit;
  height: 2.35rem;
}
button:disabled { opacity: .5; cursor: wait; }
.btn-row { display: flex; flex-wrap: wrap; align-items: center; gap: .75rem; }
.top {
  position: sticky; top: 0; z-index: 20;
  background: rgba(244,244,241,.96);
  border-bottom: 1px solid var(--line);
  backdrop-filter: blur(8px);
}
.top-inner {
  max-width: 1120px; margin: 0 auto;
  padding: .7rem 1.25rem;
  display: flex; flex-wrap: wrap; gap: .65rem 1rem;
  align-items: center; justify-content: space-between;
}
.brand { font-weight: 650; font-size: .95rem; }
.nav { display: flex; flex-wrap: wrap; gap: .35rem; }
.nav a {
  text-decoration: none;
  color: var(--muted);
  padding: .35rem .65rem;
  border-radius: 6px;
  font-size: .86rem;
}
.nav a:hover, .nav a[aria-current="location"] {
  color: var(--ink);
  background: #e8e6e0;
}
.pill {
  font-size: .82rem; font-weight: 650;
  padding: .25rem .65rem; border-radius: 999px;
  background: #e8e6e0; color: var(--muted);
}
.pill.ok { background: #e3f3ea; color: var(--ok); }
.pill.fail { background: #f8e4e4; color: var(--fail); }
main { max-width: 1120px; margin: 0 auto; padding: 1.5rem 1.25rem 4rem; }
h1 { font-size: 1.55rem; font-weight: 650; margin: 0 0 .35rem; }
h2 { font-size: 1.2rem; margin: 0 0 .5rem; }
h3 { font-size: 1rem; margin: 0 0 .45rem; }
.sub { color: var(--muted); margin: 0 0 1.1rem; max-width: 70ch; }
section { margin: 2.25rem 0 0; scroll-margin-top: 4.2rem; }
.lead {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: 1rem 1.1rem;
  margin: 0 0 1.25rem;
}
.lead summary { cursor: pointer; font-weight: 600; }
.lead p { margin: .6rem 0 0; color: var(--muted); }
.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}
.stack-card {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: 1rem;
  min-width: 0;
}
.stack-card.now { border-color: var(--navy); box-shadow: inset 3px 0 0 var(--navy); }
.stack-card header {
  display: flex; justify-content: space-between; align-items: baseline;
  margin-bottom: .75rem; gap: .5rem;
}
.kicker {
  font-size: .72rem; letter-spacing: .04em; text-transform: uppercase;
  color: var(--muted); font-weight: 650;
}
.flow { display: flex; flex-direction: column; align-items: stretch; gap: 0; }
.node {
  border: 1px solid var(--line);
  border-radius: 6px;
  padding: .45rem .65rem;
  background: #fafaf8;
  font-size: .86rem;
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
.vbar {
  width: 2px; height: 12px; background: var(--line);
  margin: 0 auto;
}
.split { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: .5rem; margin-top: .15rem; }
.order {
  font-size: .7rem; font-weight: 700; letter-spacing: .04em;
  text-transform: uppercase; color: var(--navy); margin: 0 0 .25rem;
}
.ms-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: .35rem;
  margin-top: .35rem;
}
.caption { color: var(--muted); font-size: .82rem; margin: .75rem 0 0; }
.legend { display: flex; flex-wrap: wrap; gap: .6rem 1rem; font-size: .8rem; color: var(--muted); margin: 0 0 1rem; }
.swatch { display: inline-block; width: .7rem; height: .7rem; border-radius: 2px; margin-right: .3rem; vertical-align: -1px; }
.cmp { width: 100%; border-collapse: collapse; background: var(--paper); font-size: .88rem; }
.cmp th, .cmp td { text-align: left; padding: .6rem .7rem; border-bottom: 1px solid var(--line); vertical-align: top; }
.cmp th {
  font-size: .72rem; text-transform: uppercase; letter-spacing: .04em;
  color: var(--muted); background: #fafaf8; position: sticky; top: 3.4rem;
}
.cmp td.drop { color: var(--drop); }
.cmp td.now { color: var(--navy); font-weight: 600; }
.cards { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.card {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: 1rem 1.05rem 1.05rem;
}
.card h3 { margin-bottom: .35rem; }
.card p, .card li { font-size: .9rem; }
.card ol, .card ul { margin: .4rem 0 0; padding-left: 1.15rem; }
.card .pair { display: grid; grid-template-columns: 1fr 1fr; gap: .5rem; margin-top: .55rem; }
.pair .was, .pair .is {
  border-radius: 6px; padding: .5rem .6rem; font-size: .82rem;
}
.was { background: #f6ecec; color: var(--drop); }
.is { background: #eaf1f8; color: var(--navy); }
.tree {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: 1rem 1.1rem;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: .8rem;
  line-height: 1.55;
  overflow-x: auto;
  white-space: pre;
}
.steps { display: grid; grid-template-columns: repeat(5, 1fr); gap: .5rem; }
.step {
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: .7rem .7rem .8rem;
}
.step b { display: block; font-size: .72rem; color: var(--navy); margin-bottom: .25rem; }
.step p { margin: 0; font-size: .82rem; color: var(--muted); }
.hint {
  display: inline-flex; align-items: center; justify-content: center;
  width: 1.05rem; height: 1.05rem; border-radius: 50%;
  border: 1px solid var(--line); color: var(--muted);
  font-size: .72rem; font-weight: 700; cursor: help;
  text-decoration: none; background: var(--paper);
}
.meter { height: 8px; background: #e8e6e0; border-radius: 99px; overflow: hidden; margin: .4rem 0 1rem; max-width: 22rem; }
.meter i { display: block; height: 100%; background: var(--ok); }
.meter.fail i { background: var(--fail); }
.check-table { width: 100%; border-collapse: collapse; background: var(--paper); }
.ghead td {
  background: #f0eee8; font-size: .75rem; font-weight: 700;
  letter-spacing: .04em; text-transform: uppercase; color: var(--muted);
  padding: .45rem .7rem;
}
.check-table th, .check-table td {
  text-align: left; padding: .5rem .7rem; border-bottom: 1px solid var(--line);
  vertical-align: top; font-size: .9rem;
}
.keep-list, .drop-list { margin: .35rem 0 0; padding-left: 1.1rem; font-size: .88rem; }
.note { font-size: .82rem; color: var(--muted); margin: .75rem 0 0; }
@media (max-width: 860px) {
  .grid-2, .cards, .split, .steps, .card .pair { grid-template-columns: 1fr; }
  .cmp th { position: static; }
}
"""

GROUPS = (
    ("API interno · cpat-api:8000", lambda n: n.startswith("api-int")),
    ("Front interno · frontend", lambda n: n.startswith("front-int")),
    ("Redis y workers RQ", lambda n: n.startswith("redis")),
    ("Identidad IAM y S3", lambda n: n.startswith("sts") or n.startswith("s3")),
    ("ALB · API público", lambda n: n.startswith("alb-api")),
    ("ALB · SPA público", lambda n: n.startswith("alb-spa")),
)


def _node_cls(result: dict | None, *needles: str) -> str:
    if not result:
        return ""
    matched = [
        row
        for row in result["rows"]
        if any(needle in row["name"].lower() for needle in needles)
    ]
    if not matched:
        return ""
    return " is-ok" if all(row["ok"] for row in matched) else " is-fail"


def _grouped_table(result: dict) -> str:
    used: set[int] = set()
    chunks: list[str] = []
    rows = result["rows"]
    for title, pred in GROUPS:
        idxs = [i for i, row in enumerate(rows) if pred(row["name"])]
        if not idxs:
            continue
        used.update(idxs)
        chunks.append(
            f'<tr class="ghead"><td colspan="3">{html.escape(title)}</td></tr>'
        )
        for i in idxs:
            chunks.append(_row_html(rows[i]))
    leftover = [i for i in range(len(rows)) if i not in used]
    if leftover:
        chunks.append('<tr class="ghead"><td colspan="3">Otros</td></tr>')
        for i in leftover:
            chunks.append(_row_html(rows[i]))
    return "".join(chunks)


def _row_html(row: dict) -> str:
    mark = "OK" if row["ok"] else "FALLO"
    color = "var(--ok)" if row["ok"] else "var(--fail)"
    return (
        "<tr>"
        f'<td style="color:{color};font-weight:600;width:5rem">{mark}</td>'
        f"<td>{html.escape(row['name'])}</td>"
        f'<td style="color:var(--muted)">{html.escape(row["detail"])}</td>'
        "</tr>"
    )


def render_page(result: dict | None, running: bool) -> bytes:
    if not result:
        tone = "neutral"
        summary = "sin datos"
        when = "todavía no hay una corrida"
        pct = 0
        table = (
            "<p>Todavía no hay una corrida. Pulsa Correr ahora o espera unos segundos "
            "al arranque del pod.</p>"
        )
        failed = 0
        passed = 0
    else:
        tone = "ok" if result["ok"] else "fail"
        summary = (
            f"{result['passed']} ok · {result['failed']} fallos · {result['elapsed_s']}s"
        )
        when = result["when"]
        total = max(result["passed"] + result["failed"], 1)
        pct = int(100 * result["passed"] / total)
        failed = result["failed"]
        passed = result["passed"]
        table = (
            '<table class="check-table"><thead><tr><th></th><th>Chequeo</th>'
            "<th>Detalle</th></tr></thead><tbody>"
            f"{_grouped_table(result)}</tbody></table>"
        )

    wait = (
        "<p>Ejecutando el contrato… la página se recarga sola en unos segundos.</p>"
        if running
        else ""
    )
    refresh = '<meta http-equiv="refresh" content="4">' if running else ""
    api_cls = _node_cls(result, "api-int")
    front_cls = _node_cls(result, "front-int")
    redis_cls = _node_cls(result, "redis")
    s3_cls = _node_cls(result, "sts", "s3")
    meter_cls = "meter fail" if failed else "meter"

    page = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {refresh}
  <title>CPAT cert · contrato y arquitectura</title>
  <style>{CSS}</style>
</head>
<body>
  <div class="top">
    <div class="top-inner">
      <div class="brand">CPAT cert · cpat.cert.digital.gob.cl</div>
      <nav class="nav" aria-label="Secciones del panel">
        <a href="#arquitectura">Arquitectura</a>
        <a href="#refactor">Qué se refactorizó</a>
        <a href="#trafico">Cómo entra el tráfico</a>
        <a href="#contrato">Contrato vivo</a>
      </nav>
      <span class="pill {tone}">{html.escape(summary)}</span>
    </div>
  </div>
  <main>
    <h1>Panel del ambiente cert</h1>
    <p class="sub">
      Mapa de lo que cambió respecto de devel/prod, el detalle de lo refactorizado,
      y el contrato que este pod acaba de correr contra el clúster.
    </p>
    <div class="btn-row">
      <form method="get" action="/_smoke">
        <input type="hidden" name="run" value="1">
        <button type="submit" {"disabled" if running else ""}>Correr ahora</button>
      </form>
      <a href="https://cpat.cert.digital.gob.cl/">Ir a la app</a>
      <span class="note" style="margin:0">Última corrida: {html.escape(when)}</span>
    </div>
    {wait}
    <div class="{meter_cls}" aria-hidden="true"><i style="width:{pct}%"></i></div>

    <details class="lead">
      <summary>Qué es este panel</summary>
      <p>
        No es la aplicación CPAT. Es el informe del ambiente: un host, un ALB,
        un proceso de API, el front en el clúster, Redis, cuatro workers y un bucket S3.
        La corrida de esta página es <strong>in-cluster</strong> (servicio a servicio).
        El workflow de GitHub también corre el contrato público contra el ALB.
      </p>
    </details>

    <section id="arquitectura">
      <h2>Arquitectura: devel/prod frente a este cert</h2>
      <p class="sub">
        Devel y prod siguen el borde histórico (CloudFront, API Gateway, Lambdas, un NLB
        por microservicio, front en S3). Cert no lo copia. Tampoco desplegó Envoy ni
        <code>auth-service</code>: ese diseño quedó en documentos viejos y no es este ambiente.
      </p>
      <p class="legend">
        <span><i class="swatch" style="background:#f6ecec;border:1px solid #e3c8c8"></i>Eliminado</span>
        <span><i class="swatch" style="background:#eef5f0;border:1px solid #c5d9cc"></i>Se mantiene el concepto</span>
        <span><i class="swatch" style="background:#eaf1f8;border:1px solid #b7c9dc"></i>Nuevo en cert</span>
        <span><i class="swatch" style="background:#16324f"></i>Borde TLS de cert</span>
      </p>
      <div class="grid-2">
        <article class="stack-card">
          <header>
            <div>
              <div class="kicker">Antes</div>
              <h3>Devel / prod</h3>
            </div>
            <span class="kicker">varios hops</span>
          </header>
          <div class="flow">
            <div class="node">Internet · usuario</div>
            <div class="vbar"></div>
            <div class="node drop"><strong>CloudFront</strong><span>distribución + ACM us-east-1</span></div>
            <div class="vbar"></div>
            <div class="node drop"><strong>API Gateway REST</strong><span>un NLB interno por módulo detrás</span></div>
            <div class="vbar"></div>
            <div class="node drop"><strong>3 Lambdas de auth</strong><span>authorizer · token · refresh</span></div>
            <div class="vbar"></div>
            <div class="node drop"><strong>6 NLB internos</strong><span>administracion, auditoria, caracterizacion, contenidos, reportes, transacciones</span></div>
            <div class="vbar"></div>
            <div class="node keep"><strong>6 microservicios Flask :8443</strong></div>
            <div class="ms-grid">
              <div class="node">administracion</div>
              <div class="node">auditoria</div>
              <div class="node">caracterizacion</div>
              <div class="node">contenidos</div>
              <div class="node">reportes</div>
              <div class="node">transacciones</div>
            </div>
            <div class="vbar"></div>
            <div class="node drop"><strong>Front por S3 sync</strong><span>aws s3 sync · CloudFront</span></div>
            <div class="vbar"></div>
            <div class="node keep"><strong>Aurora / Postgres · Redis · varios buckets S3</strong></div>
          </div>
          <p class="caption">
            Cada módulo era imagen, Service LoadBalancer, IRSA y pipeline propios.
            El front no vivía en el clúster.
          </p>
        </article>
        <article class="stack-card now">
          <header>
            <div>
              <div class="kicker">Ahora · este cluster</div>
              <h3>Cert · eks-cpat-cert-2026</h3>
            </div>
            <span class="kicker">ns cpat-cert</span>
          </header>
          <div class="flow">
            <div class="node">Internet · usuario</div>
            <div class="vbar"></div>
            <div class="node new"><strong>Route 53</strong><span>cpat.cert.digital.gob.cl</span></div>
            <div class="vbar"></div>
            <div class="node alb"><strong>ALB · TLS ACM us-west-2</strong><span>IngressClass cpat-cert-external · group cpat-cert</span></div>
            <div class="split">
              <div>
                <div class="order">order 15</div>
                <div class="node new"><strong>/_smoke</strong><span>este panel · cpat-smoke</span></div>
              </div>
              <div>
                <div class="order">order 20</div>
                <div class="node new{api_cls}"><strong>paths de API</strong><span>cpat-api :8000</span></div>
              </div>
              <div>
                <div class="order">order 100</div>
                <div class="node new{front_cls}"><strong>/  SPA</strong><span>frontend nginx · callback</span></div>
              </div>
            </div>
            <div class="vbar"></div>
            <div class="node new{api_cls}"><strong>Un proceso Flask · cpat_api</strong><span>modules/ del negocio, misma imagen que workers y smoke</span></div>
            <div class="vbar"></div>
            <div class="split">
              <div class="node keep"><strong>RDS Postgres 15</strong><span>plano, no Aurora</span></div>
              <div class="node keep{redis_cls}"><strong>Redis</strong><span>4 colas RQ</span></div>
              <div class="node new{s3_cls}"><strong>S3 un bucket</strong><span>bucket-cpat-cert + prefijos</span></div>
            </div>
          </div>
          <p class="caption">
            El borde verde o rojo en API / front / Redis / S3 copia el resultado de la última corrida de esta página.
          </p>
        </article>
      </div>

      <h3 style="margin-top:1.5rem">Qué pieza cambió</h3>
      <div style="overflow-x:auto">
        <table class="cmp">
          <thead>
            <tr>
              <th>Pieza</th>
              <th>Devel / prod</th>
              <th>Cert (este ambiente)</th>
              <th>Por qué</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Dominio</td>
              <td>cpat.devel.digital.gob.cl · cpat.gob.cl</td>
              <td class="now">cpat.cert.digital.gob.cl</td>
              <td>Un host. Sin app.*</td>
            </tr>
            <tr>
              <td>Borde público</td>
              <td class="drop">CloudFront → API Gateway → 6 NLB</td>
              <td class="now">Route 53 → ALB Ingress</td>
              <td>Menos hops, TLS en el ALB, path routing en Kubernetes</td>
            </tr>
            <tr>
              <td>Envoy / WAF / CloudFront</td>
              <td class="drop">CF sí · WAF no en devel</td>
              <td class="now">No se despliegan</td>
              <td>Decisión de cert: el ALB basta. No reabrir helm/envoy</td>
            </tr>
            <tr>
              <td>Auth</td>
              <td class="drop">3 Lambdas (y un diseño con auth-service que no se usó aquí)</td>
              <td class="now">cpat_api/auth.py en el monolito</td>
              <td>Login, refresh y verify en el mismo proceso que el negocio</td>
            </tr>
            <tr>
              <td>API de negocio</td>
              <td>6 Deployments, 6 imágenes, puertos 8443</td>
              <td class="now">1 Deployment cpat-api :8000</td>
              <td>Los paths se conservan; las URLs internas apuntan a sí mismas</td>
            </tr>
            <tr>
              <td>Front</td>
              <td class="drop">S3 + sync artesanal</td>
              <td class="now">nginx en el clúster, Helm frontend</td>
              <td>Mismo dominio, catch-all / para el SPA</td>
            </tr>
            <tr>
              <td>Workers</td>
              <td>4 workers, imagen por módulo</td>
              <td class="now">4 releases, misma imagen cpat-cert-api</td>
              <td>python -m cpat_api.worker · colas con los mismos nombres</td>
            </tr>
            <tr>
              <td>Base de datos</td>
              <td>Aurora PostgreSQL</td>
              <td class="now">RDS PostgreSQL 15 plano · schema cpat.*</td>
              <td>Simplificado; el modelo de datos no se reescribió</td>
            </tr>
            <tr>
              <td>S3</td>
              <td>Varios buckets de dominio</td>
              <td class="now">bucket-cpat-cert con prefijos</td>
              <td>cargas, documentos, errores, plantillas, reports, transacciones, versiones</td>
            </tr>
            <tr>
              <td>IAM hacia S3</td>
              <td>IRSA por microservicio</td>
              <td class="now">SA cpat-api → rol cpat-cert-api-s3</td>
              <td>API, workers y smoke reusan la misma cuenta</td>
            </tr>
            <tr>
              <td>Red</td>
              <td>VPC propia del producto</td>
              <td class="now">VPC compartida 10.78.0.0/16</td>
              <td>La red la pone el administrador; el producto no crea VPC</td>
            </tr>
            <tr>
              <td>TLS interno</td>
              <td>HTTPS :8443 en cada MS</td>
              <td class="now">HTTP en el pod; TLS termina en el ALB</td>
              <td>FORCE_HTTPS=false: si no, Talisman rompe /health</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="note">
        VPC <code>vpc-0e48a9e149f08872b</code> · cuenta cert · región us-west-2 ·
        Ingress group <code>cpat-cert</code> · ACM en el ALB.
        Redis Helm en el namespace de la app, servicio <code>redis:6379</code>.
      </p>
    </section>

    <section id="refactor">
      <h2>Qué se refactorizó, con detalle</h2>
      <p class="sub">
        El negocio (periodos, auditoría, caracterización, reportes, transacciones, contenidos)
        no se reescribió. Se juntó el empaquetado, se cambió el borde y se hizo explícito
        lo que en devel estaba repartido en seis repos.
      </p>
      <div class="cards">
        <article class="card">
          <h3>1. De seis APIs a un proceso</h3>
          <p>
            En devel cada módulo era un servicio. En cert el paquete <code>cpat_api</code>
            monta esos módulos en un solo Flask. Gunicorn escucha :8000.
            Las variables <code>CARACTERIZACION_URL</code>, <code>CONTENIDOS_URL</code>,
            <code>TRANSACCIONES_URL</code>, <code>REPORTES_URL</code> y las de periodos
            apuntan a <code>http://cpat-api:8000</code>: el proceso se llama a sí mismo
            por ClusterIP, no a seis DNS.
          </p>
          <div class="pair">
            <div class="was">6 imágenes · 6 NLB · :8443</div>
            <div class="is">1 imagen ECR cpat-cert-api · tag único para API, workers y smoke</div>
          </div>
        </article>
        <article class="card">
          <h3>2. Auth dentro del monolito</h3>
          <p>
            Devel: API Gateway + Lambdas. Hubo un plano con Envoy <code>ext_authz</code>
            y <code>cpat-ms-auth-service</code> que <strong>no corre en este clúster</strong>.
          </p>
          <ul>
            <li><code>POST /auth/login</code> — el SPA manda <code>code</code> y <code>state</code>; el API canjea con ClaveÚnica usando el mismo <code>redirect_uri</code> y emite JWT Flask.</li>
            <li><code>POST /auth/refresh</code> — reemite aunque el access haya vencido (<code>decode_token(..., allow_expired=True)</code>).</li>
            <li><code>GET /auth/verify</code> — queda por compatibilidad de headers rut / oae / perfil.</li>
            <li><code>POST /auth/local</code> — 404 en cert. Solo existe en local/devel.</li>
          </ul>
        </article>
        <article class="card">
          <h3>3. Un host, tres Ingress, un ALB</h3>
          <p>
            Los tres Ingress comparten <code>group.name = cpat-cert</code>.
            Si dos Prefix se pisan, gana el <code>group.order</code> más bajo
            <a class="hint" href="#trafico" title="Número más bajo gana. Front en 100 no puede ir en 10 con /: taparía /health y el callback.">?</a>.
          </p>
          <ul>
            <li>15 — <code>/_smoke</code> este panel.</li>
            <li>20 — paths de API listados uno a uno (Prefix). No hay un Prefix <code>/auth</code> que robe el resto.</li>
            <li>100 — <code>/</code> el SPA, incluida <code>/callback/claveunica</code>.</li>
          </ul>
          <p>
            El Ingress del API <strong>no</strong> publica <code>/callback</code>.
            Si se publica, ClaveÚnica deja de pintar la página Vue y el login se rompe.
          </p>
        </article>
        <article class="card">
          <h3>4. Front en el clúster</h3>
          <p>
            Devel/prod: estático en S3. Cert: imagen nginx (Nuxt generate),
            Helm <code>frontend</code>, ClusterIP, catch-all <code>/</code>.
            Hay página <code>/callback/claveunica</code> en el SPA: hidrata sessionStorage
            y llama <code>POST /auth/login</code>. La página de error no cierra la sesión sola.
          </p>
        </article>
        <article class="card">
          <h3>5. S3 e IRSA</h3>
          <p>
            Un bucket, prefijos de carpeta. ServiceAccount <code>cpat-api</code> con
            <code>eks.amazonaws.com/role-arn</code> del rol <code>cpat-cert-api-s3</code>.
            Workers y smoke reusan esa SA. Sin eso, boto3 revienta con <code>NoCredentialsError</code>.
          </p>
          <p>
            Prefijos vivos: cargas, documentos, errores, plantillas, reports, transacciones, versiones.
            <code>S3_BUCKET_PREFIX=documentos</code> · <code>S3_UPLOAD_PATH_PA=respaldos</code>.
            Un env <code>""</code> no aplica el default del código: hay que escribir el valor.
          </p>
        </article>
        <article class="card">
          <h3>6. Workers RQ</h3>
          <p>Cuatro releases, misma imagen, comando <code>python -m cpat_api.worker</code>.</p>
          <ul>
            <li>administracion → cola <code>administracion_process</code></li>
            <li>auditoria → <code>auditoria</code></li>
            <li>caracterizacion → <code>rnt_integracion</code></li>
            <li>reporte → <code>reportes</code></li>
          </ul>
          <p>
            Los huecos <code>__WORKER_NAME__</code>, <code>__WORKER_MODULE__</code>,
            <code>__QUEUE_NAME__</code> los llena <code>sed</code> en el workflow, no GitHub.
            Un token de Environment vacío deja el módulo en blanco y el pod entra en CrashLoop.
            Chart: copia <code>worker-chart</code> antes de que <code>install-chart</code> aplaste el chart con las sondas HTTP de la API.
            Sondas del worker: <code>exec true</code> (RQ no escucha HTTP).
          </p>
        </article>
        <article class="card">
          <h3>7. Helm, tokens y DNS</h3>
          <p>
            Values en este repo; chart común de infra. <code>#{{NOMBRE}}#</code> lo rellena
            el Environment <code>cert</code>. Si la Variable no existe, el campo queda vacío
            y el job puede seguir: por eso lo que no es secreto va escrito en el YAML
            (callback, Redis, bucket, URLs internas).
          </p>
          <p>
            El workflow hace UPSERT del A-record al hostname del Ingress.
            Un apply de Route53 con el alias del NLB viejo pisa ese registro.
          </p>
        </article>
        <article class="card">
          <h3>8. Qué no se tocó (a propósito)</h3>
          <ul class="keep-list">
            <li>Schema <code>cpat.*</code> y el modelo de perfiles (ids 1 admin, 2 CTD, 3 autoridad, 4 editor, 6/7 invitados).</li>
            <li>Nombres de colas RQ y el contrato de paths del front.</li>
            <li>ClaveÚnica como IdP. El redirect registrado es <code>https://cpat.cert.digital.gob.cl/callback/claveunica</code>.</li>
            <li>RNT, correo y gestor de código: claves vacías a propósito; no se inventaron secretos.</li>
          </ul>
        </article>
      </div>
    </section>

    <section id="trafico">
      <h2>Cómo entra el tráfico en este host</h2>
      <p class="sub">
        El ALB no “adivina” el microservicio: cada Prefix está declarado.
        Flask JWT puede responder texto plano con <code>Content-Type: text/html</code>;
        eso no es el SPA. El contrato solo trata como SPA un cuerpo que empieza por
        <code>&lt;!DOCTYPE html&gt;</code> o <code>&lt;html</code>.
      </p>
      <div class="tree">cpat.cert.digital.gob.cl    ALB  group cpat-cert
│
├── order 15   /_smoke*                 →  cpat-smoke :8000     este panel
│
├── order 20   /health /ready /docs
│              /auth/login|refresh|verify|local
│              /token /oauth
│              /instituciones /usuarios /perfiles /periodos
│              /estado-periodo /estado-cumplimiento
│              /contenidos /caracterizacion /ayuda /reports
│              /transacciones /auditoria /grupos
│              /carga-masiva /tareas-programadas
│              /integracion /superset /proceso /envio_notificacion
│                                           →  cpat-api :8000
│
└── order 100  /                        →  frontend :80
               incluye /callback/claveunica  (SPA, no el API)
</div>

      <h3 style="margin-top:1.35rem">Login ClaveÚnica (cinco pasos)</h3>
      <div class="steps">
        <div class="step"><b>1 · App</b><p>El SPA manda a ClaveÚnica con redirect_uri /callback/claveunica.</p></div>
        <div class="step"><b>2 · Vuelta</b><p>ClaveÚnica pega en el ALB. Order 100: pinta la página Vue, no Flask.</p></div>
        <div class="step"><b>3 · Canje</b><p>La página hace POST /auth/login {{code, state}} al API (order 20).</p></div>
        <div class="step"><b>4 · Token</b><p>El API canjea el code con el mismo redirect_uri y emite JWT.</p></div>
        <div class="step"><b>5 · Sesión</b><p>El SPA guarda token y rut. Las llamadas de negocio van con Authorization.</p></div>
      </div>
      <p class="note">
        Dentro del pod el API habla HTTP. El ALB termina TLS. Health y Ready tienen que
        ser HTTP 200: si Talisman redirige a HTTPS, el pod no queda Ready.
      </p>
      <h3 style="margin-top:1.35rem">Nombres internos que usa este pod</h3>
      <ul>
        <li><code>http://cpat-api:8000</code> — API</li>
        <li><code>http://frontend</code> — SPA</li>
        <li><code>redis:6379</code> — colas y cache</li>
        <li>STS + S3 con el rol asumido por la ServiceAccount</li>
      </ul>
    </section>

    <section id="contrato">
      <h2>Contrato vivo</h2>
      <p class="sub">
        {passed} chequeos en verde y {failed} en rojo. Un fallo aquí es un desvío
        del diseño de cert (ruta comida por el SPA, Redis sin workers, IRSA ausente, etc.).
      </p>
      {table}
    </section>
  </main>
  <script>
    (function () {{
      const links = document.querySelectorAll(".nav a");
      function mark() {{
        const id = (location.hash || "#arquitectura").slice(1);
        links.forEach((a) => {{
          const on = a.getAttribute("href") === "#" + id;
          a.setAttribute("aria-current", on ? "location" : "false");
        }});
      }}
      addEventListener("hashchange", mark);
      mark();
    }})();
  </script>
</body>
</html>
"""
    return page.encode("utf-8")
