import React from "react";
import { CloudSnow, Wind, Weight } from "lucide-react";

const LOAD_CONFIG = [
  { key: "dead", label: "Dead Load", icon: <Weight size={13} />, color: "#94a3b8", hint: "Permanent structural loads" },
  { key: "snow", label: "Snow Load", icon: <CloudSnow size={13} />, color: "#60a5fa", hint: "Variable snow accumulation" },
  { key: "wind", label: "Wind Load", icon: <Wind size={13} />, color: "#818cf8", hint: "Wind pressure / suction" },
];

export default function LoadForm({ loads, onLoadsChange }) {
  const set = (key, val) => onLoadsChange({ ...loads, [key]: parseFloat(val) || 0 });

  return (
    <div className="pe-card--sidebar pe-section">
      <div className="pe-card__header">
        <div className="pe-card__title">
          <span className="pe-card__title-dot" />
          Loads
        </div>
        <span className="pe-small pe-muted pe-mono">kN/m²</span>
      </div>

      <div className="pe-stack">
        {LOAD_CONFIG.map(({ key, label, icon, color, hint }) => (
          <div className="pe-load-row" key={key}>
            <div className="pe-load-row__label">
              <span className="pe-load-icon" style={{ color }}>
                {icon}
              </span>
              <div>
                <div className="pe-load-name">{label}</div>
                <div className="pe-load-hint">{hint}</div>
              </div>
            </div>
            <div className="pe-input-group pe-load-input">
              <input
                className="pe-input pe-input--sm"
                type="number"
                step="0.05"
                min="0"
                max="20"
                value={loads[key] ?? 0}
                onChange={e => set(key, e.target.value)}
              />
              <span className="pe-input-unit">kN/m²</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
