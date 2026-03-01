"""
FILE: purlin_api.py
MODULE: Purlin Enterprise Web API (FastAPI)
PURPOSE: Connects React Frontend to Python Engine with STRICT SCHEMA VALIDATION.
STATUS: ENTERPRISE READY – V5.0 (Schema Locked)
"""
from pathlib import Path
DB_PATH = str(Path(__file__).resolve().parent / "steel_profiles.db")

import json
import traceback
import logging
from datetime import datetime
from typing import Any, List, Dict
from types import SimpleNamespace

# --- FASTAPI IMPORTS ---
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

# --- ENTERPRISE MODULE IMPORTS ---
from purlin_bridge import DataBridge
from purlin_core import PurlinAnalyzer
from purlin_serviceability import ServiceabilityChecker
from purlin_design_dispatcher import DesignDispatcher
from purlin_db import SectionRepository

# --- NEW: SCHEMA IMPORT ---
from purlin_schemas import AnalysisRequest, AnalysisResponse

# -------------------------------------------------
# LOGGING SETUP
# -------------------------------------------------
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("PurlinEnterprise")

# -------------------------------------------------
# FASTAPI APP
# -------------------------------------------------
app = FastAPI(title="Purlin Enterprise Engine v5.0", version="5.0.0")

# -------------------------------------------------
# CORS
# -------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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
    """Dataclass to Dict helper with mapping"""
    if hasattr(sec_obj, "__dict__"):
        d = sec_obj.__dict__.copy()
    elif isinstance(sec_obj, dict):
        d = sec_obj.copy()
    else:
        d = dict(sec_obj)
        
    # Backend DB -> Frontend Mapping
    if "G_kgpm" in d and "weight_kg_m" not in d:
        d["weight_kg_m"] = d["G_kgpm"]
        
    # Defaults
    if "h_mm" not in d: d["h_mm"] = 0
    if "Iy_mm4" not in d: d["Iy_mm4"] = 0
    
    return d

# -------------------------------------------------
# ENDPOINTS
# -------------------------------------------------

@app.get("/")
def health_check():
    return {"status": "Online", "version": "v5.0 Enterprise", "schema": "Locked"}

@app.get("/profiles")
# @app.get("/profiles")
def get_all_profiles():
    try:
        repo = SectionRepository(DB_PATH)

        all_data = []
        families = repo.get_unique_families()  # DB'den: ['C','HEA','IPE','IPN','UPN','Z']

        for fam in families:
            sections = repo.get_sections_by_family(fam)
            all_data.extend([section_to_dict(s) for s in sections])

        return all_data

    except Exception as e:
        logger.exception("DB Error in /profiles")
        return []

@app.post("/optimize")
async def optimize_sections(criteria: dict = Body(...)):
    try:
        repo = SectionRepository(DB_PATH)
        families = criteria.get("families", ["IPE", "C"])
        candidates = []
        
        for fam in families:
            raw = repo.get_sections_by_family(fam)
            candidates.extend([section_to_dict(s) for s in raw])
            
        filtered = []
        min_h = criteria.get("minHeight", 0) or 0
        max_h = criteria.get("maxHeight", 1000) or 1000
        min_Iy = criteria.get("minIy", 0) or 0
        
        for sec in candidates:
            h = sec.get("h_mm", 0)
            Iy = sec.get("Iy_mm4", 0)
            if min_h <= h <= max_h and Iy >= min_Iy:
                filtered.append(sec)
                
        # Sort logic
        sort_by = criteria.get("sortBy", "weight")
        if sort_by == "weight":
            filtered.sort(key=lambda x: x.get("weight_kg_m", 9999))
        elif sort_by == "height":
            filtered.sort(key=lambda x: x.get("h_mm", 9999))
        elif sort_by == "strength":
            filtered.sort(key=lambda x: x.get("Iy_mm4", 0), reverse=True)
            
        return filtered[:10]
    except Exception as e:
        logger.error(f"Optimizer Error: {e}")
        return []

