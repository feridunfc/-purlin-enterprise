import React from "react";
import { Activity, RotateCcw, Cpu } from "lucide-react";

export default function Header({ backendStatus, onReset }) {
  const isOnline = backendStatus === "online";
  const isChecking = backendStatus === "checking";

  return (
    <header className="pe-header">
      <div className="pe-header__logo">
        <div className="pe-header__icon">
          <Cpu size={18} strokeWidth={1.5} />
        </div>
        <div>
          <div className="pe-header__name">Purlin Enterprise</div>
          <div className="pe-header__sub">EC3 Structural Analysis</div>
        </div>
      </div>

      <div className="pe-header__right">
        <div className={`pe-status-pill ${isOnline ? "pe-status-pill--ok" : isChecking ? "pe-status-pill--check" : "pe-status-pill--bad"}`}>
          <span className="pe-status-dot" />
          <Activity size={11} />
          {isChecking ? "Connecting" : isOnline ? "Backend Online" : "Backend Offline"}
        </div>

        <button className="pe-btn pe-btn--ghost pe-btn--sm" onClick={onReset} title="Reset all inputs">
          <RotateCcw size={14} />
          Reset
        </button>
      </div>
    </header>
  );
}
