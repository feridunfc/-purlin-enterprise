"""
FILE: purlin_design_dispatcher.py
MODULE: Design Engine Adapter
PURPOSE: Adapts FEM + Bridge outputs to Unified Structural Design Engine
STATUS: FINAL FIXED (L_cr Patch Applied)
"""

from typing import Dict, Any, Tuple

from structural_design_engine import (
    DesignEngineFactory,
    StructuralDesigner,
    SectionProperties,
    DesignInput,
    DesignStandard,
    SectionShape,
    MaterialGrade
)


# =============================================================================
# DESIGN DISPATCHER
# =============================================================================
class DesignDispatcher:
    """
    Adapter layer between:
      - FEM Core (purlin_core)
      - Unified Design Engine (structural_design_engine)
    """

    def __init__(self, ctx: Any):
        """
        ctx is BridgeOutput (from DataBridge)
        """
        self.ctx = ctx

    # -------------------------------------------------------------------------
    # PUBLIC API
    # -------------------------------------------------------------------------
    def run_design(
        self,
        section_payload: Dict,
        analysis_results: Dict,
        serviceability_summary: Dict
    ) -> Dict:
        """
        Main entry point called by FastAPI.
        """

        # 1. Governing load effect (robust FEM parsing)
        governing_case, max_M = self._extract_governing_moment(analysis_results)

        # 2. Build unified SectionProperties
        section = self._build_section(section_payload)

        # 3. Select design standard
        standard = self._select_standard()

        # 4. Prepare unified DesignInput
        # L_cr calculation moved here to ensure visibility
        span_mm = float(section_payload.get("span_mm", 6000.0))
        l_cr_factor = float(section_payload.get("L_cr_factor", 1.0))
        l_cr_val = span_mm * l_cr_factor

        design_input = DesignInput(
            section=section,
            standard=standard,
            loads={
                "M_y": max_M,
                "V_y": 0.0,
                "delta": float(serviceability_summary.get("actual_deflection", 0.0))
            },
            geometry={
                "L_span": span_mm,
                "L_cr": l_cr_val
            },
            options={
                "consider_ltb": True,
                "consider_deflection": True
            }
        )

        # 5. Run unified engine
        engine = DesignEngineFactory.create_engine(
            section=section,
            standard=standard
        )
        designer = StructuralDesigner(engine)
        result = designer.run_design(design_input)

        # 6. Map result back to API contract (LOCKED)
        # FIX: Passing L_cr explicitly to the mapper
        uls = self._map_uls(result, governing_case, max_M, L_cr=l_cr_val)

        return {
            "uls": uls,
            "sls": serviceability_summary,
            "meta": result.metadata
        }

    # -------------------------------------------------------------------------
    # INTERNAL HELPERS
    # -------------------------------------------------------------------------
    def _extract_governing_moment(self, analysis_results: Dict) -> Tuple[str, float]:
        summary = analysis_results.get("summary", {})
        max_m = 0.0
        governing_case = "ULS_01"

        for case_name, res in summary.items():
            if not isinstance(res, dict):
                continue

            m = abs(float(res.get("M_max_major_kNm", 0.0)))
            if m > max_m:
                max_m = m
                governing_case = case_name

        return governing_case, max_m

    def _build_section(self, section_payload: Dict) -> SectionProperties:
        # Shape detection
        fam = str(section_payload.get("family", "IPE")).upper()
        if fam.startswith("C") or fam.startswith("Z"):
            shape = SectionShape.C_CHANNEL
            is_cold_formed = True
        else:
            shape = SectionShape.I_BEAM
            is_cold_formed = False

        # Material mapping
        grade_map = {
            "S235": MaterialGrade.S235,
            "S275": MaterialGrade.S275,
            "S355": MaterialGrade.S355,
            "A36": MaterialGrade.A36,
        }
        mat_str = str(section_payload.get("material", "S235")).upper()
        material = grade_map.get(mat_str, MaterialGrade.S235)

        return SectionProperties(
            name=section_payload.get("name", "Unknown"),
            shape=shape,
            is_cold_formed=is_cold_formed,
            material=material,
            A_mm2=float(section_payload.get("A_mm2", 0.0)),
            Iy_mm4=float(section_payload.get("Iy_mm4", 0.0)),
            Iz_mm4=float(section_payload.get("Iz_mm4", 0.0)),
            It_mm4=float(section_payload.get("It_mm4", 0.0)),
            Iw_mm6=float(section_payload.get("Iw_mm6", 0.0)),
            Wy_el_mm3=float(section_payload.get("Wy_mm3", 0.0)),
            Wy_pl_mm3=float(section_payload.get("W_pl_y_mm3", 0.0)),
            h_mm=float(section_payload.get("h_mm", 0.0)),
            b_mm=float(section_payload.get("b_mm", 0.0)),
            tw_mm=float(section_payload.get("t_mm", 0.0)),
            tf_mm=float(section_payload.get("tf_mm", section_payload.get("t_mm", 0.0))),
            r_mm=float(section_payload.get("r_mm", 0.0)),
        )

    def _select_standard(self) -> DesignStandard:
        code = str(getattr(self.ctx, "meta", {}).get("design_code", "EC3")).upper()
        if "LRFD" in code: return DesignStandard.AISC_LRFD
        if "ASD" in code: return DesignStandard.AISC_ASD
        return DesignStandard.EC3

    def _map_uls(
        self,
        result,
        governing_case: str,
        M_Ed: float,
        L_cr: float = 0.0  # FIX: Added L_cr parameter
    ) -> Dict:
        """
        Converts unified DesignResult to API ULS format.
        """
        # Pick bending/flexure check robustly (AISC may label as 'Flexure', etc.)
        bend_check = next(
            (
                c for c in result.checks
                if any(k in str(getattr(c, "name", "")).lower() for k in ["bending", "flexure", "moment"])
            ),
            None
        )

        # Fallback: if still None, pick the check with the largest numeric capacity
        if bend_check is None and getattr(result, "checks", None):
            best = None
            best_cap = -1.0
            for c in result.checks:
                cap = getattr(c, "capacity", None)
                try:
                    cap_f = float(cap) if cap is not None else -1.0
                except Exception:
                    cap_f = -1.0
                if cap_f > best_cap:
                    best_cap = cap_f
                    best = c
            bend_check = best
# Logic: If engine returns L_cr in stability dict, use it. 
        # Otherwise use the fallback passed from inputs.
        engine_lcr = result.stability.get("L_cr")
        final_lcr = engine_lcr if engine_lcr else L_cr

        return {
            "status": result.status.value,
            "max_utilization": result.overall_utilization,
            "M_Ed": M_Ed,
            "Mb_Rd_kNm": (
                bend_check.capacity / 1e6 if bend_check else 0.0
            ),
            "governing_case": governing_case,
            "ltb": {
                "chi_LT": result.stability.get("chi_LT"),
                "M_cr_kNm": (
                    result.stability.get("M_cr") / 1e6
                    if result.stability.get("M_cr")
                    else 0.0
                ),
                # FIX: Explicitly mapping L_cr to schema
                "L_cr_mm": final_lcr
            }
        }