# -------------------------------------------------
# MAIN CALCULATION (SCHEMATIZED)
# -------------------------------------------------
@app.post("/calculate", response_model=AnalysisResponse)
async def run_analysis(payload: AnalysisRequest):
    """
    Main calculation engine protected by Pydantic Schema.
    Payload is automatically validated before entering this function.
    """
    try:
        logger.info(f"Analysis requested for section: {payload.section.name}")
        
        # 1. Convert Pydantic model back to dict for legacy bridge compatibility
        # (DataBridge expects raw dict structure)
        payload_dict = payload.model_dump(by_alias=True)
        
        # 2. Bridge Processing
        bridge_out = DataBridge.process(payload_dict)
        
        # 3. FEM Analysis
        analyzer = PurlinAnalyzer()
        res_analysis = analyzer.run_analysis(bridge_out.core_input) or {}
        summary = res_analysis.get("summary", {})
        detailed = res_analysis.get("detailed", {})
        
        # 4. SLS Check
        spans = bridge_out.core_input["geometry"]["spans"]
        span1 = max(spans) if spans else 0
        checker_sls = ServiceabilityChecker(span1)
        d_max = 0.0
        for vals in summary.values():
            if isinstance(vals, dict):
                curr_d = vals.get("d_max_major_m", 0.0)
                if curr_d > d_max: d_max = curr_d
        
        res_sls = checker_sls.check_vertical(d_max)
        sls_summary = {
            "status": res_sls.status,
            "actual_deflection": res_sls.delta_max_mm,
            "limit_deflection": res_sls.limit_mm,
            "deflection_ratio": res_sls.ratio,
            "limit_ratio": 200.0
        }
        
        # 5. Design Check
	
        # 5. Design Check

        # Read design code from payload (EC3 / LRFD / ASD)
        design_code = "EC3"
        if payload.design_settings is not None and getattr(payload.design_settings, "code", None):
            design_code = payload.design_settings.code

        # ctx expected by DesignDispatcher: ctx.meta.design_code is read inside dispatcher
        ctx = SimpleNamespace(meta={"design_code": design_code})

        dispatcher = DesignDispatcher(ctx)
        res_design = dispatcher.run_design(
            section_payload=bridge_out.design_payload,
            analysis_results=res_analysis,
            serviceability_summary=sls_summary
        )

        
        # 6. Response Construction (Matching AnalysisResponse Schema)
        # --- Robust design extraction (res_design may be dataclass-like OR dict) ---
        uls_obj = None
        governing_case = "ULS_01"  # Default fallback

        if res_design:
            # case 1: object with attribute .uls
            if hasattr(res_design, "uls"):
                uls_obj = getattr(res_design, "uls", None)
                if uls_obj and hasattr(uls_obj, "governing_case") and getattr(uls_obj, "governing_case"):
                    governing_case = getattr(uls_obj, "governing_case")

            # case 2: dict-like
            elif isinstance(res_design, dict):
                uls_obj = res_design.get("uls", None)
                if isinstance(uls_obj, dict):
                    governing_case = uls_obj.get("governing_case") or governing_case

        response_data = {
            "summary": to_python(summary),
            "detailed": to_python(detailed),
            "design": {
                "uls": to_python(uls_obj) if uls_obj is not None else None,
                "sls": to_python(sls_summary),
            },
            "governing_case": governing_case,
        }

        
        return response_data

    except Exception as e:
        logger.error(f"Calculation Error: {str(e)}")
        traceback.print_exc()
        raise HTTPException(status_code=400, detail=str(e))

# -------------------------------------------------
# REPORT GENERATION
# -------------------------------------------------
def build_html_report(data: dict) -> str:
    # Basic HTML builder
    project = data.get("project", {})
    return f"""
    <html>
    <head><title>Report</title></head>
    <body>
        <h1>Purlin Design Report</h1>
        <p>Project: {project.get('name')}</p>
        <p>Generated: {datetime.now()}</p>
        <hr>
        <h3>Results</h3>
        <pre>{json.dumps(data.get('analysis', {}).get('design', {}), indent=2)}</pre>
    </body>
    </html>
    """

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
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------------------------------
# STARTUP
# -------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=80)
