"""
FILE: purlin_optimizer.py
MODULE: Purlin Enterprise Optimizer v1.0
PURPOSE: Finds the lightest section that satisfies all design checks.
ALGORITHM: Linear Search on Weight-Sorted Candidates (Fail-Fast)
STATUS: ENTERPRISE PRODUCTION READY
"""

import logging
import copy
from dataclasses import asdict
from typing import Dict, Any, Optional, Callable

from purlin_db import SectionRepository, Section
from purlin_bridge import DataBridge, DataBridgeError
from purlin_core import PurlinAnalyzer
from purlin_combinator import EurocodeCombinator, RawLoads
from purlin_serviceability import ServiceabilityChecker
from purlin_design_dispatcher import DesignDispatcher, build_design_context

logger = logging.getLogger("PurlinOptimizer")


class StructuralOptimizer:
    def __init__(self, db_path="steel_profiles.db"):
        self.repo = SectionRepository(db_path)

    def find_optimal_section(
            self,
            base_input: Dict[str, Any],
            target_family: str,
            progress_callback: Optional[Callable[[str], None]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Iterates through all sections in 'target_family' (sorted by weight).
        Returns the first section that passes ULS and SLS checks.

        Args:
            base_input: The full input dict from UI (geometry, loads, etc.)
            target_family: 'IPE', 'HEA', 'C', 'Z'
            progress_callback: Function to update UI (e.g. print or progress bar)
        """

        # 1. Fetch Candidates (Sorted by Weight ASC via DB)
        candidates = self.repo.get_sections_by_family(target_family)

        if not candidates:
            logger.warning(f"No candidates found for family: {target_family}")
            return None

        logger.info(f"Starting optimization for {target_family}. {len(candidates)} candidates found.")

        # 2. Iterate
        for sec in candidates:
            sec_name = sec.name
            weight = sec.G_kgpm

            if progress_callback:
                progress_callback(f"Checking {sec_name} ({weight:.1f} kg/m)...")

            # 3. Inject Candidate into Input
            # Deepcopy ensures we don't mutate the base template
            iteration_input = copy.deepcopy(base_input)

            # OVERWRITE SECTION DATA with Candidate Data
            # Note: We use asdict to ensure compatibility with Bridge
            iteration_input["section"] = asdict(sec)

            # 4. Run Pipeline (The Headless Core)
            try:
                # A. Bridge (Validation)
                bridge_out = DataBridge.process(iteration_input)

                # B. Load Generation
                raw_loads = RawLoads(**bridge_out.core_input["loads"])
                combinator = EurocodeCombinator(raw_loads)
                load_cases = combinator.generate_cases()
                bridge_out.core_input["loads"] = load_cases

                # C. FEM Analysis
                analyzer = PurlinAnalyzer()
                res_analysis = analyzer.run_analysis(bridge_out.core_input)

                # D. SLS Check
                checker_sls = ServiceabilityChecker(bridge_out.core_input["geometry"]["spans"][0])
                d_max = res_analysis["summary"]["SLS_01_Deflection"]["d_max_major_m"]
                res_sls = checker_sls.check_vertical(d_max)

                # Fail Fast: If SLS fails, no need to run Design (expensive)
                if res_sls.status != "OK":
                    continue

                # E. Design Dispatcher (ULS)
                ctx = build_design_context(bridge_out.design_payload, design_code="EC3")
                dispatcher = DesignDispatcher(ctx)

                res_design = dispatcher.run_design(
                    section_payload=bridge_out.design_payload,
                    analysis_results=res_analysis,
                    serviceability_summary={
                        "actual_deflection": res_sls.delta_max_mm,
                        "limit_deflection": res_sls.limit_mm,
                        "deflection_ratio": res_sls.ratio,
                        "status": res_sls.status
                    }
                )

                # 5. Check Pass Criteria
                if res_design.uls["status"] == "OK":
                    logger.info(f"✅ OPTIMAL FOUND: {sec_name} (Util: {res_design.uls['max_utilization']:.2f})")

                    # Return the full result package so UI can display it immediately
                    return {
                        "section": sec,
                        "analysis": res_analysis,
                        "design": res_design,
                        "input": iteration_input
                    }

            except Exception as e:
                logger.error(f"Error checking {sec_name}: {e}")
                continue

        # If loop finishes with no success
        logger.warning("Optimization finished. No passing section found.")
        return None