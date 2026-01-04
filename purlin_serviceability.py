"""
FILE: purlin_serviceability.py
MODULE: Serviceability Limit State (SLS) Checker
DESCRIPTION: Checks vertical and lateral deflections against limits (e.g. L/200).
"""

from dataclasses import dataclass


@dataclass
class DeflectionResult:
    delta_max_mm: float
    limit_mm: float
    ratio: float
    status: str


class ServiceabilityChecker:
    def __init__(self, span_m: float):
        self.L_mm = span_m * 1000.0

        # Standard Limits (EN 1993 / Standard Practice)
        # Vertical: L/200 for Total Load
        # Lateral: L/150 (less critical usually)
        self.limit_ratio_vertical = 200.0
        self.limit_ratio_lateral = 150.0

    def check_vertical(self, d_max_m: float) -> DeflectionResult:
        d_mm = abs(d_max_m) * 1000.0
        limit = self.L_mm / self.limit_ratio_vertical
        ratio = d_mm / limit
        status = "OK" if ratio <= 1.0 else "FAIL"
        return DeflectionResult(d_mm, limit, ratio, status)

    def check_lateral(self, d_max_m: float) -> DeflectionResult:
        d_mm = abs(d_max_m) * 1000.0
        limit = self.L_mm / self.limit_ratio_lateral
        ratio = d_mm / limit
        status = "OK" if ratio <= 1.0 else "FAIL"
        return DeflectionResult(d_mm, limit, ratio, status)