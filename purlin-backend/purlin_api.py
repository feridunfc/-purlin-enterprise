"""
FILE: purlin_api.py
STRATEGY: Split Upload (Part 1/3)
VERSION: 6.3 STABLE (Patched with Adapter)
"""
import json
import traceback
import logging
from typing import Any
from datetime import datetime
from types import SimpleNamespace
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# CORE MODULES
from purlin_bridge import DataBridge
from purlin_core import PurlinAnalyzer
from purlin_serviceability import ServiceabilityChecker
from purlin_db import SectionRepository
from purlin_schemas import AnalysisRequest, AnalysisResponse
from purlin_design_dispatcher import DesignDispatcher
from payload_adapter import PayloadAdapter  # <--- KRITIK YENI IMPORT

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("PurlinAPI")

app = FastAPI(title="Purlin Enterprise Engine", version="6.3 STABLE")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def section_to_dict(sec) -> dict:
    if hasattr(sec, "__dict__"): d = sec.__dict__.copy()
    elif isinstance(sec, dict): d = sec.copy()
    else: d = dict(sec)
    if "G_kgpm" in d and "weight_kg_m" not in d: d["weight_kg_m"] = d["G_kgpm"]
    d.setdefault("h_mm", 0.0)
    d.setdefault("Iy_mm4", 0.0)
    return d

def to_python(obj):
    try:
        import numpy as np
        if isinstance(obj, np.generic): return obj.item()
    except Exception: pass
    if isinstance(obj, dict): return {k: to_python(v) for k, v in obj.items()}
    if isinstance(obj, list): return [to_python(v) for v in obj]
    return obj

@app.get("/")
def health():
    return {"status": "ONLINE", "version": "6.3 STABLE"}

@app.get("/profiles")
@app.get("/api/profiles")
def profiles():
    try:
        repo = SectionRepository("steel_profiles.db")
        if hasattr(repo, "get_all_sections"):
            return [section_to_dict(s) for s in repo.get_all_sections()]
        return []
    except Exception: return []

@app.get("/sections/{family}")
@app.get("/api/sections/{family}")
def get_sections(family: str):
    try:
        repo = SectionRepository("steel_profiles.db")
        return [section_to_dict(s) for s in repo.get_sections_by_family(family)]
    except Exception: return []

@app.post("/optimize")
async def optimize(criteria: dict = Body(...)):
    try:
        repo = SectionRepository("steel_profiles.db")
        candidates = []
        for fam in criteria.get("families", ["IPE"]):
            candidates.extend([section_to_dict(s) for s in repo.get_sections_by_family(fam)])
        
        min_h = float(criteria.get("minHeight", 0) or 0)
        max_h = float(criteria.get("maxHeight", 1e6) or 1e6)
        min_Iy = float(criteria.get("minIy", 0) or 0)
        
        filtered = [s for s in candidates if min_h <= s.get("h_mm", 0) <= max_h and s.get("Iy_mm4", 0) >= min_Iy]
        sort = criteria.get("sortBy", "weight")
        if sort == "weight": filtered.sort(key=lambda x: x.get("weight_kg_m", 9999))
        elif sort == "height": filtered.sort(key=lambda x: x.get("h_mm", 9999))
        return filtered[:10]
    except Exception: return []

@app.post("/calculate", response_model=AnalysisResponse)
async def calculate(raw_data: dict = Body(...)):
    try:
        # --- FIX BASLIYOR ---
        # Gelen veriyi once Adapter'dan gecirip temizliyoruz.
        # Bu sayede NoneType hatasi imkansiz hale geliyor.
        data = PayloadAdapter.normalize(raw_data)
        # --------------------

        # Hesaplama Başlıyor (Artik veri tertemiz)
        payload = AnalysisRequest(**data)
        payload_dict = payload.model_dump(by_alias=True)
        bridge_out = DataBridge.process(payload_dict)
        analyzer = PurlinAnalyzer()
        fem_res = analyzer.run_analysis(bridge_out.core_input) or {}
        
        summary = fem_res.get("summary", {})
        detailed = fem_res.get("detailed", {})
        
        spans = bridge_out.core_input["geometry"].get("spans", [6.0])
        sls_checker = ServiceabilityChecker(spans[0])
        d_max = 0.0
        for v in summary.values():
            if isinstance(v, dict): d_max = max(d_max, float(v.get("d_max_major_m", 0.0)))
        
        sls = sls_checker.check_vertical(d_max)
        sls_summary = {
            "status": sls.status, 
            "actual_deflection": sls.delta_max_mm,
            "limit_deflection": sls.limit_mm,
            "deflection_ratio": sls.ratio,
            "limit_ratio": 200.0
        }
        
        ctx = SimpleNamespace(design_code=payload.design_settings.code)
        dispatcher = DesignDispatcher(ctx=ctx)
        design = dispatcher.run_design(
            section_payload=bridge_out.design_payload,
            analysis_results=fem_res,
            serviceability_summary=sls_summary
        )
        
        return {
            "summary": to_python(summary),
            "detailed": to_python(detailed),
            "design": to_python(design),
            "governing_case": design.get("uls", {}).get("governing_case", "ULS")
        }
    except Exception as e:
        logger.error(f"CALC ERROR: {e}")
        logger.error(traceback.format_exc()) # Detayli hata gormek icin
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/generate-report")
def generate_report(payload: dict):
    return JSONResponse(content=payload.get("data", {}))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("purlin_api:app", host="0.0.0.0", port=8001, reload=False)
