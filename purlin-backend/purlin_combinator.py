"""
FILE: purlin_combinator.py
MODULE: Load Combination Generator v2.1
DESCRIPTION: Generates ULS/SLS loads with readable formula descriptions.
STATUS: CORE COMPONENT (DO NOT DELETE)
"""

from dataclasses import dataclass
from typing import List, Dict


@dataclass
class RawLoads:
    """
    Container for characteristic loads input by the user.
    """
    G_kn_m: float = 0.0
    S_kn_m: float = 0.0
    W_pressure_kn_m: float = 0.0
    W_suction_kn_m: float = 0.0


class EurocodeCombinator:
    """
    Implements EN 1990 Load Combinations (STR/GEO).
    """

    def __init__(self, loads: RawLoads):
        self.loads = loads
        # Partial Factors (Eurocode 0)
        self.gamma_G_sup = 1.35  # Unfavourable Dead Load
        self.gamma_G_inf = 1.00  # Favourable Dead Load
        self.gamma_Q = 1.50  # Live/Wind Load

        # Psi Factors (Standard Roof)
        self.psi0_S = 0.50  # Snow
        self.psi0_W = 0.60  # Wind

    def generate_cases(self) -> List[Dict]:
        """
        Returns a list of load cases ready for the FEM solver.
        """
        G = self.loads.G_kn_m
        S = self.loads.S_kn_m
        W_p = self.loads.W_pressure_kn_m
        W_s = self.loads.W_suction_kn_m

        cases = []

        # 1. ULS-01: Gravity Dominant (1.35G + 1.5S)
        # Most common governing case for downward bending
        q1 = (self.gamma_G_sup * G) + (self.gamma_Q * S)
        cases.append({
            "name": "ULS_01_Gravity",
            "description": f"{self.gamma_G_sup}*G + {self.gamma_Q}*S",
            "type": "ULS",
            "q_gravity_kn_m": -abs(q1),  # Negative = Downward
            "q_wind_kn_m": 0.0
        })

        # 2. ULS-02: Wind Pressure Dominant (1.35G + 1.5W + 1.5*psi*S)
        # Combined downward action
        q2_g = (self.gamma_G_sup * G) + (self.gamma_Q * self.psi0_S * S)
        q2_w = (self.gamma_Q * W_p)
        cases.append({
            "name": "ULS_02_Wind_Pressure",
            "description": f"{self.gamma_G_sup}*G + {self.gamma_Q}*W_p + {self.gamma_Q}*{self.psi0_S}*S",
            "type": "ULS",
            "q_gravity_kn_m": -abs(q2_g),
            "q_wind_kn_m": -abs(q2_w)
        })

        # 3. ULS-03: Wind Suction (Uplift) (1.0G + 1.5W_suction)
        # Critical for bottom flange stability (Gravity helps, Wind lifts)
        # Note: We use Gamma_G_inf (1.0) because Dead Load is favourable here.
        q3_g = (self.gamma_G_inf * G)
        q3_w = (self.gamma_Q * W_s)
        cases.append({
            "name": "ULS_03_Wind_Suction",
            "description": f"{self.gamma_G_inf}*G + {self.gamma_Q}*W_s (Uplift)",
            "type": "ULS",
            "q_gravity_kn_m": -abs(q3_g),  # Downward
            "q_wind_kn_m": abs(q3_w)  # Upward (Positive)
        })

        # 4. SLS-01: Serviceability (Characteristic: 1.0G + 1.0S)
        # For deflection checks (L/200)
        cases.append({
            "name": "SLS_01_Deflection",
            "description": "1.0*G + 1.0*S (Characteristic)",
            "type": "SLS",
            "q_gravity_kn_m": -(1.0 * G + 1.0 * S),
            "q_wind_kn_m": 0.0
        })

        return cases