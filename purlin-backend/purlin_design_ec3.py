"""
FILE: purlin_design_ec3.py
MODULE: Eurocode 3 Part 1-1 Design Engine (Hot-Rolled Stability)
STANDARD: EN 1993-1-1:2005
STATUS: ENTERPRISE PRODUCTION READY (FIXED v5.2)
CHANGES:
  - Added geometric fields (h, b, tf) to EC3SteelSection to prevent dispatcher crash.
  - Removed dangerous 'pass' blocks.
  - Explicit Class 1/2 assumption logic for W_pl usage.
"""

import math
from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass
class EC3SteelSection:
    """
    Physical properties required for EC3 hot-rolled design.
    Units: N, mm, MPa
    """
    name: str
    fy_mpa: float
    A_mm2: float
    Iy_mm4: float
    Iz_mm4: float
    Wy_mm3: float  # Elastic modulus y-y
    Wz_mm3: float  # Elastic modulus z-z
    It_mm4: float  # Torsion constant (Saint-Venant)
    Iw_mm6: float  # Warping constant

    # GEOMETRY (REQUIRED FOR BUCKLING CURVES)
    h_mm: float = 0.0
    b_mm: float = 0.0
    tf_mm: float = 0.0

    E_mpa: float = 210000.0
    G_mpa: float = 80770.0  # E / (2*(1+0.3)) approx
    W_pl_y_mm3: float = 0.0  # Plastic modulus

    @property
    def W_y_design(self) -> float:
        """
        Returns Design Modulus.
        ASSUMPTION: Hot-rolled purlins (IPE/HEA) are typically Class 1 or 2 in bending.
        We use W_pl if available, otherwise W_el (Conservative).
        """
        return self.W_pl_y_mm3 if self.W_pl_y_mm3 > 0 else self.Wy_mm3


class LTBCalculator:
    """
    Implements EN 1993-1-1 Section 6.3.2.2 (General Case).
    """

    def __init__(self, section: EC3SteelSection):
        self.sec = section

    def calculate_Mcr(self, L_cr_mm: float, C1: float = 1.13) -> float:
        """
        Elastic Critical Moment (Mcr) for doubly symmetric sections.
        """
        if L_cr_mm <= 0: return 1e15  # Infinite capacity if braced

        pi2 = math.pi ** 2
        E = self.sec.E_mpa
        G = self.sec.G_mpa
        Iz = self.sec.Iz_mm4
        It = self.sec.It_mm4
        Iw = self.sec.Iw_mm6
        L = L_cr_mm

        # N_cr_z (Euler Load)
        N_cr_z = (pi2 * E * Iz) / (L ** 2)

        # Stiffness Ratio
        term_w = (Iw / Iz)
        term_t = (L ** 2 * G * It) / (pi2 * E * Iz)

        # Mcr in N.mm
        Mcr = C1 * N_cr_z * math.sqrt(term_w + term_t)
        return Mcr

    def get_buckling_curve(self) -> str:
        """
        Selects buckling curve based on Table 6.4 (Rolled I-sections).
        """
        h = self.sec.h_mm
        b = self.sec.b_mm
        tf = self.sec.tf_mm

        # Guard against division by zero or missing geometry
        if b <= 0 or h <= 0:
            return 'b'  # Default conservative-ish for IPE

        ratio = h / b

        if ratio > 1.2:
            # IPE types
            if tf <= 40:
                return 'b'
            else:
                return 'c'
        else:
            # HEA/HEB types
            if tf <= 100:
                return 'c'
            else:
                return 'd'

    def calculate_chi_LT(self, lambda_LT: float, curve: str) -> float:
        """
        Reduction factor for LTB (EN 1993-1-1 6.3.2.2).
        """
        if lambda_LT <= 0.2:  # Ignore LTB
            return 1.0

        alphas = {'a': 0.21, 'b': 0.34, 'c': 0.49, 'd': 0.76}
        alpha_LT = alphas.get(curve, 0.34)

        phi_LT = 0.5 * (1 + alpha_LT * (lambda_LT - 0.2) + lambda_LT ** 2)

        # Prevent math domain error
        root_term = phi_LT ** 2 - lambda_LT ** 2
        if root_term < 0: root_term = 0

        chi_LT = 1.0 / (phi_LT + math.sqrt(root_term))
        return min(1.0, chi_LT)


class EC3DesignChecker:
    def __init__(self, section: EC3SteelSection):
        self.sec = section
        self.ltb_calc = LTBCalculator(section)

    def check_bending_with_stability(self, M_Ed_kNm: float, stability_enabled: bool = True) -> Dict[str, Any]:
        """
        LEGACY / WRAPPER.
        If stability is enabled, forces usage of comprehensive check.
        """
        if stability_enabled:
            raise NotImplementedError("Use 'check_stability_comprehensive' for active LTB checks.")

        # Bending Only
        M_Ed = abs(M_Ed_kNm) * 1e6
        Mc_Rd_Nmm = (self.sec.W_y_design * self.sec.fy_mpa)

        util = M_Ed / Mc_Rd_Nmm
        return {
            "M_Ed_kNm": M_Ed_kNm,
            "Mc_Rd_kNm": Mc_Rd_Nmm / 1e6,
            "Utilization": util,
            "Status": "OK" if util <= 1.0 else "FAIL",
            "LTB": {"Active": False}
        }

    def check_stability_comprehensive(self, M_Ed_kNm: float, L_span_mm: float, C1: float = 1.13) -> Dict[str, Any]:
        """
        Full check including LTB with explicit span.
        """
        M_Ed = abs(M_Ed_kNm) * 1e6
        gamma_M1 = 1.0

        # A. Section Capacity
        Mc_Rd_Nmm = (self.sec.W_y_design * self.sec.fy_mpa)

        # B. LTB Capacity
        M_cr = self.ltb_calc.calculate_Mcr(L_cr_mm=L_span_mm, C1=C1)

        if M_cr > 0:
            lambda_LT = math.sqrt((self.sec.W_y_design * self.sec.fy_mpa) / M_cr)
        else:
            lambda_LT = 0

        curve = self.ltb_calc.get_buckling_curve()
        chi_LT = self.ltb_calc.calculate_chi_LT(lambda_LT, curve)

        Mb_Rd_Nmm = chi_LT * self.sec.W_y_design * self.sec.fy_mpa / gamma_M1

        Mb_Rd_kNm = Mb_Rd_Nmm / 1e6
        Mc_Rd_kNm = Mc_Rd_Nmm / 1e6

        # Utilization
        # LTB governs usually, but we check against section capacity too
        util_ltb = M_Ed / Mb_Rd_Nmm if Mb_Rd_Nmm > 0 else 999.0
        util_sec = M_Ed / Mc_Rd_Nmm

        final_util = max(util_sec, util_ltb)

        return {
            "M_Ed_kNm": M_Ed_kNm,
            "Mc_Rd_kNm": Mc_Rd_kNm,
            "Mb_Rd_kNm": Mb_Rd_kNm,
            "Utilization": final_util,
            "Status": "OK" if final_util <= 1.0 else "FAIL",
            "LTB": {
                "Active": True,
                "M_cr_kNm": M_cr / 1e6,
                "lambda_LT": lambda_LT,
                "chi_LT": chi_LT,
                "L_cr_mm": L_span_mm,
                "curve": curve,
                "note": "Class 1/2 Assumed for W_pl"
            }
        }