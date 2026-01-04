"""
FILE: purlin_api.py
MODULE: Purlin Enterprise Web API (FastAPI)
PURPOSE: Connects React Frontend to Python Engine with strict validation.
STATUS: ENTERPRISE READY – AŞAMA 1 TAMAMLANDI
"""

import json
import traceback
from typing import Any

from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware

# --- ENTERPRISE MODULE IMPORTS ---
from purlin_bridge import DataBridge
from purlin_core import PurlinAnalyzer
from purlin_serviceability import ServiceabilityChecker
from purlin_design_dispatcher import DesignDispatcher, build_design_context
from purlin_db import SectionRepository
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# app = FastAPI()



# -------------------------------------------------
# FASTAPI APP
# -------------------------------------------------
app = FastAPI(title="Purlin Enterprise Engine v4.0")

# -------------------------------------------------
# CORS (React için zorunlu)
# -------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # test için serbest
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# -------------------------------------------------
# HEALTH CHECK
# -------------------------------------------------
@app.get("/")
def health_check():
    return {
        "status": "Online",
        "version": "v4.0 Cloud Edition"
    }


def to_python(obj):
    """ Recursively convert numpy types to native Python """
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



# -------------------------------------------------
# SECTION API (Dropdown beslemek için)
# -------------------------------------------------
@app.get("/sections/{family}")
def get_sections(family: str):
    repo = SectionRepository("steel_profiles.db")
    return repo.get_sections_by_family(family)

# -------------------------------------------------
# CORE CALCULATION ENDPOINT
# -------------------------------------------------
@app.post("/calculate")
async def run_analysis(payload: Any = Body(...)):
    """
    CORE PIPELINE:
    React JSON
      -> Input Guard
      -> DataBridge
      -> FEM Analysis
      -> SLS Check
      -> Design Check
      -> Stable JSON Response
    """
    try:
        # -------------------------------------------------
        # 1. 🔒 INPUT GUARD
        # -------------------------------------------------
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except Exception:
                raise HTTPException(
                    status_code=400,
                    detail="Geçersiz JSON string"
                )

        if isinstance(payload, list):
            payload = payload[0] if payload else {}

        if not isinstance(payload, dict):
            raise HTTPException(
                status_code=400,
                detail="Payload dict olmalı"
            )

        print(f"DEBUG: Processing payload type: {type(payload)}")

        # -------------------------------------------------
        # 2. BRIDGE (NORMALIZATION)
        # -------------------------------------------------
        bridge_out = DataBridge.process(payload)
        fem_input = bridge_out.core_input
        design_payload = bridge_out.design_payload

        # -------------------------------------------------
        # 3. FEM ANALYSIS
        # -------------------------------------------------
        analyzer = PurlinAnalyzer()
        res_analysis = analyzer.run_analysis(fem_input) or {}

        summary = res_analysis.get("summary", {})
        detailed = res_analysis.get("detailed", {})

        # -------------------------------------------------
        # 4. SERVICEABILITY (SLS)
        # -------------------------------------------------
        span1 = fem_input["geometry"]["spans"][0]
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

        # -------------------------------------------------
        # 5. DESIGN CHECK (EC3)
        # -------------------------------------------------
        ctx = build_design_context(design_payload, design_code="EC3")
        dispatcher = DesignDispatcher(ctx)

        res_design = dispatcher.run_design(
            section_payload=design_payload,
            analysis_results=res_analysis,
            serviceability_summary=sls_summary
        )

        # -------------------------------------------------
        # 6. GUARANTEED RESPONSE CONTRACT
        # -------------------------------------------------
        response = {
            "summary": to_python(summary),
            "detailed": to_python(detailed),
            "design": {
                "uls": to_python(res_design.uls) if res_design else None,
                "sls": to_python(sls_summary)
            }
        }

        print("🔥 API RESPONSE TO FRONTEND 🔥")
        print(response)

        return response

    except Exception as e:
        print("!!! CRITICAL ERROR IN API !!!")
        traceback.print_exc()
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

# -------------------------------------------------
# LOCAL / AWS START
# -------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=80
    )
