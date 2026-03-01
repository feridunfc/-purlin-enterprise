/**
 * AnalysisToolbar — NEW component, shown after analysis completes.
 * Provides: Download input.json | Download output.json | Generate Report
 * Keeps exact data that was sent/received.
 */
import React, { useState } from "react";
import { Download, FileText, Loader2, CheckCircle } from "lucide-react";
import API_CLIENT from "../services/api";

function downloadJSON(obj, filename) {
  const blob = new Blob([JSON.stringify(obj, null, 2)], { type: "application/json" });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement("a");
  a.href = url; a.download = filename; a.click();
  URL.revokeObjectURL(url);
}

export default function AnalysisToolbar({ inputPayload, rawResponse }) {
  const [reportState, setReportState] = useState("idle"); // idle | loading | done | error
  const [reportError, setReportError] = useState("");

  const handleReport = async () => {
    setReportState("loading");
    setReportError("");
    try {
      const res = await API_CLIENT.post(
        "/generate-report",
        {
          type: "html",
          data: {
            input:    inputPayload,
            analysis: rawResponse,
          },
        },
        { responseType: "text" }
      );
      // Open in new tab
      const blob = new Blob([res.data], { type: "text/html" });
      const url  = URL.createObjectURL(blob);
      window.open(url, "_blank");
      setReportState("done");
      setTimeout(() => setReportState("idle"), 3000);
    } catch (err) {
      console.error("[Report]", err);
      setReportError(err?.response?.data?.detail || err.message || "Report failed");
      setReportState("error");
      setTimeout(() => setReportState("idle"), 5000);
    }
  };

  return (
    <div className="pe-toolbar">
      <div className="pe-toolbar__label">
        <span className="pe-toolbar__dot" />
        Export &amp; Report
      </div>

      <div className="pe-toolbar__actions">
        <button
          className="pe-toolbar-btn pe-toolbar-btn--ghost"
          onClick={() => downloadJSON(inputPayload, "purlin_input.json")}
          title="Download the exact payload sent to /calculate"
        >
          <Download size={13} />
          input.json
        </button>

        <button
          className="pe-toolbar-btn pe-toolbar-btn--ghost"
          onClick={() => downloadJSON(rawResponse, "purlin_output.json")}
          title="Download the exact response from /calculate"
        >
          <Download size={13} />
          output.json
        </button>

        <button
          className={`pe-toolbar-btn pe-toolbar-btn--primary ${reportState === "loading" ? "loading" : ""}`}
          onClick={handleReport}
          disabled={reportState === "loading"}
          title="Generate rich HTML calculation note via /generate-report"
        >
          {reportState === "loading" ? (
            <><Loader2 size={13} className="pe-spin-icon" /> Generating…</>
          ) : reportState === "done" ? (
            <><CheckCircle size={13} /> Opened</>
          ) : (
            <><FileText size={13} /> Generate Report</>
          )}
        </button>
      </div>

      {reportState === "error" && (
        <div className="pe-toolbar__error">⚠ {reportError}</div>
      )}
    </div>
  );
}
