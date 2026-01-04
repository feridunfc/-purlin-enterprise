"""
FILE: purlin_design_cfs.py
MODULE: EN 1993-1-3 Cold-Formed Design Engine v1.1
STATUS: FIXED (Variable Name Correction)
DESCRIPTION: Calculates Effective Section Properties for C/Z Purlins.
"""

import numpy as np
import math
from dataclasses import dataclass

@dataclass
class CFS_Section:
    """
    Geometry for Cold-Formed C or Z Section.
    """
    name: str
    h_mm: float      # Total height
    b_mm: float      # Flange width
    c_mm: float      # Lip (stiffener) length
    t_mm: float      # Thickness
    r_mm: float = 3.0 # Internal radius (default 3mm)
    fy_mpa: float = 350.0 # Standard high-strength steel for purlins
    E_mpa: float = 210000.0
    type: str = "C"  # "C" or "Z"

    @property
    def A_gross(self):
        # FIX: Added _mm suffix to match dataclass fields
        L_mid = self.h_mm + 2*self.b_mm + 2*self.c_mm
        return L_mid * self.t_mm

class EffectiveWidthCalculator:
    """
    Implements EN 1993-1-5 & 1-3 Effective Width Logic.
    """
    def __init__(self, section: CFS_Section):
        self.sec = section
        self.epsilon = math.sqrt(235.0 / section.fy_mpa)

    def _get_rho(self, lambda_p: float) -> float:
        """Winter's Formula for Reduction Factor Rho."""
        if lambda_p <= 0.673:
            return 1.0
        rho = (lambda_p - 0.055 * (3 + lambda_p)) / (lambda_p**2)
        return min(1.0, max(0.0, rho))

    def calculate_effective_flange(self, stress_ratio_psi: float = 1.0) -> float:
        """Calculates effective width of the compression flange."""
        # Element width (bp)
        bp = self.sec.b_mm - (2 * self.sec.r_mm)

        # Buckling factor k_sigma (Stiffened element with Lip)
        k_sigma = 4.0

        lambda_p = (bp / self.sec.t_mm) / (28.4 * self.epsilon * math.sqrt(k_sigma))
        rho = self._get_rho(lambda_p)
        b_eff = rho * bp
        return b_eff

    def calculate_effective_web(self, is_pure_bending: bool = True) -> float:
        """Calculates effective width of the web."""
        hp = self.sec.h_mm - (2 * self.sec.r_mm)

        if is_pure_bending:
            k_sigma = 23.9 # Pure Bending
            psi = -1.0
        else:
            k_sigma = 4.0 # Pure Compression
            psi = 1.0

        lambda_p = (hp / self.sec.t_mm) / (28.4 * self.epsilon * math.sqrt(k_sigma))
        rho = self._get_rho(lambda_p)
        h_eff = rho * hp
        return h_eff

    def get_effective_properties(self) -> dict:
        """Calculates Weff_y and A_eff."""
        # 1. Flange Effectiveness
        b_eff_top = self.calculate_effective_flange()
        b_gross = self.sec.b_mm - 2*self.sec.r_mm
        loss_flange = (b_gross - b_eff_top) * self.sec.t_mm

        # 2. Web Effectiveness
        h_eff = self.calculate_effective_web(is_pure_bending=True)
        h_gross = self.sec.h_mm - 2*self.sec.r_mm
        loss_web = (h_gross - h_eff) * self.sec.t_mm

        # 3. Calculate Effective Area
        A_gross = self.sec.A_gross
        A_eff = A_gross - loss_flange - loss_web

        # 4. Calculate Effective Inertia (Iy_eff) simplified
        h = self.sec.h_mm
        # Gross Inertia approximation
        Iy_gross = (1/12) * self.sec.t_mm * h**3 + 2 * (self.sec.b_mm * self.sec.t_mm * (h/2)**2)

        # Loss from Top Flange
        I_loss_flange = loss_flange * (h/2)**2
        I_loss_web = 0.0 # Web usually effective in bending or loss is near NA

        Iy_eff = Iy_gross - I_loss_flange - I_loss_web

        # Effective Modulus
        Weff_y = Iy_eff / (h/2)

        return {
            "A_eff_mm2": A_eff,
            "Iy_eff_mm4": Iy_eff,
            "Weff_y_mm3": Weff_y,
            "reduction_factor": A_eff / A_gross
        }

class CFS_DesignChecker:
    """Design Checker for Cold-Formed Sections."""
    def __init__(self, section: CFS_Section):
        self.sec = section
        self.eff_calc = EffectiveWidthCalculator(section)
        self.eff_props = self.eff_calc.get_effective_properties()

    def check_capacity(self, M_Ed_kNm: float) -> dict:
        """Check Moment Capacity: Mc,Rd = Weff * fy / gamma_M0"""
        Weff = self.eff_props["Weff_y_mm3"]
        fy = self.sec.fy_mpa

        Mc_Rd_kNm = (Weff * fy) / 1e6
        utilization = abs(M_Ed_kNm) / Mc_Rd_kNm

        return {
            "Weff_y": Weff,
            "Mc_Rd_kNm": Mc_Rd_kNm,
            "Utilization": utilization,
            "Status": "OK" if utilization <= 1.0 else "FAIL"
        }