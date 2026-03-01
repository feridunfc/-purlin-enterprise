/**
 * REPORT SERVICE — HTML / PDF / LaTeX / JSON
 * Separation of concerns: all report generation logic lives here.
 */

export const generateHTMLReport = (inputData, resultData, reportType = 'detailed') => {
  const timestamp = new Date().toLocaleString('en-US', {
    year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit'
  });
  const designCode = inputData.design_settings?.code || 'EC3';
  const section = inputData.section || {};

  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Structural Analysis Report — Purlin Enterprise</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@300;400;500;600;700&display=swap');
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'IBM Plex Sans', sans-serif; background: #f1f5f9; color: #1e293b; line-height: 1.6; padding: 40px 24px; }
  .wrap { max-width: 960px; margin: 0 auto; }
  .header { background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%); color: white; padding: 40px 48px; border-radius: 14px 14px 0 0; }
  .header h1 { font-size: 28px; font-weight: 700; letter-spacing: -0.5px; }
  .header .sub { opacity: 0.65; font-size: 13px; margin-top: 4px; font-family: 'IBM Plex Mono'; }
  .header .meta { margin-top: 16px; display: flex; gap: 24px; flex-wrap: wrap; }
  .header .meta span { background: rgba(255,255,255,0.1); padding: 4px 12px; border-radius: 20px; font-size: 12px; font-family: 'IBM Plex Mono'; }
  .body { background: white; padding: 40px 48px; border-radius: 0 0 14px 14px; box-shadow: 0 8px 32px rgba(0,0,0,0.1); }
  h2 { font-size: 16px; font-weight: 700; color: #0f172a; margin: 32px 0 16px; padding-bottom: 8px; border-bottom: 2px solid #e2e8f0; text-transform: uppercase; letter-spacing: 0.5px; }
  h2:first-child { margin-top: 0; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }
  .card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 18px 20px; }
  .card h3 { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; color: #64748b; margin-bottom: 12px; }
  .card p { font-size: 13px; margin-bottom: 6px; }
  .card p:last-child { margin-bottom: 0; }
  .card p strong { color: #0f172a; }
  .result-card { border-radius: 10px; padding: 20px; border-top: 3px solid; }
  .result-card.ok   { border-top-color: #22c55e; background: #f0fdf4; }
  .result-card.bad  { border-top-color: #ef4444; background: #fef2f2; }
  .result-card.warn { border-top-color: #f59e0b; background: #fffbeb; }
  .result-label { font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; color: #64748b; margin-bottom: 8px; }
  .result-value { font-family: 'IBM Plex Mono'; font-size: 26px; font-weight: 600; color: #0f172a; }
  .result-unit  { font-family: 'IBM Plex Mono'; font-size: 12px; color: #64748b; margin-bottom: 12px; }
  .bar-wrap { height: 6px; background: #e2e8f0; border-radius: 3px; overflow: hidden; margin-bottom: 8px; }
  .bar-fill { height: 100%; border-radius: 3px; }
  .ok .bar-fill   { background: linear-gradient(90deg, #22c55e, #4ade80); }
  .bad .bar-fill  { background: linear-gradient(90deg, #ef4444, #f87171); }
  .warn .bar-fill { background: linear-gradient(90deg, #f59e0b, #fbbf24); }
  .badge { display: inline-block; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 700; letter-spacing: 0.5px; }
  .badge.ok   { background: #dcfce7; color: #15803d; }
  .badge.bad  { background: #fee2e2; color: #b91c1c; }
  .badge.warn { background: #fef3c7; color: #92400e; }
  .util-row { display: flex; align-items: center; justify-content: space-between; }
  .util-pct { font-family: 'IBM Plex Mono'; font-size: 11px; color: #64748b; }
  pre { background: #0f172a; color: #a5f3fc; padding: 24px; border-radius: 10px; font-size: 11px; font-family: 'IBM Plex Mono'; overflow-x: auto; line-height: 1.7; }
  .footer { text-align: center; margin-top: 32px; font-size: 11px; color: #94a3b8; font-family: 'IBM Plex Mono'; }
  @media print { body { background: white; padding: 0; } }
</style>
</head>
<body>
<div class="wrap">
  <div class="header">
    <h1>Purlin Enterprise</h1>
    <div class="sub">Structural Analysis Report · ${designCode}</div>
    <div class="meta">
      <span>${timestamp}</span>
      <span>${section.name || 'Custom Section'}</span>
      <span>${section.family || 'N/A'} · ${section.h_mm || 0}×${section.b_mm || 0} mm</span>
    </div>
  </div>
  <div class="body">
    <h2>1 — Input Parameters</h2>
    <div class="grid">
      <div class="card">
        <h3>Geometry</h3>
        <p><strong>Span:</strong> ${inputData.geometry?.spans?.join(' + ')} m</p>
        <p><strong>Spacing:</strong> ${inputData.geometry?.spacing} m</p>
        <p><strong>Roof Angle:</strong> ${inputData.geometry?.roof_angle}°</p>
        <p><strong>Supports:</strong> ${inputData.geometry?.supports?.join(' / ')}</p>
        <p><strong>Sag Rod:</strong> ${inputData.design_settings?.sag_rod || 'None'}</p>
      </div>
      <div class="card">
        <h3>Section — ${section.name || 'Custom'}</h3>
        <p><strong>Family:</strong> ${section.family}</p>
        <p><strong>h:</strong> ${section.h_mm} mm · <strong>b:</strong> ${section.b_mm} mm</p>
        <p><strong>t<sub>w</sub>:</strong> ${section.t_mm} mm</p>
        <p><strong>I<sub>y</sub>:</strong> ${((section.Iy_mm4||0)/1e6).toFixed(2)}×10⁶ mm⁴</p>
        <p><strong>Weight:</strong> ${section.weight_kg_m} kg/m</p>
        <p><strong>f<sub>y</sub>:</strong> ${section.fy_mpa} MPa</p>
      </div>
      <div class="card">
        <h3>Loads</h3>
        ${(inputData.loads || []).map(l => `
        <p><strong>${l.type.toUpperCase()}:</strong> ${l.value.toFixed(3)} kN/m
        <span style="color:#64748b;font-size:11px;font-family:'IBM Plex Mono'">
          (${(l.value/(inputData.geometry?.spacing||1)).toFixed(3)} kN/m²)
        </span></p>`).join('')}
      </div>
    </div>

    ${resultData ? `
    <h2>2 — Analysis Results</h2>
    <div class="grid">
      ${Object.entries(resultData.summary || {}).filter(([,v]) => v && typeof v === 'object').map(([k, v]) => {
        const cls = v.status === 'FAIL' ? 'bad' : v.status === 'WARNING' || v.utilization > 0.85 ? 'warn' : 'ok';
        const pct = v.utilization ? Math.min(v.utilization * 100, 100).toFixed(1) : 0;
        return `<div class="result-card ${cls}">
          <div class="result-label">${k.replace(/_/g,' ')}</div>
          <div class="result-value">${v.value?.toFixed(2) || '—'}</div>
          <div class="result-unit">${k.includes('deflection') ? 'mm' : k.includes('moment') ? 'kNm' : 'kN'}</div>
          ${v.utilization != null ? `<div class="bar-wrap"><div class="bar-fill" style="width:${pct}%"></div></div>` : ''}
          <div class="util-row">
            <span class="util-pct">${v.utilization != null ? `${pct}% utilized` : ''}</span>
            <span class="badge ${cls}">${v.status === 'OK' ? 'PASS' : v.status || 'OK'}</span>
          </div>
        </div>`;
      }).join('')}
    </div>` : ''}

    <h2>${resultData ? '3' : '2'} — Raw Data</h2>
    <pre>// Input\n${JSON.stringify(inputData, null, 2)}</pre>
    ${resultData ? `<pre style="margin-top:16px">// Output\n${JSON.stringify(resultData, null, 2)}</pre>` : ''}
  </div>
  <div class="footer">Generated by Purlin Enterprise v2.0 · Report ID: ${Date.now()}<br>
  Verify critical results with independent calculations.</div>
</div>
</body>
</html>`;
};

export const generatePDFReport = async (inputData, resultData) => {
  const { jsPDF } = await import('jspdf');
  await import('jspdf-autotable');
  const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' });
  const M = 20;
  let y = M;

  doc.setFillColor(15, 23, 42);
  doc.rect(0, 0, 210, 45, 'F');
  doc.setTextColor(255, 255, 255);
  doc.setFontSize(20); doc.setFont('helvetica', 'bold');
  doc.text('Purlin Enterprise', M, 20);
  doc.setFontSize(10); doc.setFont('helvetica', 'normal');
  doc.text('Structural Analysis Report · ' + (inputData.design_settings?.code || 'EC3'), M, 28);
  doc.text(new Date().toLocaleString(), 190, 20, { align: 'right' });
  y = 55;
  doc.setTextColor(0, 0, 0);

  doc.setFontSize(16);
  doc.setFont('helvetica', 'bold');
  doc.text('Table of Contents', M, y);
  doc.setDrawColor(200, 200, 200);
  doc.line(M, y + 2, 190, y + 2);
  y += 10;

  [
    '1. Input Parameters',
    '   1.1 Geometry',
    '   1.2 Section Properties',
    '   1.3 Applied Loads',
    '2. Analysis Results',
    '   2.1 Internal Forces',
    '   2.2 Serviceability',
    '3. Design Checks',
    '   3.1 ULS',
    '   3.2 LTB',
    '   3.3 SLS',
    '4. Conclusion',
  ].forEach((item) => {
    doc.setFontSize(item.startsWith('   ') ? 10 : 12);
    doc.setFont('helvetica', item.startsWith('   ') ? 'normal' : 'bold');
    doc.text(item, item.startsWith('   ') ? M + 5 : M, y);
    y += item.startsWith('   ') ? 6 : 8;
  });

  doc.addPage();
  y = M;

  doc.setFontSize(13); doc.setFont('helvetica', 'bold');
  doc.text('1. Input Parameters', M, y); y += 8;

  doc.autoTable({ startY: y,
    head: [['Parameter', 'Value']],
    body: [
      ['Span', (inputData.geometry?.spans?.join(' + ') || '—') + ' m'],
      ['Spacing', (inputData.geometry?.spacing || 0) + ' m'],
      ['Roof Angle', (inputData.geometry?.roof_angle || 0) + '°'],
      ['Supports', (inputData.geometry?.supports?.join(' / ') || '—')],
      ['Design Code', inputData.design_settings?.code || 'EC3'],
      ['Sag Rod', inputData.design_settings?.sag_rod || 'none'],
    ],
    theme: 'striped',
    headStyles: { fillColor: [15,23,42] },
    styles: { fontSize: 9 }
  });
  y = doc.lastAutoTable.finalY + 10;

  if (inputData.section) {
    const s = inputData.section;
    doc.autoTable({ startY: y,
      head: [['Section Property', 'Value']],
      body: [
        ['Name / Family', `${s.name} (${s.family})`],
        ['Dimensions', `${s.h_mm}×${s.b_mm} mm, t=${s.t_mm} mm`],
        ['I_y', `${((s.Iy_mm4||0)/1e6).toFixed(2)}×10⁶ mm⁴`],
        ['Weight', `${s.weight_kg_m} kg/m`],
        ['Yield Strength', `${s.fy_mpa} MPa`],
      ],
      theme: 'grid',
      headStyles: { fillColor: [30,58,138] },
      styles: { fontSize: 9 }
    });
    y = doc.lastAutoTable.finalY + 10;
  }

  if (inputData.loads?.length) {
    doc.autoTable({ startY: y,
      head: [['Load Type', 'Linear (kN/m)', 'Area (kN/m²)']],
      body: inputData.loads.map(l => [l.type.toUpperCase(), l.value.toFixed(3), (l.value/(inputData.geometry?.spacing||1)).toFixed(3)]),
      theme: 'striped',
      headStyles: { fillColor: [30,58,138] },
      styles: { fontSize: 9 }
    });
    y = doc.lastAutoTable.finalY + 10;
  }

  if (resultData?.summary) {
    if (y > 210) { doc.addPage(); y = M; }
    doc.setFontSize(13); doc.setFont('helvetica', 'bold');
    doc.text('2. Analysis Results', M, y); y += 8;

    doc.autoTable({ startY: y,
      head: [['Check', 'Value', 'Utilization', 'Status']],
      body: Object.entries(resultData.summary)
        .filter(([,v]) => v && typeof v === 'object')
        .map(([k,v]) => [
          k.replace(/_/g, ' '),
          v.value?.toFixed(2) || '—',
          v.utilization ? `${(v.utilization*100).toFixed(1)}%` : '—',
          v.status || 'OK'
        ]),
      theme: 'grid',
      headStyles: { fillColor: [15,23,42] },
      styles: { fontSize: 9 },
      didDrawCell: (data) => {
        if (data.section === 'body' && data.column.index === 3) {
          const raw = data.cell.raw;
          doc.setFont('helvetica', 'bold');
          if (raw === 'FAIL') doc.setTextColor(185, 28, 28);
          else if (raw === 'WARNING') doc.setTextColor(146, 64, 14);
          else doc.setTextColor(21, 128, 61);
        }
      }
    });
  }

  const n = doc.internal.getNumberOfPages();
  for (let i = 1; i <= n; i++) {
    doc.setPage(i);
    doc.setFontSize(8); doc.setTextColor(150); doc.setFont('helvetica', 'normal');
    doc.text(`Page ${i} of ${n}  ·  Purlin Enterprise`, 105, 290, { align: 'center' });
  }
  return doc;
};

export const generateLaTeXReport = (inputData, resultData) => {
  const sec = inputData.section || {};
  const geo = inputData.geometry || {};
  const uls = resultData?.design?.uls || {};
  const sls = resultData?.design?.sls || {};
  const loads = inputData.loads || [];

  const loadRows = loads.map((l) =>
    `${l.type} & ${(l.value || 0).toFixed(2)} & ${((l.value || 0) * 1.5).toFixed(2)} & kN/m \\\\`
  ).join('\n');

  const date = new Date().toISOString().split('T')[0];
  const ltb = uls.ltb || {};
  const ltbSection = ltb.Active ? `
\\subsection{Lateral Torsional Buckling Check}
\\begin{tabular}{lcc}\\toprule
Parameter & Symbol & Value \\\\\\
\\midrule
Elastic Critical Moment & $M_{cr}$ & ${(ltb.M_cr_kNm || 0).toFixed(2)} kNm \\\\ 
Relative Slenderness & $\\bar{\\lambda}_{LT}$ & ${(ltb.lambda_LT || 0).toFixed(3)} \\\\ 
Reduction Factor & $\\chi_{LT}$ & ${(ltb.chi_LT || 0).toFixed(3)} \\\\ 
Buckling Curve & - & ${ltb.curve || '-'} \\\\ 
\\bottomrule
\\end{tabular}
` : `
\\subsection{Lateral Torsional Buckling}
LTB not active (section assumed fully restrained).
`;

  return `\\documentclass[a4paper,11pt]{article}
\\usepackage[utf8]{inputenc}
\\usepackage[T1]{fontenc}
\\usepackage{booktabs,geometry,xcolor,amsmath,siunitx,tabularx,tikz}
\\usepackage{hyperref}
\\usetikzlibrary{arrows.meta,positioning}
\\geometry{margin=2.5cm}
\\setlength{\\parindent}{0pt}
\\title{\\Huge\\textbf{Purlin Design Calculation Note}}
\\author{Purlin Enterprise Suite}
\\date{${date}}
\\begin{document}
\\maketitle
\\section{Design Inputs}
\\subsection{Geometry}
\\begin{tabularx}{\\textwidth}{lXr}
\\toprule
Parameter & Value & Unit \\\\
\\midrule
Span length(s) & ${(geo.spans || [0]).join(' + ')} & m \\\\
Purlin spacing & ${geo.spacing || 0} & m \\\\
Roof angle & ${geo.roof_angle || 0} & deg \\\\
Support condition & ${(geo.supports || []).join(' $\\to$ ')} & - \\\\
\\bottomrule
\\end{tabularx}

\\subsection{Section Properties --- ${sec.name || 'Custom'}}
\\begin{tabular}{ll}\\toprule
Property & Value \\\\
\\midrule
Height $h$ & \\SI{${sec.h_mm || 0}}{mm} \\\\
Width $b$ & \\SI{${sec.b_mm || 0}}{mm} \\\\
Flange thickness $t_f$ & \\SI{${sec.tf_mm || sec.t_mm || 0}}{mm} \\\\
Web thickness $t_w$ & \\SI{${sec.tw_mm || sec.t_mm || 0}}{mm} \\\\
Area $A$ & \\SI{${((sec.A_mm2 || 0) / 100).toFixed(2)}}{cm^2} \\\\
Weight & \\SI{${(sec.G_kgpm || sec.weight_kg_m || 0).toFixed(2)}}{kg/m} \\\\
\\bottomrule
\\end{tabular}

\\subsection{Applied Loads}
\\begin{tabularx}{\\textwidth}{lXXX}\\toprule
Load Type & Characteristic & Factored ($\\gamma=1.5$) & Unit \\\\
\\midrule
${loadRows || 'N/A & 0.00 & 0.00 & kN/m \\\\'}
\\bottomrule\\end{tabularx}

\\section{Structural Analysis Results}
\\begin{tabular}{lccc}\\toprule
Check & Value & Limit & Utilization \\\\
\\midrule
Bending moment $M_{Ed}$ & \\SI{${(uls.M_Ed || 0).toFixed(2)}}{kNm} & \\SI{${(uls.Mb_Rd_kNm || 0).toFixed(2)}}{kNm} & ${((uls.max_utilization || 0) * 100).toFixed(1)}\\% \\\\
Deflection $\\delta_{max}$ & \\SI{${(sls.actual_deflection || 0).toFixed(2)}}{mm} & \\SI{${(sls.limit_deflection || 0).toFixed(2)}}{mm} & ${((sls.deflection_ratio || 0) * 100).toFixed(1)}\\% \\\\
\\bottomrule\\end{tabular}

${ltbSection}

\\section{Conclusion}
\\textbf{${(uls.max_utilization || 0) <= 1 ? 'PASS: SECTION IS ADEQUATE' : 'FAIL: SECTION IS INADEQUATE'}}\\\\
Maximum utilization: ${((uls.max_utilization || 0) * 100).toFixed(1)}\\%
\\end{document}`;
};

export const downloadBlob = (blob, filename) => {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = filename;
  document.body.appendChild(a); a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
};
