# Purlin Enterprise v2.0
### EC3 Structural Analysis SaaS — React + Vite

---

## Project Structure

```
purlin-enterprise/
├── index.html                         # Entry HTML
├── vite.config.js                     # Vite config
├── package.json                       # Dependencies
└── src/
    ├── main.jsx                       # React root mount
    ├── App.jsx                        # Root component — all state lives here
    │
    ├── components/
    │   ├── Header.jsx                 # Top bar: logo, backend status, reset
    │   ├── GeometryForm.jsx           # Span, spacing, roof angle, supports
    │   ├── LoadForm.jsx               # Dead / Snow / Wind loads (kN/m²)
    │   ├── DesignSettings.jsx         # Design code + sag rod selector
    │   ├── Optimizer.jsx              # Section library table with filters & sort
    │   ├── CalculatePanel.jsx         # CALCULATE button + status feedback
    │   ├── ResultSummary.jsx          # Result cards with utilization bars
    │   ├── Charts.jsx                 # Moment & Deflection diagrams (Recharts)
    │   └── ReportModal.jsx            # Report type/format selector + download
    │
    └── services/
        ├── api.js                     # Axios client + request formatter
        └── reportService.js           # HTML / PDF / LaTeX / JSON generators
```

---

## State Architecture

All state lives in `App.jsx` and flows **downward as props**:

| State       | Type    | Description                     |
|-------------|---------|----------------------------------|
| `geometry`  | Object  | span, spacing, roofAngle, supports |
| `loads`     | Object  | dead, snow, wind (kN/m²)        |
| `design`    | Object  | code (EC3), sag_rod             |
| `selectedSection` | Object | Full section object from Optimizer |
| `analysisData` | Object | Full response from backend `/calculate` |
| `status`    | Object  | loading, error, success          |

---

## Data Flow

```
User fills GeometryForm / LoadForm / DesignSettings
              ↓
User selects section in Optimizer
              ↓
User clicks CALCULATE in CalculatePanel
              ↓
App.jsx → api.js (formatCalculateRequest) → POST /calculate
              ↓
Backend returns { summary, detailed } → setAnalysisData
              ↓
ResultSummary renders summary.{bending_moment, shear_force, deflection}
Charts renders detailed.chart_data as AreaChart
```

---

## API Payload (Request)

```json
{
  "geometry": {
    "spans": [6.0],
    "spacing": 1.5,
    "roof_angle": 10,
    "supports": ["pinned", "roller"]
  },
  "section": {
    "name": "IPE 200", "family": "IPE",
    "h_mm": 200, "b_mm": 100, "t_mm": 5.6,
    "Iy_mm4": 19430000, "Iz_mm4": 1420000,
    "weight_kg_m": 22.4, "fy_mpa": 355
  },
  "loads": [
    { "type": "dead", "value": 0.45 },
    { "type": "snow", "value": 1.125 },
    { "type": "wind", "value": 0.75 }
  ],
  "design_settings": { "code": "EC3", "sag_rod": "none" }
}
```

## API Response

```json
{
  "summary": {
    "bending_moment": { "value": 25.4, "utilization": 0.85, "status": "OK" },
    "shear_force":    { "value": 12.1, "utilization": 0.30, "status": "OK" },
    "deflection":     { "value": 15.2, "utilization": 1.05, "status": "FAIL" }
  },
  "detailed": {
    "chart_data": [
      { "x": 0, "moment": 0,    "deflection": 0    },
      { "x": 3, "moment": 25.4, "deflection": 15.2 },
      { "x": 6, "moment": 0,    "deflection": 0    }
    ]
  }
}
```

---

## Setup

```bash
npm install
npm run dev      # starts on http://localhost:5173

# Environment variable (optional)
VITE_API_URL=http://your-backend:8001
```

---

## Design System

| Token          | Value                          |
|----------------|--------------------------------|
| `--bg`         | `#0b1220`                      |
| `--panel`      | `rgba(255,255,255,0.055)`      |
| `--stroke`     | `rgba(255,255,255,0.09)`       |
| `--ok`         | `#22c55e`                      |
| `--bad`        | `#ef4444`                      |
| `--info`       | `#60a5fa`                      |
| `--accent`     | `#3b82f6`                      |
| Font           | IBM Plex Sans + IBM Plex Mono  |
| Theme          | Dark Industrial / Glassmorphism |

---

## Report Formats

| Format | Output      | Use case               |
|--------|-------------|------------------------|
| HTML   | `.html`     | Browser report, print  |
| PDF    | `.pdf`      | Client deliverable     |
| LaTeX  | `.tex`      | Academic paper         |
| JSON   | `.json`     | Data exchange / API    |

PDF uses `jsPDF` + `jspdf-autotable` (lazy-loaded on demand).
