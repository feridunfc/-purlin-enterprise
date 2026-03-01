"""
FILE: purlin_report_enterprise.py
MODULE: Purlin Enterprise Report v2.1 (FIXED)
DESCRIPTION: Generates a rich HTML calculation note with embedded charts,
             section drawings, and detailed step-by-step verification.
STATUS: ENTERPRISE PRODUCTION READY
"""

import os
import datetime
import base64
import io
import math
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
import numpy as np

# Use Agg backend to prevent GUI conflicts
matplotlib.use('Agg')

class ProfessionalReportGenerator:
    def __init__(self, project_name="Structural Calculation Note", engineer="Chief Engineer"):
        self.project_name = project_name
        self.engineer = engineer
        self.date = datetime.datetime.now().strftime("%d %B %Y, %H:%M")
        self.report_id = f"CALC-{datetime.datetime.now().strftime('%Y%m%d-%H%M')}"

        self.input_data = {}
        self.analysis_results = {}
        self.design_results = {}

    def set_input_data(self, data): self.input_data = data
    def set_analysis_results(self, data): self.analysis_results = data
    def set_design_results(self, uls, sls, meta):
        self.design_results = {"uls": uls, "sls": sls, "meta": meta}

    # =========================================================================
    # VISUALIZATION ENGINE (MATPLOTLIB TO BASE64)
    # =========================================================================
    def _plot_to_base64(self, fig):
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', dpi=100)
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        plt.close(fig)
        return f"data:image/png;base64,{img_str}"

    def _create_section_drawing(self):
        """Draws the cross-section (I-beam or Channel) based on dimensions."""
        sec = self.input_data.get("section", {})
        stype = sec.get("section_type", "HOT_ROLLED")

        h = float(sec.get("h_mm", 200))
        b = float(sec.get("b_mm", 100))
        tf = float(sec.get("tf_mm", 10))
        tw = float(sec.get("tw_mm", 6))
        if tw <= 0: tw = float(sec.get("t_mm", 6)) # Fallback

        fig, ax = plt.subplots(figsize=(3, 3))

        if "IPE" in sec.get("name", "") or "HEA" in sec.get("name", "") or stype == "HOT_ROLLED":
            # Draw I-Section
            # Web
            ax.add_patch(Rectangle((-tw/2, -h/2), tw, h, color='#334155'))
            # Top Flange
            ax.add_patch(Rectangle((-b/2, h/2 - tf), b, tf, color='#334155'))
            # Bot Flange
            ax.add_patch(Rectangle((-b/2, -h/2), b, tf, color='#334155'))
        else:
            # Draw Channel (C-Section) - Simplified
            # Web
            ax.add_patch(Rectangle((-tw/2, -h/2), tw, h, color='#334155'))
            # Top Flange
            ax.add_patch(Rectangle((-tw/2, h/2 - tf), b, tf, color='#334155'))
            # Bot Flange
            ax.add_patch(Rectangle((-tw/2, -h/2), b, tf, color='#334155'))

        ax.set_xlim(-b, b)
        ax.set_ylim(-h*0.8, h*0.8)
        ax.axis('off')
        ax.set_aspect('equal')
        return self._plot_to_base64(fig)

    def _create_moment_diagram(self):
        """Plots the bending moment diagram with positive/negative separation."""
        meta = self.design_results.get("meta", {})
        gov_case = meta.get("governing_case", "")

        if gov_case not in self.analysis_results.get("detailed", {}):
            return None

        data = self.analysis_results["detailed"][gov_case]["major"]
        x = np.array(data.get("x", []), dtype=float)
        M = np.array(data.get("M", []), dtype=float)
        if x.size == 0 or M.size == 0:
            return None

        fig, ax = plt.subplots(figsize=(8, 3))
        ax.plot(x, M, color='#334155', linewidth=1.5)
        ax.fill_between(x, 0, M, where=(M >= 0), interpolate=True,
                        color='#2563eb', alpha=0.30, label='Positive moment (+)')
        ax.fill_between(x, 0, M, where=(M < 0), interpolate=True,
                        color='#ef4444', alpha=0.30, label='Negative moment (-)')
        ax.set_title(f"Bending Moment Diagram ($M_y$) - {gov_case}", fontsize=10)
        ax.set_xlabel("Span (m)")
        ax.set_ylabel("Moment (kNm)")
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.axhline(0, color='black', linewidth=0.7)

        pos_max = float(np.max(M))
        neg_min = float(np.min(M))
        ax.text(0.02, 0.92, f"M+ max: {pos_max:.2f} kNm", transform=ax.transAxes,
                fontsize=9, color='#1d4ed8', bbox=dict(facecolor='white', alpha=0.8, edgecolor='none'))
        ax.text(0.02, 0.82, f"M- max: {neg_min:.2f} kNm", transform=ax.transAxes,
                fontsize=9, color='#b91c1c', bbox=dict(facecolor='white', alpha=0.8, edgecolor='none'))
        ax.legend(loc='upper right', fontsize=8)

        return self._plot_to_base64(fig)

    # =========================================================================
    # HTML GENERATION
    # =========================================================================
    def _get_css(self):
        return """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
            body { font-family: 'Inter', sans-serif; color: #1e293b; background: #f8fafc; margin: 0; padding: 40px; }
            .page { background: white; max-width: 900px; margin: 0 auto; padding: 50px; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1); border-radius: 8px; }
            
            /* Header */
            header { border-bottom: 2px solid #e2e8f0; padding-bottom: 20px; margin-bottom: 40px; display: flex; justify-content: space-between; }
            h1 { font-size: 24px; color: #0f172a; margin: 0; text-transform: uppercase; letter-spacing: 0.5px; }
            .subtitle { color: #64748b; font-size: 14px; margin-top: 5px; }
            .meta-table td { font-size: 12px; color: #475569; padding: 2px 10px; text-align: right; }
            
            /* Sections */
            h2 { font-size: 16px; color: #3b82f6; text-transform: uppercase; border-left: 4px solid #3b82f6; padding-left: 10px; margin-top: 40px; }
            h3 { font-size: 14px; color: #334155; margin-top: 25px; font-weight: 600; }
            
            /* Tables */
            table.data { width: 100%; border-collapse: collapse; font-size: 13px; margin: 15px 0; }
            table.data th { background: #f1f5f9; color: #475569; padding: 8px; text-align: left; font-weight: 600; border-bottom: 2px solid #cbd5e1; }
            table.data td { padding: 8px; border-bottom: 1px solid #e2e8f0; color: #334155; }
            table.data tr:last-child td { border-bottom: none; }
            
            /* Visual Grid */
            .grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 30px; }
            .card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 15px; }
            
            /* Badges */
            .badge { display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: bold; }
            .pass { background: #dcfce7; color: #166534; }
            .fail { background: #fee2e2; color: #991b1b; }
            
            /* Images */
            img.chart { width: 100%; height: auto; border: 1px solid #e2e8f0; border-radius: 4px; }
            img.section-draw { display: block; margin: 0 auto; max-height: 150px; }
            
            /* Footer */
            footer { margin-top: 60px; text-align: center; font-size: 11px; color: #94a3b8; border-top: 1px solid #e2e8f0; padding-top: 20px; }
            
            @media print {
                body { background: white; padding: 0; }
                .page { box-shadow: none; max-width: 100%; padding: 0; }
                .no-print { display: none; }
            }
        </style>
        """

    def _generate_content(self):
        sec = self.input_data.get("section", {})
        geo = self.input_data.get("geometry", {})
        loads = self.input_data.get("loads", {}) # Fixed: Now a dict
        uls = self.design_results.get("uls", {})
        meta = self.design_results.get("meta", {})
        sls = self.design_results.get("sls", {})

        # 1. Images
        img_section = self._create_section_drawing()
        img_moment = self._create_moment_diagram()

        # 2. Status
        status_badge = f"<span class='badge {'pass' if uls.get('status')=='OK' else 'fail'}'>{uls.get('status')}</span>"

        # 3. LTB Block
        ltb_html = ""
        if uls.get("ltb", {}).get("Active"):
            ltb = uls["ltb"]
            ltb_html = f"""
            <div class="card">
                <h3>Stability Verification (LTB)</h3>
                <table class="data">
                    <tr><td>Elastic Critical Moment ($M_{{cr}}$)</td><td>{ltb.get('M_cr_kNm', 0):.2f} kNm</td></tr>
                    <tr><td>Relative Slenderness ($\\overline{{\\lambda}}_{{LT}}$)</td><td>{ltb.get('lambda_LT', 0):.3f}</td></tr>
                    <tr><td>Buckling Curve</td><td>{ltb.get('curve', '-')}</td></tr>
                    <tr><td>Reduction Factor ($\\chi_{{LT}}$)</td><td><strong>{ltb.get('chi_LT', 0):.3f}</strong></td></tr>
                    <tr><td>Unbraced Length ($L_{{cr}}$)</td><td>{ltb.get('L_cr_mm', 0)/1000:.2f} m</td></tr>
                </table>
            </div>
            """
        else:
            ltb_html = "<div class='card'><p>Lateral Torsional Buckling is <strong>NOT ACTIVE</strong> (Section assumed fully braced).</p></div>"

        # HTML BODY
        return f"""
        <div class="page">
            <header>
                <div>
                    <h1>{self.project_name}</h1>
                    <div class="subtitle">Structural Design Calculation Note</div>
                </div>
                <table class="meta-table">
                    <tr><td>Engineer:</td><td><strong>{self.engineer}</strong></td></tr>
                    <tr><td>Date:</td><td>{self.date}</td></tr>
                    <tr><td>Ref ID:</td><td>{self.report_id}</td></tr>
                </table>
            </header>

            <div class="grid-2">
                <div>
                    <h2>1. Design Inputs</h2>
                    <table class="data">
                        <tr><th colspan="2">Geometry</th></tr>
                        <tr><td>Span Length</td><td>{geo.get('spans', [0])[0]} m</td></tr>
                        <tr><td>Roof Angle</td><td>{geo.get('roof_angle', 0)}°</td></tr>
                        <tr><td>Support Condition</td><td>{', '.join(geo.get('supports', []))}</td></tr>
                    </table>
                    
                    <table class="data">
                        <tr><th colspan="2">Loads (Characteristic)</th></tr>
                        <tr><td>Dead Load (G)</td><td>{loads.get('G_kn_m', 0):.2f} kN/m</td></tr>
                        <tr><td>Live Load (S)</td><td>{loads.get('S_kn_m', 0):.2f} kN/m</td></tr>
                        <tr><td>Wind Pressure (W+)</td><td>{loads.get('W_pressure_kn_m', 0):.2f} kN/m</td></tr>
                        <tr><td>Wind Suction (W-)</td><td>{loads.get('W_suction_kn_m', 0):.2f} kN/m</td></tr>
                    </table>
                </div>
                
                <div class="card" style="text-align:center;">
                    <h3>{sec.get('name')}</h3>
                    <img src="{img_section}" class="section-draw" />
                    <table class="data" style="margin-top:10px;">
                        <tr><td>Height (h)</td><td>{sec.get('h_mm')} mm</td></tr>
                        <tr><td>Width (b)</td><td>{sec.get('b_mm')} mm</td></tr>
                        <tr><td>Material</td><td>Fy {sec.get('fy_mpa')}</td></tr>
                        <tr><td>Type</td><td>{sec.get('section_type')}</td></tr>
                    </table>
                </div>
            </div>

            <h2>2. Analysis & Design Results</h2>
            <div class="card">
                <h3>Governing Load Case: {meta.get('governing_case')}</h3>
                <img src="{img_moment}" class="chart" />
            </div>

            <div class="grid-2" style="margin-top:20px;">
                <div class="card">
                    <h3>Ultimate Limit State (ULS)</h3>
                    <table class="data">
                        <tr><td>Design Moment ($M_{{Ed}}$)</td><td>{uls.get('M_Ed', 0):.2f} kNm</td></tr>
                        <tr><td>Resistance Moment ($M_{{Rd}}$)</td><td>{uls.get('Mb_Rd_kNm', 0):.2f} kNm</td></tr>
                        <tr><td><strong>Utilization Ratio</strong></td><td><strong style="font-size:16px;">{uls.get('max_utilization', 0):.3f}</strong></td></tr>
                        <tr><td>Check Status</td><td>{status_badge}</td></tr>
                    </table>
                </div>
                
                {ltb_html}
            </div>
            
            <div class="card" style="margin-top:20px;">
                <h3>Serviceability (SLS) - Vertical Deflection</h3>
                <table class="data">
                    <tr>
                        <th>Limit (L/200)</th>
                        <th>Actual</th>
                        <th>Ratio</th>
                        <th>Status</th>
                    </tr>
                    <tr>
                        <td>{sls.get('limit_deflection', 0):.1f} mm</td>
                        <td>{sls.get('actual_deflection', 0):.1f} mm</td>
                        <td>{sls.get('deflection_ratio', 0):.2f}</td>
                        <td><span class='badge {'pass' if sls.get('status')=='OK' else 'fail'}'>{sls.get('status')}</span></td>
                    </tr>
                </table>
            </div>

            <div style="margin-top:40px; border-left:4px solid #94a3b8; padding-left:15px; color:#64748b; font-style:italic;">
                <strong>Engineer's Note:</strong> {meta.get('note', 'No additional notes.')}
            </div>

            <footer>
                Generated by Purlin Enterprise Suite v2.1 | Validated Calculation Note
            </footer>
        </div>
        """

    def generate_report(self, filename="Purlin_Report.html"):
        content = self._generate_content()
        css = self._get_css()

        full_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{self.project_name}</title>
            {css}
            <script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>
            <script id="MathJax-script" async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>
        </head>
        <body>
            {content}
        </body>
        </html>
        """

        with open(filename, "w", encoding="utf-8") as f:
            f.write(full_html)

        return os.path.abspath(filename)

    # ... (Sınıfın içine ekle) ...

        # ... (Sınıfın diğer metodları yukarıda) ...

    def _create_stress_map(self):
        """Gelişmiş gerilme dağılımı haritası - kesit üzerinde renk kodlu."""
        sec = self.input_data.get("section", {})
        uls = self.design_results.get("uls", {})

        h = float(sec.get("h_mm", 200) or 200)
        b = float(sec.get("b_mm", 100) or 100)
        M_ed = float(uls.get("M_Ed", 0) or 0) * 1e6  # kNm -> Nmm
        I_y = float(sec.get("Iy_mm4", 1e6) or 1e6)

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 4))

        y = np.linspace(-h / 2, h / 2, 100)
        sigma = (M_ed * y / I_y) / 1e6  # MPa

        ax1.plot(sigma, y, 'b-', linewidth=2)
        ax1.fill_betweenx(y, 0, sigma, where=(sigma >= 0), color='#2563eb', alpha=0.30, label='Tension (+)')
        ax1.fill_betweenx(y, 0, sigma, where=(sigma <= 0), color='#ef4444', alpha=0.30, label='Compression (-)')
        ax1.axvline(0, color='black', linewidth=1)
        ax1.axhline(0, color='black', linewidth=1, linestyle=':')
        ax1.set_xlabel('Stress σ (MPa)')
        ax1.set_ylabel('Section height y (mm)')
        ax1.set_title('Stress Distribution')
        ax1.grid(True, alpha=0.3)
        ax1.legend(fontsize=8)

        ax2.add_patch(Rectangle((-b / 2, -h / 2), b, h, facecolor='#e2e8f0', edgecolor='black'))
        sigma_max = max(float(np.max(np.abs(sigma))), 1e-9)
        for i, yi in enumerate(y):
            if i % 8 == 0:
                color = '#ef4444' if sigma[i] < 0 else '#2563eb'
                width = abs(float(sigma[i])) / sigma_max * b * 0.8
                ax2.add_patch(Rectangle((-width / 2, yi - h / 120), width, h / 60,
                                        facecolor=color, alpha=0.55, edgecolor='none'))

        ax2.set_xlim(-b, b)
        ax2.set_ylim(-h * 0.7, h * 0.7)
        ax2.set_aspect('equal')
        ax2.axis('off')
        ax2.set_title('Stress on Section')

        plt.tight_layout()
        return self._plot_to_base64(fig)

    def _generate_content(self):
        """
        Main logic to assemble the HTML body with all charts and tables.
        """
        sec = self.input_data.get("section", {})
        geo = self.input_data.get("geometry", {})
        loads = self.input_data.get("loads", {})
        uls = self.design_results.get("uls", {})
        meta = self.design_results.get("meta", {})
        sls = self.design_results.get("sls", {})

        # --- 1. GENERATE VISUALS ---
        img_section = self._create_section_drawing()
        img_moment = self._create_moment_diagram()
        img_stress = self._create_stress_map()  # <--- NEW VISUAL

        # --- 2. STATUS BADGE ---
        status_color = 'pass' if uls.get('status') == 'OK' else 'fail'
        status_badge = f"<span class='badge {status_color}'>{uls.get('status')}</span>"

        # --- 3. LTB SECTION HTML ---
        ltb_data = uls.get("ltb", {})
        if ltb_data.get("Active"):
            ltb_html = f"""
            <div class="card">
                <h3>Stability Verification (LTB)</h3>
                <table class="data">
                    <tr><td>Elastic Critical Moment ($M_{{cr}}$)</td><td>{ltb_data.get('M_cr_kNm', 0):.2f} kNm</td></tr>
                    <tr><td>Relative Slenderness ($\\overline{{\\lambda}}_{{LT}}$)</td><td>{ltb_data.get('lambda_LT', 0):.3f}</td></tr>
                    <tr><td>Buckling Curve</td><td>{ltb_data.get('curve', '-')}</td></tr>
                    <tr><td>Reduction Factor ($\\chi_{{LT}}$)</td><td><strong>{ltb_data.get('chi_LT', 0):.3f}</strong></td></tr>
                    <tr><td>Unbraced Length ($L_{{cr}}$)</td><td>{ltb_data.get('L_cr_mm', 0) / 1000:.2f} m</td></tr>
                </table>
                <p style="font-size:11px; color:#ef4444;">Note: {ltb_data.get('note', '')}</p>
            </div>
            """
        else:
            ltb_html = """
            <div class="card">
                <h3>Stability Check</h3>
                <p>Lateral Torsional Buckling is <strong>NOT ACTIVE</strong> (Section assumed fully braced).</p>
            </div>
            """

        # --- 4. ASSEMBLE HTML BODY ---
        return f"""
        <div class="page">
            <header>
                <div>
                    <h1>{self.project_name}</h1>
                    <div class="subtitle">Structural Design Calculation Note</div>
                </div>
                <table class="meta-table">
                    <tr><td>Engineer:</td><td><strong>{self.engineer}</strong></td></tr>
                    <tr><td>Date:</td><td>{self.date}</td></tr>
                    <tr><td>Ref ID:</td><td>{self.report_id}</td></tr>
                </table>
            </header>

            <div class="grid-2">
                <div>
                    <h2>1. Design Inputs</h2>
                    <table class="data">
                        <tr><th colspan="2">Geometry</th></tr>
                        <tr><td>Span Length</td><td>{geo.get('spans', [0])[0]} m</td></tr>
                        <tr><td>Roof Angle</td><td>{geo.get('roof_angle', 0)}°</td></tr>
                        <tr><td>Support Condition</td><td>{', '.join(geo.get('supports', []))}</td></tr>
                    </table>

                    <table class="data">
                        <tr><th colspan="2">Loads (Characteristic)</th></tr>
                        <tr><td>Dead Load (G)</td><td>{loads.get('G_kn_m', 0):.2f} kN/m</td></tr>
                        <tr><td>Live Load (S)</td><td>{loads.get('S_kn_m', 0):.2f} kN/m</td></tr>
                        <tr><td>Wind Pressure (W+)</td><td>{loads.get('W_pressure_kn_m', 0):.2f} kN/m</td></tr>
                        <tr><td>Wind Suction (W-)</td><td>{loads.get('W_suction_kn_m', 0):.2f} kN/m</td></tr>
                    </table>
                </div>

                <div class="card" style="text-align:center;">
                    <h3>Section Profile: {sec.get('name')}</h3>
                    <img src="{img_section}" class="section-draw" />
                    <table class="data" style="margin-top:10px;">
                        <tr><td>Height (h)</td><td>{sec.get('h_mm')} mm</td></tr>
                        <tr><td>Width (b)</td><td>{sec.get('b_mm')} mm</td></tr>
                        <tr><td>Material</td><td>Fy {sec.get('fy_mpa')}</td></tr>
                        <tr><td>Type</td><td>{sec.get('section_type')}</td></tr>
                    </table>
                </div>
            </div>

            <h2>2. Analysis & Design Results</h2>

            <div class="grid-2">
                <div class="card">
                    <h3>Governing Load Case: {meta.get('governing_case')}</h3>
                    <img src="{img_moment}" class="chart" />
                    <p style="font-size:11px; text-align:center; color:#64748b;">Bending Moment Diagram ($M_y$)</p>
                </div>

                <div class="card" style="text-align:center;">
                    <h3>Stress Analysis (ULS)</h3>
                    <img src="{img_stress}" class="chart" />
                    <p style="font-size:11px; color:#64748b;">Normal Stress Distribution ($\sigma_x$)</p>
                </div>
            </div>

            <div class="grid-2" style="margin-top:20px;">
                <div class="card">
                    <h3>Ultimate Limit State (ULS)</h3>
                    <table class="data">
                        <tr><td>Design Moment ($M_{{Ed}}$)</td><td>{uls.get('M_Ed', 0):.2f} kNm</td></tr>
                        <tr><td>Resistance Moment ($M_{{Rd}}$)</td><td>{uls.get('Mb_Rd_kNm', 0):.2f} kNm</td></tr>
                        <tr><td><strong>Utilization Ratio</strong></td><td><strong style="font-size:16px;">{uls.get('max_utilization', 0):.3f}</strong></td></tr>
                        <tr><td>Check Status</td><td>{status_badge}</td></tr>
                    </table>
                </div>

                {ltb_html}
            </div>

            <div class="card" style="margin-top:20px;">
                <h3>Serviceability (SLS) - Vertical Deflection</h3>
                <table class="data">
                    <tr>
                        <th>Limit (L/200)</th>
                        <th>Actual</th>
                        <th>Ratio</th>
                        <th>Status</th>
                    </tr>
                    <tr>
                        <td>{sls.get('limit_deflection', 0):.1f} mm</td>
                        <td>{sls.get('actual_deflection', 0):.1f} mm</td>
                        <td>{sls.get('deflection_ratio', 0):.2f}</td>
                        <td><span class="badge {'pass' if sls.get('status') == 'OK' else 'fail'}">{sls.get('status')}</span></td>
                    </tr>
                </table>
            </div>

            <div style="margin-top:40px; border-left:4px solid #94a3b8; padding-left:15px; color:#64748b; font-style:italic;">
                <strong>Engineer's Note:</strong> {meta.get('note', 'No additional notes.')}
            </div>

            <footer>
                Generated by Purlin Enterprise Suite v2.2 | Validated Calculation Note | {self.report_id}
            </footer>
        </div>
        """
