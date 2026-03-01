/**
 * API SERVICE — Purlin Enterprise
 * Source: purlin_schemas.py + purlin_bridge.py + purlin_core.py
 *
 * PAYLOAD CONTRACT (POST /calculate):
 *   geometry.spans[]   : number[]    (metres)
 *   geometry.supports[]: string[]    length MUST = spans.length + 1
 *   geometry.spacing   : number      (metres)
 *   geometry.roof_angle: number      (degrees)
 *   section            : full DB row
 *   loads              : [{ name, type, value, q_gravity_kn_m, q_wind_kn_m }]
 *                         value is kN/m (converted from kN/m²)
 *   design_settings    : { code: "EC3"|"LRFD"|"ASD",
 *                          sag_rod: "none"|"1_row"|"2_rows" }
 *   restraints         : { sag_rod: { exists: bool, purlin_spacing_m: number } }
 *
 * LOAD NAME RULE: must contain "ULS" → DesignDispatcher only processes ULS cases
 * BRIDGE BUG: Pydantic strips extras; bridge reads q_gravity_kn_m as fallback.
 *   Workaround: also send `value` = gravity kN/m.
 *   Apply BACKEND_PATCH.py for full fix.
 */

import axios from 'axios';
import { normalizeResponse } from './responseAdapter';

// ─── Client ───────────────────────────────────────────────
const BASE_URL = import.meta.env.VITE_API_URL    || 'http://13.63.29.197:8001';
const PREFIX   = import.meta.env.VITE_API_PREFIX || '';

export const API_CLIENT = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

if (import.meta.env.DEV) {
  API_CLIENT.interceptors.request.use(cfg => {
    console.group(`[API] ▶ ${cfg.method?.toUpperCase()} ${cfg.url}`);
    try { console.log(JSON.parse(cfg.data)); } catch { console.log(cfg.data); }
    console.groupEnd();
    return cfg;
  });
  API_CLIENT.interceptors.response.use(
    r   => { console.log(`[API] ✓ ${r.status}`); return r; },
    err => {
      console.error('[API] ✗', err.response?.status, err.response?.data ?? err.message);
      return Promise.reject(err);
    }
  );
}

// ─── Enums (source: purlin_schemas.py) ───────────────────
export const VALID_CODES    = ['EC3', 'ASD', 'LRFD'];
export const VALID_SAG_RODS = ['none', '1_row', '2_rows'];

// ─── Support array builder ────────────────────────────────
// spans.length + 1 supports required.
// End conditions from supportCondition, interior = "roller".
export const buildSupports = (spans, supportCondition = 'pinned-roller') => {
  const count = (spans?.length || 1) + 1;
  const parts = supportCondition.split('-'); // e.g. ["pinned","roller"]
  const left  = parts[0] || 'pinned';
  const right = parts[1] || 'roller';
  const supports = [];
  for (let i = 0; i < count; i++) {
    if (i === 0)         supports.push(left);
    else if (i === count - 1) supports.push(right);
    else                 supports.push('roller');   // interior nodes
  }
  return supports;
};

// ─── Client-side validation ───────────────────────────────
export const validateFormData = (formData) => {
  const errors = {};
  const spans = formData.spans || [];

  if (spans.length === 0) {
    errors.spans = 'At least one span is required.';
  } else if (spans.some(s => Number(s) <= 0)) {
    errors.spans = 'All span lengths must be greater than zero.';
  }

  if (Number(formData.spacing) <= 0) {
    errors.spacing = 'Spacing must be greater than zero.';
  }

  const supports = buildSupports(spans, formData.supportCondition);
  if (supports.length !== spans.length + 1) {
    errors.supports = `Support count (${supports.length}) must equal spans + 1 (${spans.length + 1}).`;
  }

  return errors; // {} = valid
};

