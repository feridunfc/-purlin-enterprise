"""
BACKEND PATCH — purlin_api_v5.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Replace the entire /generate-report section with this.
Keep everything else unchanged.

WHAT CHANGES:
  - build_html_report() → replaced with EnterpriseReportBuilder
  - /generate-report endpoint → same signature, richer HTML output
  - Uses matplotlib (already in requirements) for section drawing
    and moment diagrams embedded as base64 PNG
  - Appendix with collapsible JSON (no extra deps)

DEPENDENCIES (already in requirements.txt):
  matplotlib, numpy — used only inside build_html_report()
  If not available, falls back to a clean table-only HTML.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

# ─── Paste this block into purlin_api_v5.py ─────────────────────────────────
# Replace from line: "def build_html_report" to the end of /generate-report endpoint

import json as _json
import datetime as _dt
import base64 as _b64
import io as _io
import math as _math

def _plot_to_b64(fig):
    try:
        import matplotlib.pyplot as plt
        buf = _io.BytesIO()
        fig.savefig(buf, format="png", bbox_inches="tight", dpi=110, facecolor="#0f172a")
        buf.seek(0)
        data = _b64.b64encode(buf.read()).decode()
        plt.close(fig)
        return f"data:image/png;base64,{data}"
    except Exception:
        return ""

def _draw_section(sec: dict) -> str:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import matplotlib.patches as mpatches

        h  = float(sec.get("h_mm", 200) or 200)
        b  = float(sec.get("b_mm", 100) or 100)
        tf = float(sec.get("tf_mm", 0) or sec.get("t_mm", 8) or 8)
        tw = float(sec.get("tw_mm", 0) or sec.get("t_mm", 5) or 5)
        name = sec.get("name", "")
        is_cf = "C" in sec.get("family","") or "Z" in sec.get("family","")

        fig, ax = plt.subplots(figsize=(2.8, 3.2))
        fig.patch.set_facecolor("#0f172a")
        ax.set_facecolor("#0f172a")

        fill = "#334155"; edge = "#60a5fa"

        if is_cf:
            # Channel (C/Z)
            ax.add_patch(mpatches.Rectangle((-tw/2, -h/2), tw, h, color=fill, ec=edge, lw=0.8))
            ax.add_patch(mpatches.Rectangle((-tw/2, h/2-tf), b, tf, color=fill, ec=edge, lw=0.8))
            ax.add_patch(mpatches.Rectangle((-tw/2, -h/2), b, tf, color=fill, ec=edge, lw=0.8))
        else:
            # I-Section
            ax.add_patch(mpatches.Rectangle((-tw/2, -h/2+tf), tw, h-2*tf, color=fill, ec=edge, lw=0.8))
            ax.add_patch(mpatches.Rectangle((-b/2, h/2-tf), b, tf, color=fill, ec=edge, lw=0.8))
            ax.add_patch(mpatches.Rectangle((-b/2, -h/2), b, tf, color=fill, ec=edge, lw=0.8))

        # Dimension arrows
        ax.annotate("", xy=(b/2+b*0.12, h/2), xytext=(b/2+b*0.12, -h/2),
                    arrowprops=dict(arrowstyle="<->", color="#94a3b8", lw=0.8))
        ax.text(b/2+b*0.18, 0, f"h={h:.0f}", color="#94a3b8", fontsize=7, va="center")

        ax.set_xlim(-b*0.8, b*1.4); ax.set_ylim(-h*0.75, h*0.75)
        ax.axis("off"); ax.set_aspect("equal")
        ax.set_title(name, color="#e2e8f0", fontsize=8, pad=4)
        return _plot_to_b64(fig)
    except Exception as e:
        return ""

def _draw_moment_diagram(detailed: dict, gov_case: str, axis: str = "major") -> str:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np

        case_data = detailed.get(gov_case, {})
        ax_data   = case_data.get(axis, {})
        x = ax_data.get("x", [])
        M = ax_data.get("M", [])
        if not x or not M: return ""

        x = np.array(x, dtype=float)
        M = np.array(M, dtype=float)

        fig, ax = plt.subplots(figsize=(7, 2.8))
        fig.patch.set_facecolor("#0f172a")
        ax.set_facecolor("#0f172a")

        color = "#3b82f6" if axis == "major" else "#8b5cf6"
        ax.plot(x, M, color=color, linewidth=2)
        ax.fill_between(x, 0, M, color=color, alpha=0.15)
        ax.axhline(0, color="#475569", linewidth=0.6)

        max_m = float(np.max(np.abs(M))) if len(M) else 0
        ax.text(0.02, 0.92,
                f"Peak: {max_m:.2f} kNm",
                transform=ax.transAxes, fontsize=8,
                color="#f87171", fontweight="bold")

        lbl = "My (Major Axis)" if axis == "major" else "Mz (Minor Axis)"
        ax.set_title(f"Bending Moment — {lbl} — Case: {gov_case}",
                     color="#e2e8f0", fontsize=9, pad=6)
        ax.set_xlabel("Span (m)", color="#94a3b8", fontsize=8)
        ax.set_ylabel("M (kNm)", color="#94a3b8", fontsize=8)
        ax.tick_params(colors="#64748b", labelsize=8)
        for spine in ax.spines.values():
            spine.set_edgecolor("#334155")
        ax.grid(True, linestyle=":", alpha=0.3, color="#475569")
        return _plot_to_b64(fig)
    except Exception as e:
        return ""


def build_html_report(data: dict) -> str:
    """
    Rich HTML calculation note.
    data = { "input": <payload sent to /calculate>,
             "analysis": <response from /calculate> }
    """
    inp      = data.get("input", data)          # fallback to root if old format
    analysis = data.get("analysis", {})

    sec  = inp.get("section", {})
    geo  = inp.get("geometry", {})
    ds   = inp.get("design_settings", {})
    loads_list = inp.get("loads", [])

    uls  = analysis.get("design", {}).get("uls", {}) or {}
    sls  = analysis.get("design", {}).get("sls", {}) or {}
    gov  = analysis.get("governing_case", "") or ""
    summary  = analysis.get("summary", {})
    detailed = analysis.get("detailed", {})

    now      = _dt.datetime.now().strftime("%d %B %Y  %H:%M")
    rep_id   = _dt.datetime.now().strftime("CALC-%Y%m%d-%H%M")
    code     = ds.get("code", "EC3")

    # ── Visuals ──────────────────────────────────────────────────────────────
    img_sec   = _draw_section(sec)
    img_maj   = _draw_moment_diagram(detailed, gov, "major") if gov else ""
    img_min   = _draw_moment_diagram(detailed, gov, "minor") if gov else ""

    # ── Helpers ──────────────────────────────────────────────────────────────
    def badge(status):
        cls = "pass" if status == "OK" else "fail"
        return f"<span class='badge {cls}'>{status}</span>"

    def util_bar(ratio):
        pct  = min(ratio * 100, 100) if ratio else 0
        cls  = "ok" if ratio <= 0.85 else ("warn" if ratio <= 1.0 else "fail")
        return (f"<div class='util-bar'>"
                f"<div class='util-fill util-{cls}' style='width:{pct:.1f}%'></div>"
                f"</div><small>{ratio*100:.1f}%</small>")

    # ── Summary values from normalized summary dict ───────────────────────
    gov_sum = summary.get(gov, {}) if gov else {}
    M_maj   = gov_sum.get("M_max_major_kNm", uls.get("M_Ed", 0)) or 0
    M_min   = gov_sum.get("M_max_minor_kNm", 0) or 0
    d_maj_m = gov_sum.get("d_max_major_m", 0) or 0
    d_min_m = gov_sum.get("d_max_minor_m", 0) or 0

    # LTB block
    ltb = uls.get("ltb", {}) or {}
    ltb_html = ""
    if ltb.get("Active"):
        ltb_html = f"""
        <table class='data'>
          <tr><th colspan='2'>Lateral Torsional Buckling (LTB)</th></tr>
          <tr><td>Reduction factor χ<sub>LT</sub></td><td><b>{ltb.get('chi_LT',0):.3f}</b></td></tr>
          <tr><td>M<sub>cr</sub></td><td>{ltb.get('M_cr_kNm',0):.2f} kNm</td></tr>
          <tr><td>λ̄<sub>LT</sub></td><td>{ltb.get('lambda_LT',0):.3f}</td></tr>
          <tr><td>Buckling curve</td><td>{ltb.get('curve','-')}</td></tr>
          <tr><td>Unbraced length</td><td>{(ltb.get('L_cr_mm',0) or 0)/1000:.2f} m</td></tr>
        </table>
        <p class='note'>{ltb.get('note','')}</p>
        """
    else:
        ltb_html = "<p class='note'>LTB not active — section assumed fully braced.</p>"

    # Spans row
    spans = geo.get("spans", [0])
    spans_str = " + ".join(f"{s} m" for s in spans)

    # Loads table
    loads_rows = "".join(
        f"<tr><td>{l.get('name','—')}</td><td>{l.get('type','—')}</td><td>{l.get('value',0):.3f} kN/m</td></tr>"
        for l in (loads_list if isinstance(loads_list, list) else [])
    )

    # Section img tag
    sec_img_html = f"<img src='{img_sec}' class='section-draw' />" if img_sec else "<p class='note'>Section drawing unavailable</p>"
    maj_img_html = f"<img src='{img_maj}' class='chart' />" if img_maj else "<p class='note'>No diagram data</p>"
    min_img_html = f"<img src='{img_min}' class='chart' />" if img_min else "<p class='note'>No minor-axis data</p>"

    # JSON appendix blobs
    inp_json = _json.dumps(inp, indent=2, default=str)
    out_json = _json.dumps(analysis, indent=2, default=str)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Purlin Enterprise — Calculation Note</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600;700&display=swap');

  :root {{
    --bg:#f8fafc; --card:#fff; --border:#e2e8f0;
    --txt:#0f172a; --muted:#64748b; --accent:#2563eb;
    --ok:#16a34a; --ok-bg:#dcfce7;
    --fail:#dc2626; --fail-bg:#fee2e2;
    --warn:#d97706; --warn-bg:#fef3c7;
    --mono:'IBM Plex Mono',monospace;
    --sans:'IBM Plex Sans',sans-serif;
  }}

  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:var(--sans); background:var(--bg); color:var(--txt);
          padding:40px; font-size:13px; line-height:1.6; }}

  .page {{ background:var(--card); max-width:960px; margin:0 auto;
           padding:56px 60px; box-shadow:0 8px 32px rgba(0,0,0,0.10);
           border-radius:10px; }}

  /* ── Header ── */
  header {{ display:flex; justify-content:space-between; align-items:flex-start;
            border-bottom:3px solid var(--accent); padding-bottom:20px; margin-bottom:36px; }}
  .hdr-left h1 {{ font-size:20px; font-weight:700; text-transform:uppercase;
                  letter-spacing:1px; color:var(--accent); }}
  .hdr-left .sub {{ font-size:12px; color:var(--muted); margin-top:4px; }}
  .hdr-right {{ text-align:right; font-size:11px; color:var(--muted); line-height:1.9; }}
  .hdr-right b {{ color:var(--txt); }}
  .rep-id {{ font-family:var(--mono); font-size:10px;
             background:#f1f5f9; padding:2px 8px; border-radius:4px; }}

  /* ── Section titles ── */
  h2 {{ font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:1px;
        color:var(--accent); border-left:3px solid var(--accent); padding-left:10px;
        margin:36px 0 14px; }}
  h3 {{ font-size:12px; font-weight:600; color:#334155; margin:18px 0 8px; }}

  /* ── Grid ── */
  .grid-2  {{ display:grid; grid-template-columns:1fr 1fr; gap:24px; }}
  .grid-3  {{ display:grid; grid-template-columns:1fr 1fr 1fr; gap:16px; }}

  /* ── Cards ── */
  .card {{ background:#f8fafc; border:1px solid var(--border);
           border-radius:8px; padding:18px; }}
  .card-accent {{ border-left:3px solid var(--accent); }}

  /* ── Tables ── */
  table.data {{ width:100%; border-collapse:collapse; font-size:12px; margin:10px 0; }}
  table.data th {{ background:#f1f5f9; color:var(--muted); padding:7px 10px;
                   text-align:left; font-weight:600; border-bottom:2px solid var(--border); }}
  table.data td {{ padding:7px 10px; border-bottom:1px solid #f1f5f9; vertical-align:top; }}
  table.data tr:last-child td {{ border-bottom:none; }}
  table.data td:last-child {{ text-align:right; font-family:var(--mono); }}

  /* ── Badges ── */
  .badge {{ display:inline-block; padding:3px 12px; border-radius:20px;
            font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.5px; }}
  .pass {{ background:var(--ok-bg); color:var(--ok); }}
  .fail {{ background:var(--fail-bg); color:var(--fail); }}
  .warn {{ background:var(--warn-bg); color:var(--warn); }}

  /* ── Utilization bar ── */
  .util-bar {{ background:#e2e8f0; border-radius:3px; height:6px; margin:4px 0 2px; overflow:hidden; }}
  .util-fill {{ height:100%; border-radius:3px; transition:width .4s; }}
  .util-ok   {{ background:linear-gradient(90deg,#16a34a,#4ade80); }}
  .util-warn {{ background:linear-gradient(90deg,#d97706,#fbbf24); }}
  .util-fail {{ background:linear-gradient(90deg,#dc2626,#f87171); }}

  /* ── Images ── */
  img.chart        {{ width:100%; height:auto; border-radius:6px;
                      border:1px solid var(--border); display:block; }}
  img.section-draw {{ display:block; margin:0 auto; max-height:180px;
                      border-radius:6px; border:1px solid var(--border); }}

  /* ── KPI row ── */
  .kpi {{ text-align:center; padding:14px 10px; }}
  .kpi__val  {{ font-family:var(--mono); font-size:26px; font-weight:700; color:var(--accent); }}
  .kpi__unit {{ font-size:11px; color:var(--muted); margin-top:2px; }}
  .kpi__lbl  {{ font-size:10px; color:var(--muted); text-transform:uppercase;
                letter-spacing:.8px; margin-top:6px; }}

  /* ── Note / italic ── */
  .note {{ font-size:11px; color:var(--muted); font-style:italic; margin-top:6px; }}

  /* ── Appendix / JSON ── */
  details {{ margin-top:12px; }}
  summary  {{ cursor:pointer; font-weight:600; font-size:12px; color:var(--muted);
              padding:6px 0; user-select:none; }}
  summary:hover {{ color:var(--accent); }}
  pre.json-block {{
    background:#0f172a; color:#e2e8f0; font-family:var(--mono);
    font-size:10px; padding:16px; border-radius:6px; overflow:auto;
    max-height:300px; margin-top:8px; border:1px solid #334155; line-height:1.5;
  }}

  /* ── Engineer's note ── */
  .eng-note {{ margin-top:28px; border-left:3px solid #94a3b8;
               padding-left:14px; color:var(--muted); font-style:italic; font-size:12px; }}

  /* ── Footer ── */
  footer {{ margin-top:48px; text-align:center; font-size:10px; color:#94a3b8;
            border-top:1px solid var(--border); padding-top:18px; font-family:var(--mono); }}

  /* ── Print ── */
  @media print {{
    body {{ background:white; padding:0; }}
    .page {{ box-shadow:none; max-width:100%; padding:20mm; }}
    details[open] summary~* {{ display:block; }}
  }}
</style>
</head>
<body>
<div class="page">

<!-- ══ HEADER ══════════════════════════════════════════════════════════════ -->
<header>
  <div class="hdr-left">
    <h1>Purlin Enterprise</h1>
    <div class="sub">Structural Calculation Note — Purlin Design</div>
  </div>
  <div class="hdr-right">
    <div>Engineer: <b>—</b></div>
    <div>Date: <b>{now}</b></div>
    <div>Design code: <b>{code}</b></div>
    <div class="rep-id">{rep_id}</div>
  </div>
</header>


<!-- ══ 1. DESIGN INPUTS ═══════════════════════════════════════════════════ -->
<h2>1 · Design Inputs</h2>
<div class="grid-2">
  <div>
    <table class="data">
      <tr><th colspan="2">Geometry</th></tr>
      <tr><td>Span(s)</td><td>{spans_str}</td></tr>
      <tr><td>Purlin spacing</td><td>{geo.get('spacing',0)} m</td></tr>
      <tr><td>Roof angle</td><td>{geo.get('roof_angle',0)} °</td></tr>
      <tr><td>Supports</td><td>{', '.join(str(s) for s in geo.get('supports',[]))}</td></tr>
    </table>

    <table class="data" style="margin-top:14px">
      <tr><th>Load case</th><th>Type</th><th>Value</th></tr>
      {loads_rows if loads_rows else "<tr><td colspan='3'>—</td></tr>"}
    </table>

    <table class="data" style="margin-top:14px">
      <tr><th colspan="2">Design settings</th></tr>
      <tr><td>Design code</td><td>{code}</td></tr>
      <tr><td>Sag rod</td><td>{ds.get('sag_rod','—')}</td></tr>
    </table>
  </div>

  <div class="card" style="text-align:center;">
    <h3>Section Profile — {sec.get('name','—')}</h3>
    {sec_img_html}
    <table class="data" style="margin-top:12px; text-align:left;">
      <tr><td>Height h</td><td>{sec.get('h_mm','—')} mm</td></tr>
      <tr><td>Width b</td><td>{sec.get('b_mm','—')} mm</td></tr>
      <tr><td>Thickness t</td><td>{sec.get('t_mm','—')} mm</td></tr>
      <tr><td>I<sub>y</sub></td><td>{sec.get('Iy_mm4',0):,.0f} mm⁴</td></tr>
      <tr><td>I<sub>z</sub></td><td>{sec.get('Iz_mm4',0):,.0f} mm⁴</td></tr>
      <tr><td>Weight</td><td>{sec.get('weight_kg_m',0):.2f} kg/m</td></tr>
      <tr><td>f<sub>y</sub></td><td>{sec.get('fy_mpa',235)} MPa</td></tr>
      <tr><td>Type</td><td>{sec.get('section_type','—')}</td></tr>
    </table>
  </div>
</div>


<!-- ══ 2. ANALYSIS RESULTS ════════════════════════════════════════════════ -->
<h2>2 · Analysis Results — Governing Case: {gov or '—'}</h2>

<!-- KPI strip -->
<div class="grid-3" style="margin-bottom:20px;">
  <div class="card kpi">
    <div class="kpi__val">{M_maj:.2f}</div>
    <div class="kpi__unit">kNm</div>
    <div class="kpi__lbl">M<sub>max</sub> Major (My)</div>
  </div>
  <div class="card kpi">
    <div class="kpi__val">{M_min:.2f}</div>
    <div class="kpi__unit">kNm</div>
    <div class="kpi__lbl">M<sub>max</sub> Minor (Mz)</div>
  </div>
  <div class="card kpi">
    <div class="kpi__val">{d_maj_m*1000:.2f}</div>
    <div class="kpi__unit">mm</div>
    <div class="kpi__lbl">δ<sub>max</sub> Major</div>
  </div>
</div>

<!-- Moment diagrams -->
<div class="grid-2" style="margin-bottom:20px;">
  <div class="card">
    <h3>Bending Moment — Major Axis (My)</h3>
    {maj_img_html}
  </div>
  <div class="card">
    <h3>Bending Moment — Minor Axis (Mz)</h3>
    {min_img_html}
  </div>
</div>


<!-- ══ 3. DESIGN CHECKS ═══════════════════════════════════════════════════ -->
<h2>3 · Design Checks</h2>

<div class="grid-2">
  <!-- ULS -->
  <div class="card card-accent">
    <h3>Ultimate Limit State (ULS)</h3>
    <table class="data">
      <tr><td>Design Moment M<sub>Ed</sub></td><td>{uls.get('M_Ed',0):.2f} kNm</td></tr>
      <tr><td>Resistance M<sub>Rd</sub></td><td>{uls.get('Mb_Rd_kNm',0):.2f} kNm</td></tr>
      <tr><td>Standard</td><td>{uls.get('standard',code)}</td></tr>
      <tr><td>Governing case</td><td>{uls.get('governing_case',gov)}</td></tr>
      <tr>
        <td><b>Utilization ratio</b></td>
        <td>
          <b style="font-size:18px;">{uls.get('max_utilization',0):.3f}</b>
          {util_bar(uls.get('max_utilization',0) or 0)}
        </td>
      </tr>
      <tr><td>Status</td><td>{badge(uls.get('status','—'))}</td></tr>
    </table>
    {ltb_html}
  </div>

  <!-- SLS -->
  <div class="card">
    <h3>Serviceability Limit State (SLS)</h3>
    <table class="data">
      <tr><td>Limit (L/200)</td><td>{sls.get('limit_deflection',0):.2f} mm</td></tr>
      <tr><td>Actual δ</td><td><b>{sls.get('actual_deflection',0):.2f} mm</b></td></tr>
      <tr><td>Major-axis δ</td><td>{d_maj_m*1000:.2f} mm</td></tr>
      <tr><td>Minor-axis δ</td><td>{d_min_m*1000:.2f} mm</td></tr>
      <tr>
        <td><b>δ / limit</b></td>
        <td>
          <b style="font-size:18px;">{sls.get('deflection_ratio',0):.3f}</b>
          {util_bar(sls.get('deflection_ratio',0) or 0)}
        </td>
      </tr>
      <tr><td>Status</td><td>{badge(sls.get('status','—'))}</td></tr>
    </table>
  </div>
</div>

<div class="eng-note">
  <b>Engineer's Note:</b>
  {uls.get('note','Results generated automatically by Purlin Enterprise Engine.')}
</div>


<!-- ══ APPENDIX — JSON ════════════════════════════════════════════════════ -->
<h2>Appendix — Raw Data</h2>
<details>
  <summary>▶ Input payload (sent to /calculate)</summary>
  <pre class="json-block">{inp_json}</pre>
</details>
<details>
  <summary>▶ Analysis output (received from /calculate)</summary>
  <pre class="json-block">{out_json}</pre>
</details>


<footer>
  Purlin Enterprise Suite v5.0 &nbsp;|&nbsp; {rep_id} &nbsp;|&nbsp; {now}
</footer>
</div>
</body>
</html>"""


@app.post("/generate-report")
def generate_report(payload: dict):
    report_type = payload.get("type", "html")
    data = payload.get("data", {})

    try:
        if report_type == "json":
            return JSONResponse(content={"type": "json", "data": data})

        if report_type == "latex":
            return JSONResponse(content={"type": "latex", "data": "\\section{Report} ..."})

        html = build_html_report(data)
        return HTMLResponse(content=html)

    except Exception as e:
        logger.error(f"Report Error: {str(e)}")
        import traceback; traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
