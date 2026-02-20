"""
FILE: purlin_api.py
MODULE: Purlin Enterprise Web API (FastAPI)
PURPOSE: Connects React Frontend to Python Engine with strict validation & Optimization features.
STATUS: ENTERPRISE READY – PRODUCTION (V4.3)
DEPLOYMENT: Nginx + Gunicorn Mode
"""

import json
import traceback
import logging
from typing import Any, List, Optional, Dict
from datetime import datetime

# --- FASTAPI IMPORTS ---
from fastapi import FastAPI, HTTPException, Body, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

# --- ENTERPRISE MODULE IMPORTS ---
from purlin_bridge import DataBridge
from purlin_core import PurlinAnalyzer
from purlin_serviceability import ServiceabilityChecker
from purlin_design_dispatcher import DesignDispatcher, build_design_context
from purlin_db import SectionRepository

# -------------------------------------------------
# LOGGING SETUP (Production Friendly)
# -------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("PurlinEnterprise")

# -------------------------------------------------
# FASTAPI APP SETUP
# -------------------------------------------------
app = FastAPI(
    title="Purlin Enterprise Engine v4.3",
    description="Structural Analysis & Design API for Roof Purlins (EC3)",
    version="4.3.0"
)

# -------------------------------------------------
# CORS (IP Access Enabled)
# -------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # IP üzerinden erişim için * bırakıyoruz
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------------------------------------
# UTILITIES
# -------------------------------------------------
def to_python(obj):
    """Recursively convert numpy types to native Python"""
    try:
        import numpy as np
        if isinstance(obj, np.generic):
            return obj.item()
    except ImportError:
        pass

    if isinstance(obj, dict):
        return {k: to_python(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [to_python(v) for v in obj]
    return obj

def section_to_dict(sec_obj) -> dict:
    """Dataclass veya DB nesnesini Frontend uyumlu Dictionary'e çevirir."""
    if hasattr(sec_obj, "__dict__"):
        d = sec_obj.__dict__.copy()
    elif isinstance(sec_obj, dict):
        d = sec_obj.copy()
    else:
        d = dict(sec_obj)

    # Field Mapping (Backend DB -> Frontend)
    if "G_kgpm" in d and "weight_kg_m" not in d:
        d["weight_kg_m"] = d["G_kgpm"]

    # Varsayılan değerler
    if "h_mm" not in d: d["h_mm"] = 0
    if "Iy_mm4" not in d: d["Iy_mm4"] = 0
    if "weight_kg_m" not in d: d["weight_kg_m"] = 0.0

    return d

# -------------------------------------------------
# 1. HEALTH CHECK
# -------------------------------------------------
@app.get("/")
def health_check():
    return {
        "status": "Online",
        "env": "Production (IP Mode)",
        "version": "v4.3.0",
        "timestamp": datetime.now().isoformat()
    }

# -------------------------------------------------
# 2. SECTION & PROFILE ENDPOINTS
# -------------------------------------------------
@app.get("/sections/{family}")
def get_sections(family: str):
    repo = SectionRepository("steel_profiles.db")
    sections = repo.get_sections_by_family(family)
    return [section_to_dict(s) for s in sections]

@app.get("/profiles")
def get_all_profiles():
    """Tüm profilleri listeler - Cache dostu"""
    try:
        repo = SectionRepository("steel_profiles.db")
        all_data = []

        # Dinamik Family Taraması
        if hasattr(repo, 'get_all_sections'):
            raw_sections = repo.get_all_sections()
            all_data = [section_to_dict(s) for s in raw_sections]
        else:
            # Fallback: Yaygın aileler
            for fam in ["IPE", "HEA", "HEB", "C", "UPN"]:
                sections = repo.get_sections_by_family(fam)
                all_data.extend([section_to_dict(s) for s in sections])

        return all_data
    except Exception as e:
        logger.error(f"DB Error: {e}")
        return []

# -------------------------------------------------
# 3. OPTIMIZER ENDPOINT (Fixed & Mapped)
# -------------------------------------------------
@app.post("/optimize")
async def optimize_sections(criteria: dict = Body(...)):
    """Backend tabanlı kesit optimizasyonu."""
    try:
        repo = SectionRepository("steel_profiles.db")
        families = criteria.get("families", ["IPE", "C"])

        candidates = []
        for fam in families:
            raw_sections = repo.get_sections_by_family(fam)
            candidates.extend([section_to_dict(s) for s in raw_sections])

        filtered = []
        min_h = criteria.get("minHeight", 0) or 0
        max_h = criteria.get("maxHeight", 1000) or 1000
        min_Iy = criteria.get("minIy", 0) or 0

        for sec in candidates:
            h = sec.get("h_mm", 0)
            Iy = sec.get("Iy_mm4", 0)
            if min_h <= h <= max_h and Iy >= min_Iy:
                filtered.append(sec)

        sort_by = criteria.get("sortBy", "weight")
        if sort_by == "weight":
            filtered.sort(key=lambda x: x.get("weight_kg_m", 9999))
        elif sort_by == "height":
            filtered.sort(key=lambda x: x.get("h_mm", 9999))
        elif sort_by == "strength":
            filtered.sort(key=lambda x: x.get("Iy_mm4", 0), reverse=True)

        return filtered[:10]

    except Exception as e:
        logger.error(f"Optimization Error: {e}")
        raise HTTPException(status_code=500, detail="Optimization process failed")

# -------------------------------------------------
# 4. CORE CALCULATION ENDPOINT
# -------------------------------------------------
@app.post("/calculate")
async def run_analysis(payload: Any = Body(...)):
    try:
        if isinstance(payload, str): payload = json.loads(payload)
        if isinstance(payload, list): payload = payload[0] if payload else {}

        logger.info("Processing Analysis Request...")

        # --- BRIDGE ---
        bridge_out = DataBridge.process(payload)

        # --- FEM ANALYSIS ---
        analyzer = PurlinAnalyzer()
        res_analysis = analyzer.run_analysis(bridge_out.core_input) or {}
        summary = res_analysis.get("summary", {})
        detailed = res_analysis.get("detailed", {})

        # --- SLS CHECK ---
        span1 = bridge_out.core_input["geometry"]["spans"][0]
        checker_sls = ServiceabilityChecker(span1)
        d_max = 0.0
        for vals in summary.values():
            if isinstance(vals, dict):
                d_max = max(d_max, vals.get("d_max_major_m", 0.0))

        res_sls = checker_sls.check_vertical(d_max)
        sls_summary = {
            "actual_deflection": res_sls.delta_max_mm,
            "limit_deflection": res_sls.limit_mm,
            "deflection_ratio": res_sls.ratio,
            "status": res_sls.status,
            "limit_ratio": 200
        }

        # --- DESIGN CHECK ---
        ctx = build_design_context(bridge_out.design_payload, design_code="EC3")
        dispatcher = DesignDispatcher(ctx)
        res_design = dispatcher.run_design(
            section_payload=bridge_out.design_payload,
            analysis_results=res_analysis,
            serviceability_summary=sls_summary
        )

        response = {
            "summary": to_python(summary),
            "detailed": to_python(detailed),
            "design": {
                "uls": to_python(res_design.uls) if res_design else None,
                "sls": to_python(sls_summary)
            }
        }

        return response

    except Exception as e:
        logger.error(f"CRITICAL ERROR: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))

# -------------------------------------------------
# 5. REPORTING ENDPOINT (STANDARDIZED)
# -------------------------------------------------
def build_html_report(data: dict) -> str:
    project = data.get("project", {})
    input_data = data.get("input", {})
    analysis = data.get("analysis", {})

    return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"/>
    <title>Purlin Design Report</title>
    <style>
        body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 40px; color: #333; }}
        h1 {{ background:#2563eb; color:white; padding:20px; border-radius: 5px; }}
        .info-box {{ background: #f3f4f6; padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
        pre {{ background: #1f2937; color: #f3f4f6; padding: 15px; border-radius: 5px; overflow-x: auto; }}
    </style>
</head>
<body>
<h1>Purlin Design Report</h1>
<div class="info-box">
    <p><b>Project:</b> {project.get("name","-")}</p>
    <p><b>Engineer:</b> {project.get("engineer","-")}</p>
</div>
<h2>Input</h2>
<pre>{json.dumps(input_data, indent=2)}</pre>
<h2>Analysis</h2>
<pre>{json.dumps(analysis.get("summary",{}), indent=2)}</pre>
</body>
</html>
"""

@app.post("/generate-report")
def generate_report(payload: dict):
    report_type = payload.get("type", "html")
    data = payload.get("data", {})

    try:
        if report_type == "json":
            return JSONResponse(content={
                "type": "json",
                "data": json.dumps(data, indent=2)
            })

        if report_type == "latex":
            latex = f"""
\\documentclass{{article}}
\\usepackage{{amsmath}}
\\begin{{document}}
\\section*{{Purlin Design Report}}
Project: {data.get("project",{}).get("name","-")}
\\end{{document}}
"""
            return JSONResponse(content={"type": "latex", "data": latex})

        html = build_html_report(data)
        return HTMLResponse(content=html)

    except Exception as e:
        logger.error(f"Report Gen Error: {e}")
        raise HTTPException(status_code=500, detail="Report generation failed")