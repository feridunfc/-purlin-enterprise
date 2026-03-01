/**
 * Optimizer.jsx — Section Library from GET /profiles
 *
 * DB families (from steel_profiles.db):
 *   HOT_ROLLED:  IPE (18), HEA (14), IPN (17), UPN (18)
 *   COLD_FORMED: C (23), Z (14)
 *   Total: 104 sections
 *
 * Handles both response shapes:
 *   - Array:                  [{ name, family, ... }, ...]
 *   - Object with profiles:   { profiles: [...] }
 */
import React, { useState, useEffect, useMemo, useCallback } from "react";
import { ChevronUp, ChevronDown, Check, RefreshCw, AlertTriangle } from "lucide-react";
import API_CLIENT, { normalizeDBSection } from "../services/api";

// DB families — "All" added for filter
const FAMILIES = ["All", "IPE", "HEA", "IPN", "UPN", "C", "Z"];

const TypeBadge = ({ type }) => (
  <span className={`pe-type-badge ${type === "COLD_FORMED" ? "pe-type-badge--cf" : "pe-type-badge--hr"}`}>
    {type === "COLD_FORMED" ? "CF" : "HR"}
  </span>
);

export default function Optimizer({ selectedSection, onSectionSelect }) {
  const [sections,  setSections]  = useState([]);
  const [loading,   setLoading]   = useState(true);
  const [error,     setError]     = useState(null);
  const [filter,    setFilter]    = useState({ family: "All", minH: "", maxH: "" });
  const [sortKey,   setSortKey]   = useState("h_mm");
  const [sortDir,   setSortDir]   = useState("asc");

  // ─── Fetch /profiles ──────────────────────────────────
  const fetchProfiles = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await API_CLIENT.get("/profiles");
      // Handle both response shapes
      const raw = Array.isArray(res.data)
        ? res.data
        : Array.isArray(res.data?.profiles)
          ? res.data.profiles
          : [];
      setSections(raw.map(normalizeDBSection));
    } catch (err) {
      console.error("[Optimizer] /profiles failed:", err);
      setError("Could not load section library. Check backend connection.");
      setSections([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchProfiles(); }, [fetchProfiles]);

  // ─── Filter + sort ─────────────────────────────────────
  const filtered = useMemo(() => sections
    .filter(s => filter.family === "All" || s.family === filter.family)
    .filter(s => !filter.minH || s.h_mm >= parseFloat(filter.minH))
    .filter(s => !filter.maxH || s.h_mm <= parseFloat(filter.maxH))
    .sort((a, b) => {
      const d = sortDir === "asc" ? 1 : -1;
      return d * (a[sortKey] > b[sortKey] ? 1 : a[sortKey] < b[sortKey] ? -1 : 0);
    }),
  [sections, filter, sortKey, sortDir]);

  const toggleSort = (k) => {
    if (sortKey === k) setSortDir(d => d === "asc" ? "desc" : "asc");
    else { setSortKey(k); setSortDir("asc"); }
  };

  const SortBtn = ({ k, label }) => (
    <button className="pe-th-btn" onClick={() => toggleSort(k)}>
      {label}
      <span className="pe-sort-icons">
        <ChevronUp  size={9} style={{ opacity: sortKey === k && sortDir === "asc"  ? 1 : 0.25 }} />
        <ChevronDown size={9} style={{ opacity: sortKey === k && sortDir === "desc" ? 1 : 0.25 }} />
      </span>
    </button>
  );

  return (
    <div className="pe-optimizer pe-card--sidebar">
      <div className="pe-card__header">
        <div className="pe-card__title">
          <span className="pe-card__title-dot" />
          Section Library
        </div>
        <button className="pe-refresh-btn" onClick={fetchProfiles}
          disabled={loading} title="Reload from DB">
          <RefreshCw size={13} className={loading ? "pe-spin-icon" : ""} />
        </button>
      </div>

      {/* Family tabs */}
      <div className="pe-opt-filters">
        <div className="pe-family-tabs">
          {FAMILIES.map(f => (
            <button key={f}
              className={`pe-family-tab ${filter.family === f ? "active" : ""}`}
              onClick={() => setFilter(p => ({ ...p, family: f }))}>
              {f}
            </button>
          ))}
        </div>

        <div className="pe-grid-2">
          <div className="pe-field">
            <label>Min h</label>
            <div className="pe-input-group">
              <input className="pe-input pe-input--sm" type="number" placeholder="0"
                value={filter.minH}
                onChange={e => setFilter(p => ({ ...p, minH: e.target.value }))} />
              <span className="pe-input-unit">mm</span>
            </div>
          </div>
          <div className="pe-field">
            <label>Max h</label>
            <div className="pe-input-group">
              <input className="pe-input pe-input--sm" type="number" placeholder="∞"
                value={filter.maxH}
                onChange={e => setFilter(p => ({ ...p, maxH: e.target.value }))} />
              <span className="pe-input-unit">mm</span>
            </div>
          </div>
        </div>
      </div>

      {/* Status */}
      <div className="pe-opt-count">
        {loading ? (
          <span className="pe-opt-loading">
            <RefreshCw size={11} className="pe-spin-icon" /> Loading from database…
          </span>
        ) : error ? (
          <span className="pe-opt-error"><AlertTriangle size={11} /> {error}</span>
        ) : (
          <span>{filtered.length} / {sections.length} sections · click to select</span>
        )}
      </div>

      {/* Table */}
      <div className="pe-table-wrap">
        {loading ? (
          <div className="pe-table-placeholder">
            {[...Array(7)].map((_, i) =>
              <div key={i} className="pe-skeleton-row" style={{ opacity: 1 - i * 0.12 }} />
            )}
          </div>
        ) : error ? (
          <div className="pe-table-error">
            <AlertTriangle size={20} color="var(--warn)" />
            <p>Backend unavailable.</p>
            <button className="pe-btn pe-btn--ghost"
              style={{ fontSize: 11, padding: "6px 14px" }}
              onClick={fetchProfiles}>Retry</button>
          </div>
        ) : filtered.length === 0 ? (
          <div className="pe-table-error">
            <p style={{ color: "var(--muted)", fontSize: 12 }}>
              {sections.length === 0 ? "No sections found in DB." : "No sections match filters."}
            </p>
          </div>
        ) : (
          <table className="pe-section-table">
            <thead>
              <tr>
                <th><SortBtn k="name"   label="Section"  /></th>
                <th><SortBtn k="h_mm"   label="h (mm)"   /></th>
                <th><SortBtn k="Iy_mm4" label="Iy (cm⁴)" /></th>
                <th><SortBtn k="G_kgpm" label="kg/m"     /></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map(s => {
                const sel = selectedSection?.name === s.name;
                return (
                  <tr key={s.name}
                    className={`pe-section-row ${sel ? "selected" : ""}`}
                    onClick={() => onSectionSelect(sel ? null : s)}>
                    <td className="pe-mono">
                      {sel && <Check size={10} style={{ marginRight: 3, color: "var(--ok)" }} />}
                      {s.name}
                      <TypeBadge type={s.section_type} />
                    </td>
                    <td className="pe-mono">{s.h_mm}</td>
                    <td className="pe-mono">{(s.Iy_mm4 / 1e4).toFixed(1)}</td>
                    <td className="pe-mono">{s.G_kgpm.toFixed(2)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {/* Selected info */}
      {selectedSection && (
        <div className="pe-selected-section">
          <div className="pe-selected-section__label">
            Selected <TypeBadge type={selectedSection.section_type} />
          </div>
          <div className="pe-selected-section__name">{selectedSection.name}</div>
          <div className="pe-selected-section__props">
            <span>{selectedSection.h_mm}×{selectedSection.b_mm} mm</span>
            <span>·</span>
            <span>{selectedSection.G_kgpm?.toFixed(2)} kg/m</span>
            <span>·</span>
            <span>f<sub>y</sub> = {selectedSection.fy_mpa} MPa</span>
            {selectedSection.It_mm4 > 0 && (
              <><span>·</span><span>I<sub>t</sub> = {(selectedSection.It_mm4).toFixed(0)} mm⁴</span></>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
