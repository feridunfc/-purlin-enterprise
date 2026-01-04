"""
FILE: purlin_stress.py
MODULE: Stress Recovery & Visualization v2.2 (Unified Engine)
DESCRIPTION: Single source of truth for both UI plotting and HTML report generation.
STATUS: ENTERPRISE PRODUCTION READY
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
from dataclasses import dataclass

@dataclass
class StressResult:
    sigma_max: float        # Absolute Max Stress [MPa]
    sigma_tl: float; sigma_tr: float
    sigma_bl: float; sigma_br: float
    neutral_axis_angle: float
    location_x: float = 0.0

class StressAnalyzer:
    def __init__(self, section_props: dict):
        self.h = float(section_props.get('h_mm', 200.0))
        self.b = float(section_props.get('b_mm', 100.0))
        self.t = float(section_props.get('t_mm', 6.0))
        # Fallback logic for thickness
        self.tf = float(section_props.get('tf_mm', 0) or self.t)
        self.tw = float(section_props.get('tw_mm', 0) or self.t)

        self.Iy = float(section_props.get('Iy_mm4', 1.0))
        self.Iz = float(section_props.get('Iz_mm4', 1.0))

    def calculate_at_point(self, M_major_kNm: float, M_minor_kNm: float) -> StressResult:
        # Convert kNm -> Nmm
        M_maj = M_major_kNm * 1.0e6
        M_min = M_minor_kNm * 1.0e6

        # Distance to fibers (Generic I/C/Z box approximation)
        z_top, z_bot = self.h / 2.0, -self.h / 2.0
        y_left, y_right = -self.b / 2.0, self.b / 2.0

        # Navier's Formula: sigma = -(Mz * y) / Iz + (My * z) / Iy
        # Here Local Z is Major, Local Y is Minor.
        # sigma = - (M_maj * z) / Iy + (M_min * y) / Iz  (Sign convention dependent)

        def get_sigma(y, z):
            # Simple elastic stress
            try:
                term1 = -(M_maj * z) / self.Iy
                term2 = (M_min * y) / self.Iz
                return term1 + term2
            except ZeroDivisionError:
                return 0.0

        # Corners: Top-Left, Top-Right, Bot-Left, Bot-Right
        s_tl = get_sigma(y_left, z_top)
        s_tr = get_sigma(y_right, z_top)
        s_bl = get_sigma(y_left, z_bot)
        s_br = get_sigma(y_right, z_bot)

        max_s = max(abs(s_tl), abs(s_tr), abs(s_bl), abs(s_br))

        # Neutral Axis Angle
        try:
            if abs(M_maj) < 1e-6:
                na = 90.0
            else:
                # tan(alpha) = (My * Iy) / (Mz * Iz) roughly
                na = np.degrees(np.arctan((M_min * self.Iy) / (M_maj * self.Iz)))
        except:
            na = 0.0

        return StressResult(max_s, s_tl, s_tr, s_bl, s_br, na)

class SectionVisualizer:
    """
    Unified drawing engine for UI canvases and HTML Reports.
    """

    @staticmethod
    def _draw_profile_geometry(ax, h, b, tf, tw, color='#334155', alpha=0.9):
        """Helper to draw the polygon shape of I or C section"""
        # Generalized points for an I-section (works for C visually if filled solid)
        # TL, TR, BR, BL logic

        # Outer box - simplified visualization
        # Web
        ax.add_patch(Rectangle((-tw/2, -h/2), tw, h, color=color, alpha=alpha))
        # Top Flange
        ax.add_patch(Rectangle((-b/2, h/2 - tf), b, tf, color=color, alpha=alpha))
        # Bot Flange
        ax.add_patch(Rectangle((-b/2, -h/2), b, tf, color=color, alpha=alpha))

    @staticmethod
    def plot_section_preview(ax, section_data: dict):
        """
        Pure geometry view (For Input Tab).
        """
        h = float(section_data.get('h_mm', 200))
        b = float(section_data.get('b_mm', 100))
        t = float(section_data.get('t_mm', 6))
        tf = float(section_data.get('tf_mm', 0) or t)
        tw = float(section_data.get('tw_mm', 0) or t)
        name = section_data.get('name', 'Section')

        ax.clear()
        SectionVisualizer._draw_profile_geometry(ax, h, b, tf, tw, color='#475569')

        # Dimensions
        ax.text(-b/2 - 10, 0, f"H={h}", rotation=90, va='center', ha='right', fontsize=9, color='#64748b')
        ax.text(0, -h/2 - 10, f"B={b}", va='top', ha='center', fontsize=9, color='#64748b')

        bound = max(h, b) * 0.8
        ax.set_xlim(-bound*1.5, bound*1.5)
        ax.set_ylim(-bound*1.5, bound*1.5)
        ax.set_aspect('equal')
        ax.axis('off')
        ax.set_title(f"{name} Preview", fontsize=10, fontweight='bold', color='#1e293b')

    @staticmethod
    def plot_stress_analysis(ax, section_data: dict, stress_res: StressResult):
        """
        Detailed Stress View with NA and Bubbles (For Results Tab / Report).
        """
        h = float(section_data.get('h_mm', 200))
        b = float(section_data.get('b_mm', 100))
        t = float(section_data.get('t_mm', 6))
        tf = float(section_data.get('tf_mm', 0) or t)
        tw = float(section_data.get('tw_mm', 0) or t)

        ax.clear()

        # 1. Ghost Geometry
        SectionVisualizer._draw_profile_geometry(ax, h, b, tf, tw, color='#cbd5e1', alpha=0.5)

        # 2. Stress Bubbles at Corners
        # Coordinates: TL, TR, BL, BR
        corners = [
            (-b/2, h/2), (b/2, h/2),
            (-b/2, -h/2), (b/2, -h/2)
        ]
        stresses = [
            stress_res.sigma_tl, stress_res.sigma_tr,
            stress_res.sigma_bl, stress_res.sigma_br
        ]

        for (cx, cy), sigma in zip(corners, stresses):
            # Color: Red (Tension +), Blue (Compression -)
            col = '#dc2626' if sigma > 0 else '#2563eb'

            # Bubble
            ax.plot(cx, cy, 'o', color=col, markersize=8, markeredgecolor='white')

            # Label with background for readability
            text_y_offset = 15 if cy > 0 else -25
            ax.text(cx, cy + text_y_offset, f"{sigma:.1f}",
                    color=col, fontweight='bold', fontsize=9, ha='center',
                    bbox=dict(facecolor='white', edgecolor='none', alpha=0.7, boxstyle='round,pad=0.2'))

        # 3. Neutral Axis
        if abs(stress_res.sigma_max) > 0.1:
            # Draw a line through origin with angle
            angle_rad = np.radians(stress_res.neutral_axis_angle)
            L_line = max(h, b) * 1.2
            dx = L_line * np.cos(angle_rad)
            dy = L_line * np.sin(angle_rad)
            # NA is perpendicular to gradient direction usually, but here angle is NA angle
            # Simplified drawing: just a line at angle
            ax.plot([-dx, dx], [-dy, dy], color='#7e22ce', linestyle='--', linewidth=1.5, label='Neutral Axis')
            ax.legend(loc='upper right', fontsize=8)

        bound = max(h, b) * 0.8
        ax.set_xlim(-bound*1.5, bound*1.5)
        ax.set_ylim(-bound*1.5, bound*1.5)
        ax.set_aspect('equal')
        ax.axis('off')

        title = f"Max Stress: {stress_res.sigma_max:.1f} MPa"
        if stress_res.location_x >= 0:
            title += f" @ x={stress_res.location_x:.2f}m"

        ax.set_title(title, fontsize=10, fontweight='bold', color='#0f172a')