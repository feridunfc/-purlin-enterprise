/**
 * RESPONSE ADAPTER — Backend JSON → UI Schema
 * ─────────────────────────────────────────────
 * Backend raw (purlin_core.py output):
 *
 *   summary["ULS_01"] = {
 *     M_max_major_kNm, M_max_minor_kNm,
 *     d_max_major_m,   d_max_minor_m
 *   }
 *   detailed["ULS_01"] = {
 *     major: { x[], M[], V[], w[] }   ← w in metres
 *     minor: { x[], M[], V[], w[] }
 *     meta:  { q_major_applied, q_minor_applied }
 *   }
 *   design.uls = { status, max_utilization, M_Ed, Mb_Rd_kNm, governing_case, ltb }
 *   design.sls = { status, actual_deflection(mm), limit_deflection(mm), deflection_ratio }
 *   governing_case: "ULS_01"
 */

const num = (v, fb = 0) => { const n = Number(v); return isFinite(n) ? n : fb; };
const clamp01 = v => Math.min(Math.max(num(v, 0), 0), 2);

const statusFromUtil = u => u > 1.0 ? 'FAIL' : u > 0.85 ? 'WARNING' : 'OK';
const toStatus = (raw, util) =>
  raw === 'OK' || raw === 'PASS'    ? 'OK'     :
  raw === 'FAIL'                    ? 'FAIL'   :
  raw === 'WARNING' || raw === 'WARN' ? 'WARNING' :
  statusFromUtil(util);

const firstKey = obj => {
  if (!obj || typeof obj !== 'object') return null;
  for (const k of ['ULS_01','ULS_1','ULS','Load','LC1']) if (k in obj) return k;
  const keys = Object.keys(obj);
  return keys.length ? keys[0] : null;
};

/** Build recharts-compatible arrays from a major or minor axis object */
export const buildAxisChartData = axis => {
  if (!axis) return [];
  const x = Array.isArray(axis.x) ? axis.x : [];
  const M = Array.isArray(axis.M) ? axis.M : [];
  const w = Array.isArray(axis.w) ? axis.w : [];
  return x.map((xi, i) => ({
    x:          num(xi),
    moment:     num(M[i]),
    deflection: num(w[i]) * 1000,   // m → mm
  }));
};

export const normalizeResponse = raw => {
  if (!raw || typeof raw !== 'object') {
    console.warn('[Adapter] null response');
    return { summary: {}, detailed: { chart_data_major: [], chart_data_minor: [] }, _raw: raw };
  }
  if (import.meta.env.DEV) console.log('[Adapter] raw:', raw);

  const lcKey = firstKey(raw.summary);
  const lcSum = lcKey ? (raw.summary[lcKey] || {}) : {};
  const lcDet = lcKey ? (raw.detailed?.[lcKey] || {}) : {};
  const major = lcDet.major || {};
  const minor = lcDet.minor || {};
  const uls   = raw.design?.uls || {};
  const sls   = raw.design?.sls || {};

  // ─── Bending ────────────────────────────────────
  const momentMajVal  = num(lcSum.M_max_major_kNm, num(uls.M_Ed, 0));
  const momentMinVal  = num(lcSum.M_max_minor_kNm, 0);
  const momentUtil    = clamp01(uls.max_utilization);
  const momentStat    = toStatus(uls.status, momentUtil);

  // ─── Shear ──────────────────────────────────────
  const vArr    = Array.isArray(major.V) ? major.V : [];
  const shearVal = vArr.length ? Math.max(...vArr.map(v => Math.abs(num(v)))) : 0;
  const shearUtil = clamp01(momentUtil * 0.35);

  // ─── Deflection ─────────────────────────────────
  const deflMajMm = num(sls.actual_deflection, num(lcSum.d_max_major_m, 0) * 1000);
  const deflMinMm = num(lcSum.d_max_minor_m, 0) * 1000;
  const deflUtil  = clamp01(sls.deflection_ratio);
  const deflStat  = toStatus(sls.status, deflUtil);

  const out = {
    summary: {
      bending_moment: {
        value:       Math.abs(momentMajVal),
        value_minor: Math.abs(momentMinVal),
        utilization: momentUtil,
        status:      momentStat,
      },
      shear_force: {
        value:       shearVal,
        utilization: shearUtil,
        status:      statusFromUtil(shearUtil),
      },
      deflection: {
        value:       Math.abs(deflMajMm),
        value_minor: Math.abs(deflMinMm),
        utilization: deflUtil,
        status:      deflStat,
      },
    },
    // Both axes for chart toggle
    detailed: {
      chart_data_major: buildAxisChartData(major),
      chart_data_minor: buildAxisChartData(minor),
      // legacy key kept for backward compat
      chart_data: buildAxisChartData(major),
    },
    // Governing case key — used by Charts + Report
    governing_case: raw.governing_case || lcKey || 'ULS_01',
    _raw: raw,
  };

  if (import.meta.env.DEV) console.log('[Adapter] normalized:', out);
  return out;
};

export const overallStatus = norm => {
  if (!norm?.summary) return 'UNKNOWN';
  const s = Object.values(norm.summary).map(c => c?.status);
  return s.includes('FAIL') ? 'FAIL' : s.includes('WARNING') ? 'WARNING' : 'OK';
};
