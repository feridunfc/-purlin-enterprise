import React from "react";
import { Zap, FileDown, ChevronRight } from "lucide-react";
import { buildSupports } from "../services/api";

export default function CalculatePanel({
  onCalculate, isDisabled, selectedSection,
  status, onGenerateReport, showReportButton, geometry,
}) {
  const spans    = geometry?.spans || [6.0];
  const supports = buildSupports(spans, geometry?.supportCondition);
  const mode     = geometry?.mode || "simple";

  const modeLabel = {
    simple:        "Simple Beam",
    simple_sag:    "Simple + Sag Rod",
    continuous:    `Continuous (${spans.length} spans)`,
    continuous_sag:`Continuous + Sag Rod (${spans.length} spans)`,
  }[mode] || mode;

  return (
    <div className="pe-card pe-calc-panel">
      <div className="pe-calc-panel__top">
        {/* Section + mode info */}
        <div className="pe-calc-info">
          <div className="pe-calc-section-pill">
            {selectedSection ? (
              <>
                <div className="pe-calc-section-pill__dot" />
                <span className="pe-mono">{selectedSection.name}</span>
                <span className="pe-muted pe-small" style={{ marginLeft: 4 }}>
                  {selectedSection.h_mm}×{selectedSection.b_mm}mm · {selectedSection.G_kgpm?.toFixed(1)} kg/m
                </span>
              </>
            ) : (
              <>
                <div className="pe-calc-section-pill__dot pe-calc-section-pill__dot--empty" />
                <span className="pe-muted pe-small">No section selected — pick from library</span>
              </>
            )}
          </div>
          <div className="pe-calc-meta">
            <span className="pe-calc-meta__mode">{modeLabel}</span>
            <span className="pe-calc-meta__sep">·</span>
            <span className="pe-calc-meta__sup pe-mono">
              {spans.length} span{spans.length > 1 ? "s" : ""} · {supports.length} supports: [{supports.join(", ")}]
            </span>
          </div>
        </div>

        {/* Calculate button */}
        <button className="pe-calc-btn" onClick={onCalculate}
          disabled={isDisabled || status.loading}>
          {status.loading ? (
            <><span className="pe-spinner" /><span>Analysing…</span></>
          ) : (
            <><Zap size={18} /><span>CALCULATE</span><ChevronRight size={16} className="pe-calc-btn__arrow" /></>
          )}
        </button>
      </div>

      {status.error && (
        <div className="pe-alert pe-alert--bad" style={{ marginTop: 12 }}>
          <span>⚠</span><span>{status.error}</span>
        </div>
      )}
      {status.success && (
        <div className="pe-alert pe-alert--ok" style={{ marginTop: 12 }}>
          <span>✓</span><span>Analysis complete — results below</span>
        </div>
      )}

      {showReportButton && (
        <button className="pe-btn pe-btn--ghost pe-report-btn" onClick={onGenerateReport}>
          <FileDown size={14} />
          Generate Report (HTML / PDF / LaTeX / JSON)
        </button>
      )}
    </div>
  );
}
