/**
 * ResultSummary — shows major + minor axis values in cards.
 * Minor values shown as secondary sub-line within same card.
 * No architecture change — additive only.
 */
import React from "react";
import { TrendingUp, MoveHorizontal, Shield } from "lucide-react";
import "../styles/Results.css";

const CHECK_META = {
  bending_moment: {
    label: "Bending Moment",
    unit:  "kNm",
    unitMinor: "kNm",
    icon:  <TrendingUp size={14} />,
    desc:  "ULS Bending Check",
    majorLabel: "My (major)",
    minorLabel: "Mz (minor)",
  },
  shear_force: {
    label: "Shear Force",
    unit:  "kN",
    icon:  <Shield size={14} />,
    desc:  "ULS Shear Check",
  },
  deflection: {
    label: "Deflection",
    unit:  "mm",
    unitMinor: "mm",
    icon:  <MoveHorizontal size={14} />,
    desc:  "SLS Serviceability",
    majorLabel: "δy (major)",
    minorLabel: "δz (minor)",
  },
};

const colorClass = (status, util) =>
  status === "FAIL" ? "bad" :
  status === "WARNING" || util > 0.85 ? "warn" : "ok";

export default function ResultSummary({ results }) {
  if (!results) return null;

  const entries = Object.entries(results).filter(([, v]) => v && typeof v === "object");

  return (
    <div>
      <div className="pe-results-title">
        <span className="pe-card__title-dot" style={{ display: "inline-block" }} />
        &nbsp;Analysis Results
      </div>

      <div className="pe-result-grid">
        {entries.map(([key, check]) => {
          const meta     = CHECK_META[key] || { label: key.replace(/_/g," "), unit:"", desc:"" };
          const cls      = colorClass(check.status, check.utilization);
          const utilPct  = check.utilization ? Math.min(check.utilization * 100, 100) : 0;
          const hasMinor = check.value_minor != null && check.value_minor !== 0;

          return (
            <div key={key} className={`pe-result-card pe-result-card--${cls}`}>
              <div className="pe-result-card__label">{meta.label}</div>

              {/* Major value — big */}
              <div className="pe-result-card__axis-row">
                {meta.majorLabel && (
                  <span className="pe-result-card__axis-tag">
                    {meta.majorLabel}
                  </span>
                )}
                <div className="pe-result-card__value">
                  {typeof check.value === "number" ? check.value.toFixed(2) : "—"}
                  <span className="pe-result-card__unit">{meta.unit}</span>
                </div>
              </div>

              {/* Minor value — secondary */}
              {hasMinor && (
                <div className="pe-result-card__axis-row pe-result-card__axis-row--minor">
                  {meta.minorLabel && (
                    <span className="pe-result-card__axis-tag pe-result-card__axis-tag--minor">
                      {meta.minorLabel}
                    </span>
                  )}
                  <div className="pe-result-card__value pe-result-card__value--minor">
                    {check.value_minor.toFixed(2)}
                    <span className="pe-result-card__unit">{meta.unitMinor}</span>
                  </div>
                </div>
              )}

              {/* Utilization bar */}
              {check.utilization != null && (
                <div className="pe-util-bar" style={{ marginTop: 10 }}>
                  <div
                    className={`pe-util-fill pe-util-fill--${cls}`}
                    style={{ width: `${utilPct}%` }}
                  />
                </div>
              )}

              <div className="pe-result-card__footer">
                <span className="pe-util-pct pe-mono">
                  {check.utilization != null
                    ? `${(check.utilization * 100).toFixed(1)}% utilized`
                    : meta.desc}
                </span>
                <span className={`pe-badge pe-badge--${cls}`}>
                  {check.status === "OK" ? "PASS" : check.status || "OK"}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
