"""
BACKEND PATCH — purlin_bridge.py  (1 line fix)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
PROBLEM:
  Pydantic strips extra fields from LoadLayer on model_dump().
  After model_dump, each load item is: {"name", "type", "value"}.
  Bridge._process_loads reads q_gravity_kn_m → not present → 0.0.
  FEM engine receives zero loads → moment = 0 → design trivially passes.

ROOT CAUSE (purlin_bridge.py line ~156):
  "q_gravity_kn_m": abs(float(lc.get("q_gravity_kn_m") or lc.get("G_kn_m") or 0.0))
  ↑ Neither field exists after model_dump. Result = 0.

FIX: Add "or lc.get("value")" as final fallback:
"""

# ── BEFORE (purlin_bridge.py ~line 153-159) ─────────────────────────────────
BEFORE = """
                if isinstance(lc, dict):
                    name = lc.get("name") or f"LC_{i+1}"
                    processed_loads[name] = {
                        "name": name,
                        "q_gravity_kn_m": abs(float(lc.get("q_gravity_kn_m") or lc.get("G_kn_m") or 0.0)),
                        "q_wind_kn_m": abs(float(lc.get("q_wind_kn_m") or lc.get("W_kn_m") or 0.0)),
                        "type": lc.get("type", "ULS")
                    }
"""

# ── AFTER (1-line change, marked with # ← PATCH) ────────────────────────────
AFTER = """
                if isinstance(lc, dict):
                    name = lc.get("name") or f"LC_{i+1}"
                    processed_loads[name] = {
                        "name": name,
                        "q_gravity_kn_m": abs(float(lc.get("q_gravity_kn_m") or lc.get("G_kn_m") or lc.get("value") or 0.0)),  # ← PATCH
                        "q_wind_kn_m": abs(float(lc.get("q_wind_kn_m") or lc.get("W_kn_m") or 0.0)),
                        "type": lc.get("type", "ULS")
                    }
"""

# ── WHY THIS WORKS ──────────────────────────────────────────────────────────
# Frontend sends:  { name:"ULS_01", type:"dead", value:0.675 }
# After Pydantic model_dump, extras (q_gravity_kn_m) are stripped.
# Bridge now reads `lc.get("value") = 0.675` as q_gravity_kn_m.
# LoadCase(q_gravity_kn_m=0.675) → LoadProjector → FEM receives correct load.

# ── ALSO PATCH: design_code from payload (purlin_api_v5.py ~line 188) ───────
# Currently hardcoded as "EC3":
#   ctx = build_design_context(bridge_out.design_payload, design_code="EC3")
#
# Fix:
#   design_code = (payload.design_settings.code
#                  if payload.design_settings else "EC3")
#   ctx = build_design_context(bridge_out.design_payload, design_code=design_code)

# ── DB PATH (optional, for production) ───────────────────────────────────────
# In purlin_api_v5.py and purlin_api.py, replace:
#   repo = SectionRepository("steel_profiles.db")
# With:
#   import os
#   DB_PATH = os.environ.get("DB_PATH", "steel_profiles.db")
#   repo = SectionRepository(DB_PATH)
#
# Then start server with: DB_PATH=/absolute/path/to/steel_profiles.db uvicorn ...
