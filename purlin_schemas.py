"""
FILE: purlin_schemas.py
PURPOSE: Strict API Contract for Frontend v7.1
STATUS: LOCKED 🔒
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal

# -------------------------
# INPUT MODELS
# -------------------------

class GeometryInput(BaseModel):
    spans: List[float] = Field(..., min_items=1, description="Span lengths in meters")
    spacing: float = Field(..., gt=0, description="Purlin spacing in meters")
    roof_angle: float = Field(..., ge=0, le=90)
    supports: List[Literal["pinned", "roller", "fixed"]] = Field(..., description="supports = spans + 1")

class LoadLayer(BaseModel):
    name: str = "Load"
    type: Literal["dead", "live", "snow", "wind", "temperature"]
    value: float

class SectionInput(BaseModel):
    name: str
    family: str
    h_mm: float
    b_mm: float
    t_mm: float
    Iy_mm4: float
    Iz_mm4: float
    weight_kg_m: float = Field(alias="G_kgpm", default=0.0)  # alias mapping
    fy_mpa: float = 235.0

    class Config:
        populate_by_name = True

class DesignSettings(BaseModel):
    code: Literal["EC3", "ASD", "LRFD"] = "EC3"
    sag_rod: Literal["none", "1_row", "2_rows"] = "1_row"

class AnalysisRequest(BaseModel):
    geometry: GeometryInput
    section: SectionInput
    loads: List[LoadLayer]
    design_settings: Optional[DesignSettings] = None

# -------------------------
# OUTPUT MODELS
# -------------------------

class LTBCheck(BaseModel):
    chi_LT: Optional[float] = None
    M_cr_kNm: Optional[float] = None
    Mb_Rd_kNm: Optional[float] = None
    L_cr_mm: Optional[float] = None

class ULSResult(BaseModel):
    status: str
    max_utilization: float
    M_Ed: Optional[float] = 0.0
    Mb_Rd_kNm: Optional[float] = 0.0
    governing_case: Optional[str] = "ULS_01"
    ltb: Optional[LTBCheck] = None

class SLSResult(BaseModel):
    status: str
    actual_deflection: float
    limit_deflection: float
    deflection_ratio: float
    limit_ratio: float = 200.0

class DesignResult(BaseModel):
    uls: Optional[ULSResult] = None
    sls: Optional[SLSResult] = None

class AnalysisResponse(BaseModel):
    summary: Dict[str, Any]
    detailed: Dict[str, Any]
    design: DesignResult
    governing_case: str