// ─── Request formatter ────────────────────────────────────
export const formatCalculateRequest = (formData) => {
  const spans    = (formData.spans || [6.0]).map(Number);
  const spacing  = Number(formData.spacing ?? 1.5);
  const loadMap  = formData.loads || {};
  const ds       = formData.design_settings || {};
  const sec      = formData.section || {};
  const mode     = formData.mode || 'simple';

  // kN/m² → kN/m
  const deadKNm  = Number(loadMap.dead || 0) * spacing;
  const snowKNm  = Number(loadMap.snow || 0) * spacing;
  const windKNm  = Number(loadMap.wind || 0) * spacing;

  // dead + snow = gravity component (bridge projects with roof angle)
  const qGravity = Math.max(deadKNm + snowKNm, 0);
  const qWind    = Math.max(windKNm, 0);

  // Enum guards
  const code   = VALID_CODES.includes(ds.code)       ? ds.code    : 'EC3';
  const sagRod = VALID_SAG_RODS.includes(ds.sag_rod) ? ds.sag_rod : 'none';

  // Sag rod restraint
  const sagRodEnabled = mode === 'simple_sag' || mode === 'continuous_sag';

  // supports[] — length = spans.length + 1
  const supports = buildSupports(spans, formData.supportCondition);

  return {
    geometry: {
      spans,
      spacing,
      roof_angle: Number(formData.roofAngle ?? 0),
      supports,
    },

    // SectionInput — weight_kg_m has alias G_kgpm (populate_by_name=True)
    section: {
      name:        sec.name   || '',
      family:      sec.family || 'IPE',
      h_mm:        Number(sec.h_mm   || 0),
      b_mm:        Number(sec.b_mm   || 0),
      t_mm:        Number(sec.t_mm   || 0),
      Iy_mm4:      Number(sec.Iy_mm4 || 0),
      Iz_mm4:      Number(sec.Iz_mm4 || 0),
      weight_kg_m: Number(sec.G_kgpm || sec.weight_kg_m || 0),
      fy_mpa:      Number(sec.fy_mpa || 235),
    },

    // Load case — name MUST contain "ULS" for DesignDispatcher
    // Send both Pydantic-valid `value` and bridge-expected `q_gravity_kn_m`
    loads: [{
      name:            'ULS_01',
      type:            'dead',
      value:           Math.max(qGravity, 0.01),
      q_gravity_kn_m:  Math.max(qGravity, 0.01),
      q_wind_kn_m:     qWind,
    }],

    design_settings: { code, sag_rod: sagRod },

    // Restraints — controls lateral restraint in FEM (purlin_bridge reads this)
    restraints: {
      sag_rod: {
        exists:           sagRodEnabled,
        purlin_spacing_m: sagRodEnabled ? spacing : 0,
      },
    },
  };
};

// ─── calculate() ──────────────────────────────────────────
export const calculate = async (formData) => {
  const payload = formatCalculateRequest(formData);
  const res     = await API_CLIENT.post(`${PREFIX}/calculate`, payload);
  return normalizeResponse(res.data);
};

// ─── DB section normalizer (GET /profiles) ────────────────
// DB columns: name, family, section_type, h_mm, b_mm, c_mm, t_mm,
//             tw_mm, tf_mm, A_mm2, Iy_mm4, Iz_mm4, It_mm4,
//             Wy_mm3, Wz_mm3, G_kgpm, Iw_mm6, r_mm
export const normalizeDBSection = (s) => ({
  name:         String(s.name         || ''),
  family:       String(s.family       || 'IPE'),
  section_type: String(s.section_type || 'HOT_ROLLED'),
  h_mm:   Number(s.h_mm   || 0),
  b_mm:   Number(s.b_mm   || 0),
  c_mm:   Number(s.c_mm   || 0),
  t_mm:   Number(s.t_mm   || 0),
  tw_mm:  Number(s.tw_mm  || s.t_mm || 0),
  tf_mm:  Number(s.tf_mm  || s.t_mm || 0),
  r_mm:   Number(s.r_mm   || 0),
  A_mm2:  Number(s.A_mm2  || 0),
  Iy_mm4: Number(s.Iy_mm4 || 0),
  Iz_mm4: Number(s.Iz_mm4 || 0),
  It_mm4: Number(s.It_mm4 || 0),
  Iw_mm6: Number(s.Iw_mm6 || 0),
  Wy_mm3: Number(s.Wy_mm3 || 0),
  Wz_mm3: Number(s.Wz_mm3 || 0),
  G_kgpm:      Number(s.G_kgpm || s.weight_kg_m || 0),
  weight_kg_m: Number(s.G_kgpm || s.weight_kg_m || 0),
  fy_mpa: Number(s.fy_mpa || 235),
});

export default API_CLIENT;
