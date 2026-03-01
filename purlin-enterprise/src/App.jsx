import React, { useState, useEffect } from "react";
import Header from "./components/Header";
import GeometryForm from "./components/GeometryForm";
import LoadForm from "./components/LoadForm";
import DesignSettings from "./components/DesignSettings";
import Optimizer from "./components/Optimizer";
import CalculatePanel from "./components/CalculatePanel";
import ResultSummary from "./components/ResultSummary";
import Charts from "./components/Charts";
import ReportModal from "./components/ReportModal";
import RawResponseDebug from "./components/RawResponseDebug";
import AnalysisToolbar from "./components/AnalysisToolbar";
import { calculate, validateFormData, formatCalculateRequest } from "./services/api";
import "./styles/App.css";
import "./styles/Header.css";
import "./styles/Sidebar.css";
import "./styles/Results.css";
import "./styles/ReportModal.css";

// ─── Initial State ────────────────────────────────────────
const INITIAL_GEOMETRY = {
  mode:             "simple",        // simple | simple_sag | continuous | continuous_sag
  spans:            [6.0],           // metres — always array
  spacing:          1.5,             // metres
  roofAngle:        10.0,            // degrees
  supportCondition: "pinned-roller", // end boundary conditions
};
const INITIAL_LOADS  = { dead: 0.30, snow: 0.75, wind: 0.50 };
const INITIAL_DESIGN = { code: "EC3", sag_rod: "1_row" };

export default function App() {
  const [geometry,        setGeometry]        = useState(INITIAL_GEOMETRY);
  const [loads,           setLoads]           = useState(INITIAL_LOADS);
  const [design,          setDesign]          = useState(INITIAL_DESIGN);
  const [selectedSection, setSelectedSection] = useState(null);
  const [analysisData,    setAnalysisData]    = useState(null);
  const [inputPayload,    setInputPayload]    = useState(null);  // exact payload sent
  const [status,          setStatus]          = useState({ loading: false, error: "", success: false });
  const [validationErrors,setValidationErrors]= useState({});
  const [backendStatus,   setBackendStatus]   = useState("checking");
  const [showReport,      setShowReport]      = useState(false);

  // ─── Backend health check ────────────────────────────────
  useEffect(() => {
    const check = async () => {
      try {
        const ctrl = new AbortController();
        const tid  = setTimeout(() => ctrl.abort(), 5000);
        const res  = await fetch(
          (import.meta.env.VITE_API_URL || "http://13.63.29.197:8001") + "/",
          { signal: ctrl.signal }
        );
        clearTimeout(tid);
        setBackendStatus(res.ok ? "online" : "offline");
      } catch {
        setBackendStatus("offline");
      }
    };
    check();
    const iv = setInterval(check, 30000);
    return () => clearInterval(iv);
  }, []);

  // ─── Calculate ───────────────────────────────────────────
  const handleCalculate = async () => {
    // Validate first
    const formData = {
      mode:             geometry.mode,
      spans:            geometry.spans,
      spacing:          geometry.spacing,
      roofAngle:        geometry.roofAngle,
      supportCondition: geometry.supportCondition,
      loads,
      design_settings: design,
      section:         selectedSection,
    };

    const errors = validateFormData(formData);

    if (!selectedSection) {
      errors.section = "Select a section from the library first.";
    }

    if (Object.keys(errors).length > 0) {
      setValidationErrors(errors);
      setStatus({
        loading: false,
        error:   errors.section || "Please fix the highlighted errors before calculating.",
        success: false,
      });
      return;
    }

    setValidationErrors({});
    setStatus({ loading: true, error: "", success: false });
    setAnalysisData(null);
    setInputPayload(null);

    // Capture the exact payload that will be sent
    const exactPayload = formatCalculateRequest(formData);
    setInputPayload(exactPayload);

    try {
      const result = await calculate(formData);
      setAnalysisData(result);
      setStatus({ loading: false, error: "", success: true });
    } catch (err) {
      console.error("[App] Calculation failed:", err);
      setStatus({
        loading: false,
        error:   err?.response?.data?.detail || err.message || "Calculation failed. Check backend connection.",
        success: false,
      });
    }
  };

  const handleReset = () => {
    setGeometry(INITIAL_GEOMETRY);
    setLoads(INITIAL_LOADS);
    setDesign(INITIAL_DESIGN);
    setSelectedSection(null);
    setAnalysisData(null);
    setInputPayload(null);
    setValidationErrors({});
    setStatus({ loading: false, error: "", success: false });
  };

  // Report input data
  const buildInputData = () => ({
    geometry: {
      spans:      geometry.spans,
      spacing:    geometry.spacing,
      roof_angle: geometry.roofAngle,
      mode:       geometry.mode,
    },
    section:         selectedSection || {},
    loads:           Object.entries(loads)
                       .filter(([, v]) => v > 0)
                       .map(([type, value]) => ({ type, value: value * geometry.spacing })),
    design_settings: design,
  });
  const reportResultData = analysisData?._raw ?? analysisData;

  return (
    <div className="pe-app">
      <Header backendStatus={backendStatus} onReset={handleReset} />

      {showReport && (
        <ReportModal
          inputData={buildInputData()}
          resultData={reportResultData}
          onClose={() => setShowReport(false)}
        />
      )}

      <div className="pe-main">
        {/* ─── LEFT SIDEBAR ─── */}
        <aside className="pe-sidebar">
          <GeometryForm
            geometry={geometry}
            onGeometryChange={setGeometry}
            validationErrors={validationErrors}
          />
          <LoadForm loads={loads} onLoadsChange={setLoads} />
          <DesignSettings design={design} onDesignChange={setDesign} />
          <Optimizer
            selectedSection={selectedSection}
            onSectionSelect={setSelectedSection}
          />
          {validationErrors.section && (
            <div className="pe-validation-error pe-validation-error--section">
              {validationErrors.section}
            </div>
          )}
        </aside>

        {/* ─── RIGHT PANEL ─── */}
        <main className="pe-content">
          <CalculatePanel
            onCalculate={handleCalculate}
            isDisabled={backendStatus !== "online"}
            selectedSection={selectedSection}
            status={status}
            onGenerateReport={() => setShowReport(true)}
            showReportButton={!!analysisData}
            geometry={geometry}
          />

          {analysisData && (
            <>
              <AnalysisToolbar
                inputPayload={inputPayload}
                rawResponse={analysisData._raw}
              />
              <ResultSummary results={analysisData.summary} />
              <Charts detailed={analysisData.detailed} summary={analysisData.summary} />
              {import.meta.env.DEV && <RawResponseDebug data={analysisData} />}
            </>
          )}

          {!analysisData && !status.loading && (
            <div className="pe-empty-state">
              <div className="pe-empty-state__icon">⬡</div>
              <div className="pe-empty-state__title">No results yet</div>
              <div className="pe-empty-state__sub">
                Select a section, configure geometry and loads, then press{" "}
                <strong>CALCULATE</strong>.
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
