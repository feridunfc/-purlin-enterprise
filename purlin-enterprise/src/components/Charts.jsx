/**
 * Charts.jsx — Major / Minor axis toggle + Moment / Deflection tab
 * Additive change: axis toggle on top, existing tab logic kept intact.
 */
import React, { useState } from "react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from "recharts";

const CHART_CONFIG = {
  moment: {
    label: "Bending Moment",
    dataKey: "moment",
    unit: "kNm",
    color: "#60a5fa",
    gradientStart: "rgba(96,165,250,0.25)",
    gradientEnd:   "rgba(96,165,250,0)",
    yLabel: "M (kNm)",
  },
  deflection: {
    label: "Deflection",
    dataKey: "deflection",
    unit: "mm",
    color: "#818cf8",
    gradientStart: "rgba(129,140,248,0.25)",
    gradientEnd:   "rgba(129,140,248,0)",
    yLabel: "δ (mm)",
  },
};

const AXIS_CONFIG = {
  major: { label: "Major  My",  color: "#60a5fa" },
  minor: { label: "Minor  Mz",  color: "#a78bfa" },
};

function CustomTooltip({ active, payload, label, unit }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="pe-chart-tooltip">
      <div className="pe-chart-tooltip__label">x = {Number(label).toFixed(3)} m</div>
      <div className="pe-chart-tooltip__val">
        {payload[0]?.value?.toFixed(3)} {unit}
      </div>
    </div>
  );
}

export default function Charts({ detailed }) {
  const [activeTab,  setActiveTab]  = useState("moment");
  const [activeAxis, setActiveAxis] = useState("major");

  // Pick dataset based on axis toggle
  const dataKey = activeAxis === "major" ? "chart_data_major" : "chart_data_minor";
  const chartData = detailed?.[dataKey] ?? detailed?.chart_data ?? [];

  if (!chartData || chartData.length === 0) return null;

  const cfg    = CHART_CONFIG[activeTab];
  const axisCfg = AXIS_CONFIG[activeAxis];
  const maxVal = Math.max(...chartData.map(d => Math.abs(d[cfg.dataKey] || 0)));

  // Use axis colour for minor
  const lineColor = activeAxis === "minor" ? "#a78bfa" : cfg.color;
  const gradStart = activeAxis === "minor" ? "rgba(167,139,250,0.22)" : cfg.gradientStart;
  const gradEnd   = activeAxis === "minor" ? "rgba(167,139,250,0)"   : cfg.gradientEnd;

  return (
    <div className="pe-charts-wrap">
      <div className="pe-charts-header">
        <div className="pe-card__title">
          <span className="pe-card__title-dot" />
          Diagrams
        </div>

        <div style={{ display:"flex", gap:8, alignItems:"center" }}>
          {/* Axis toggle */}
          <div className="pe-charts-tabs pe-axis-tabs">
            {Object.entries(AXIS_CONFIG).map(([k, c]) => (
              <button
                key={k}
                className={`pe-chart-tab ${activeAxis === k ? "active" : ""}`}
                style={activeAxis === k ? { background: c.color } : {}}
                onClick={() => setActiveAxis(k)}
              >
                {c.label}
              </button>
            ))}
          </div>

          <div className="pe-charts-divider" />

          {/* Diagram type */}
          <div className="pe-charts-tabs">
            {Object.entries(CHART_CONFIG).map(([k, c]) => (
              <button
                key={k}
                className={`pe-chart-tab ${activeTab === k ? "active" : ""}`}
                onClick={() => setActiveTab(k)}
              >
                {c.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="pe-chart-meta pe-mono">
        {axisCfg.label} · {cfg.label} · Peak:
        <span style={{ color: lineColor, marginLeft: 4 }}>
          {maxVal.toFixed(3)} {cfg.unit}
        </span>
      </div>

      <div className="pe-chart-container">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id={`grad-${activeTab}-${activeAxis}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%"  stopColor={gradStart} />
                <stop offset="95%" stopColor={gradEnd}   />
              </linearGradient>
            </defs>

            <CartesianGrid
              strokeDasharray="3 3"
              stroke="rgba(255,255,255,0.06)"
              horizontal vertical={false}
            />

            <XAxis
              dataKey="x"
              stroke="rgba(255,255,255,0.25)"
              tick={{ fill: "rgba(255,255,255,0.45)", fontSize: 10, fontFamily: "'IBM Plex Mono'" }}
              tickLine={false}
              axisLine={{ stroke: "rgba(255,255,255,0.12)" }}
              label={{ value: "Position (m)", position: "insideBottomRight", offset: -5,
                       fill: "rgba(255,255,255,0.3)", fontSize: 10 }}
            />

            <YAxis
              stroke="rgba(255,255,255,0.25)"
              tick={{ fill: "rgba(255,255,255,0.45)", fontSize: 10, fontFamily: "'IBM Plex Mono'" }}
              tickLine={false}
              axisLine={{ stroke: "rgba(255,255,255,0.12)" }}
              width={52}
              label={{ value: cfg.yLabel, angle: -90, position: "insideLeft",
                       fill: "rgba(255,255,255,0.3)", fontSize: 10 }}
            />

            <Tooltip
              content={<CustomTooltip unit={cfg.unit} />}
              cursor={{ stroke: "rgba(255,255,255,0.15)", strokeWidth: 1 }}
            />
            <ReferenceLine y={0} stroke="rgba(255,255,255,0.15)" strokeDasharray="4 4" />

            <Area
              type="monotone"
              dataKey={cfg.dataKey}
              stroke={lineColor}
              strokeWidth={2}
              fill={`url(#grad-${activeTab}-${activeAxis})`}
              dot={false}
              activeDot={{ r: 5, fill: lineColor, stroke: "var(--bg)", strokeWidth: 2 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
