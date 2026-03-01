/**
 * DesignSettings.jsx
 * Enums locked to purlin_schemas.py:
 *   code:    Literal['EC3', 'ASD', 'LRFD']
 *   sag_rod: Literal['none', '1_row', '2_rows']
 * Default sag_rod = "1_row" per requirements.
 */
import React from "react";
import { Settings2 } from "lucide-react";

export const DESIGN_CODE_OPTIONS = [
  { label: "Eurocode 3 (EC3)",  value: "EC3"  },
  { label: "AISC 360 — LRFD",  value: "LRFD" },
  { label: "AISC 360 — ASD",   value: "ASD"  },
  // AS4100 not supported by backend — omitted
];

export const SAG_ROD_OPTIONS = [
  { label: "None",                  value: "none"   },
  { label: "1 Row — mid-span",      value: "1_row"  },
  { label: "2 Rows — third-points", value: "2_rows" },
];

export default function DesignSettings({ design, onDesignChange }) {
  const set = (k, v) => onDesignChange({ ...design, [k]: v });

  return (
    <div className="pe-card--sidebar pe-section">
      <div className="pe-card__header">
        <div className="pe-card__title">
          <span className="pe-card__title-dot" />
          Design Settings
        </div>
        <Settings2 size={13} color="var(--muted)" />
      </div>

      <div className="pe-grid-2">
        <div className="pe-field">
          <label>Design Code</label>
          <select className="pe-select" value={design.code}
            onChange={e => set("code", e.target.value)}>
            {DESIGN_CODE_OPTIONS.map(o =>
              <option key={o.value} value={o.value}>{o.label}</option>
            )}
          </select>
        </div>

        <div className="pe-field">
          <label>
            Sag Rod
            <span className="pe-label-hint">design check</span>
          </label>
          <select className="pe-select" value={design.sag_rod}
            onChange={e => set("sag_rod", e.target.value)}>
            {SAG_ROD_OPTIONS.map(o =>
              <option key={o.value} value={o.value}>{o.label}</option>
            )}
          </select>
        </div>
      </div>

      <div className="pe-design-note">
        Lateral restraint (FEM) is set by <em>Analysis Mode</em> above.
        Sag Rod here controls the <em>design capacity check</em> only.
      </div>
    </div>
  );
}
