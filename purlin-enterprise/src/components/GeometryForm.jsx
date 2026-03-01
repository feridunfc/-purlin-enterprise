/**
 * GeometryForm.jsx — 4 Analysis Modes
 *
 * Modes:
 *  1. simple           → 1 span
 *  2. simple_sag       → 1 span + sag rod active
 *  3. continuous       → N spans
 *  4. continuous_sag   → N spans + sag rod active
 *
 * geometry state shape:
 *  { spans: number[], spacing: number, roofAngle: number,
 *    supportCondition: string, sagRodEnabled: boolean }
 */
import React from "react";
import { Ruler, Plus, Trash2 } from "lucide-react";

const MODES = [
  { id: "simple",        label: "Simple Beam",          sub: "1 span" },
  { id: "simple_sag",    label: "Simple + Sag Rod",     sub: "1 span + lateral restraint" },
  { id: "continuous",    label: "Continuous Beam",      sub: "2+ spans" },
  { id: "continuous_sag",label: "Continuous + Sag Rod", sub: "2+ spans + lateral restraint" },
];

const SUPPORT_OPTIONS = [
  { value: "pinned-roller", label: "Pinned + Roller (Simply Supported)" },
  { value: "fixed-roller",  label: "Fixed + Roller" },
  { value: "fixed-fixed",   label: "Fixed + Fixed" },
];

export default function GeometryForm({ geometry, onGeometryChange, validationErrors }) {
  const set = (key, val) => onGeometryChange({ ...geometry, [key]: val });

  const mode = geometry.mode || "simple";
  const isContinuous = mode === "continuous" || mode === "continuous_sag";
  const hasSagRod    = mode === "simple_sag" || mode === "continuous_sag";

  const handleModeChange = (newMode) => {
    const isCont = newMode === "continuous" || newMode === "continuous_sag";
    let spans = geometry.spans || [6.0];
    // Ensure at least 2 spans for continuous
    if (isCont && spans.length < 2) spans = [spans[0] || 6.0, spans[0] || 6.0];
    // Trim to 1 span for simple
    if (!isCont && spans.length > 1) spans = [spans[0]];
    onGeometryChange({ ...geometry, mode: newMode, spans });
  };

  const addSpan = () => {
    const last = geometry.spans?.slice(-1)[0] || 6.0;
    set("spans", [...(geometry.spans || [6.0]), last]);
  };

  const removeSpan = (i) => {
    const s = (geometry.spans || [6.0]).filter((_, idx) => idx !== i);
    set("spans", s.length >= 2 ? s : s);
  };

  const updateSpan = (i, val) => {
    const s = [...(geometry.spans || [6.0])];
    s[i] = parseFloat(val) || 0;
    set("spans", s);
  };

  const spans = geometry.spans || [6.0];

  return (
    <div className="pe-card--sidebar pe-section">
      <div className="pe-card__header">
        <div className="pe-card__title">
          <span className="pe-card__title-dot" />
          Geometry & Analysis Mode
        </div>
        <Ruler size={13} color="var(--muted)" />
      </div>

      {/* ─ Mode tabs ─────────────────────────────── */}
      <div className="pe-mode-grid">
        {MODES.map(m => (
          <button
            key={m.id}
            className={`pe-mode-btn ${mode === m.id ? "active" : ""}`}
            onClick={() => handleModeChange(m.id)}
          >
            <span className="pe-mode-btn__label">{m.label}</span>
            <span className="pe-mode-btn__sub">{m.sub}</span>
          </button>
        ))}
      </div>

      {hasSagRod && (
        <div className="pe-sag-badge">
          <span className="pe-sag-badge__dot" />
          Sag rod lateral restraint active
        </div>
      )}

      <div className="pe-stack">
        {/* ─ Spans ─────────────────────────────────── */}
        {isContinuous ? (
          <div className="pe-field">
            <label>
              Spans ({spans.length} span{spans.length > 1 ? "s" : ""})
              <span className="pe-label-hint">supports = {spans.length + 1} nodes</span>
            </label>
            <div className="pe-spans-list">
              {spans.map((s, i) => (
                <div className="pe-span-row" key={i}>
                  <span className="pe-span-label pe-mono">L{i + 1}</span>
                  <div className="pe-input-group" style={{ flex: 1 }}>
                    <input
                      className="pe-input pe-input--sm"
                      type="number" step="0.5" min="0.5" max="30"
                      value={s}
                      onChange={e => updateSpan(i, e.target.value)}
                    />
                    <span className="pe-input-unit">m</span>
                  </div>
                  {spans.length > 2 && (
                    <button className="pe-span-del" onClick={() => removeSpan(i)}>
                      <Trash2 size={12} />
                    </button>
                  )}
                </div>
              ))}
              <button className="pe-span-add" onClick={addSpan}>
                <Plus size={12} /> Add span
              </button>
            </div>
            {validationErrors?.spans && (
              <div className="pe-validation-error">{validationErrors.spans}</div>
            )}
          </div>
        ) : (
          <div className="pe-field">
            <label>Span Length</label>
            <div className="pe-input-group">
              <input
                className="pe-input"
                type="number" step="0.5" min="1" max="30"
                value={spans[0] || 6.0}
                onChange={e => set("spans", [parseFloat(e.target.value) || 0])}
              />
              <span className="pe-input-unit">m</span>
            </div>
            {validationErrors?.spans && (
              <div className="pe-validation-error">{validationErrors.spans}</div>
            )}
          </div>
        )}

        {/* ─ Spacing + Angle ───────────────────────── */}
        <div className="pe-grid-2">
          <div className="pe-field">
            <label>Spacing</label>
            <div className="pe-input-group">
              <input
                className="pe-input"
                type="number" step="0.1" min="0.1" max="10"
                value={geometry.spacing}
                onChange={e => set("spacing", parseFloat(e.target.value) || 0)}
              />
              <span className="pe-input-unit">m</span>
            </div>
            {validationErrors?.spacing && (
              <div className="pe-validation-error">{validationErrors.spacing}</div>
            )}
          </div>
          <div className="pe-field">
            <label>Roof Angle</label>
            <div className="pe-input-group">
              <input
                className="pe-input"
                type="number" step="1" min="0" max="45"
                value={geometry.roofAngle}
                onChange={e => set("roofAngle", parseFloat(e.target.value) || 0)}
              />
              <span className="pe-input-unit">°</span>
            </div>
          </div>
        </div>

        {/* ─ Support conditions ────────────────────── */}
        <div className="pe-field">
          <label>
            End Support Conditions
            {isContinuous && <span className="pe-label-hint">interior nodes = roller</span>}
          </label>
          <select
            className="pe-select"
            value={geometry.supportCondition || "pinned-roller"}
            onChange={e => set("supportCondition", e.target.value)}
          >
            {SUPPORT_OPTIONS.map(o =>
              <option key={o.value} value={o.value}>{o.label}</option>
            )}
          </select>
        </div>
      </div>
    </div>
  );
}
