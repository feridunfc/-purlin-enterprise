import React, { useState } from "react";
import { X, FileText, FileCode, Download, Printer, Code } from "lucide-react";
import { generateHTMLReport, generatePDFReport, generateLaTeXReport, downloadBlob } from "../services/reportService";

export default function ReportModal({ inputData, resultData, onClose }) {
  const [reportType, setReportType] = useState("detailed");
  const [format, setFormat] = useState("html");
  const [generating, setGenerating] = useState(false);
  const [jsonTab, setJsonTab] = useState("input");

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      switch (format) {
        case "html":
          downloadBlob(
            new Blob([generateHTMLReport(inputData, resultData, reportType)], { type: "text/html" }),
            `purlin-report-${Date.now()}.html`
          );
          break;
        case "pdf": {
          const pdfDoc = await generatePDFReport(inputData, resultData, reportType);
          pdfDoc.save(`purlin-report-${Date.now()}.pdf`);
          break;
        }
        case "latex":
          downloadBlob(
            new Blob([generateLaTeXReport(inputData, resultData)], { type: "text/plain" }),
            `purlin-report-${Date.now()}.tex`
          );
          break;
        case "json":
          downloadBlob(
            new Blob([JSON.stringify({ metadata: { generated: new Date().toISOString(), software: "Purlin Enterprise", version: "2.0", design_code: inputData.design_settings?.code || "EC3" }, input: inputData, output: resultData }, null, 2)], { type: "application/json" }),
            `purlin-analysis-${Date.now()}.json`
          );
          break;
      }
      onClose();
    } catch (err) {
      console.error("Report generation failed:", err);
      alert("Failed to generate report. Please try again.");
    } finally {
      setGenerating(false);
    }
  };

  const FORMAT_OPTIONS = [
    { id: "html",  label: "HTML",  icon: <FileText size={15} />,  desc: "Web page with styling" },
    { id: "pdf",   label: "PDF",   icon: <Printer size={15} />,   desc: "Printable document" },
    { id: "latex", label: "LaTeX", icon: <Code size={15} />,      desc: "Academic paper source" },
    { id: "json",  label: "JSON",  icon: <FileCode size={15} />,  desc: "Raw structured data" },
  ];

  const REPORT_TYPES = [
    { id: "summary",   label: "Summary",   desc: "Key results only" },
    { id: "detailed",  label: "Detailed",  desc: "Full analysis report" },
    { id: "technical", label: "Technical", desc: "Engineering details" },
  ];

  const currentJson = jsonTab === "input"
    ? JSON.stringify(inputData, null, 2)
    : resultData ? JSON.stringify(resultData, null, 2) : "No output data available.";

  return (
    <div className="pe-modal-overlay" onClick={e => e.target === e.currentTarget && onClose()}>
      <div className="pe-modal">
        {/* Header */}
        <div className="pe-modal__header">
          <div className="pe-modal__title">
            <Download size={16} />
            Generate Report
          </div>
          <button className="pe-modal__close" onClick={onClose}><X size={18} /></button>
        </div>

        <div className="pe-modal__body">
          {/* Report Type */}
          <div className="pe-modal-group">
            <div className="pe-modal-group__label">Report Type</div>
            <div className="pe-modal-opts">
              {REPORT_TYPES.map(t => (
                <label key={t.id} className={`pe-opt-card ${reportType === t.id ? "active" : ""}`}>
                  <input type="radio" name="reportType" value={t.id} checked={reportType === t.id}
                    onChange={e => setReportType(e.target.value)} />
                  <div className="pe-opt-card__title">{t.label}</div>
                  <div className="pe-opt-card__desc">{t.desc}</div>
                </label>
              ))}
            </div>
          </div>

          {/* Format */}
          <div className="pe-modal-group">
            <div className="pe-modal-group__label">Format</div>
            <div className="pe-modal-opts">
              {FORMAT_OPTIONS.map(f => (
                <label key={f.id} className={`pe-opt-card ${format === f.id ? "active" : ""}`}>
                  <input type="radio" name="format" value={f.id} checked={format === f.id}
                    onChange={e => setFormat(e.target.value)} />
                  <div className="pe-opt-card__icon">{f.icon}</div>
                  <div className="pe-opt-card__title">{f.label}</div>
                  <div className="pe-opt-card__desc">{f.desc}</div>
                </label>
              ))}
            </div>
          </div>

          {/* JSON Preview */}
          <div className="pe-modal-group">
            <div className="pe-modal-group__label">Data Preview</div>
            <div className="pe-json-tabs">
              <button className={`pe-json-tab ${jsonTab === "input" ? "active" : ""}`} onClick={() => setJsonTab("input")}>Input</button>
              <button className={`pe-json-tab ${jsonTab === "output" ? "active" : ""}`} onClick={() => setJsonTab("output")} disabled={!resultData}>Output</button>
              <span className="pe-json-badge">{inputData.design_settings?.code || "EC3"}</span>
            </div>
            <pre className="pe-json-preview">{currentJson}</pre>
          </div>
        </div>

        <div className="pe-modal__footer">
          <button className="pe-btn pe-btn--ghost" onClick={onClose} disabled={generating}>Cancel</button>
          <button className="pe-btn pe-btn--primary" onClick={handleGenerate} disabled={generating}>
            {generating ? <><span className="pe-spinner" />Generating...</> : <><Download size={14} />Download Report</>}
          </button>
        </div>
      </div>
    </div>
  );
}
