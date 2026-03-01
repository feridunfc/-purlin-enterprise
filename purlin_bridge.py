"""
FILE: purlin_bridge.py
MODULE: Purlin Enterprise Suite - Data Bridge & Validation Layer
"""

from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Union
import math
import json

# Enum import to validate section types
try:
    from purlin_design_dispatcher import SectionType
except ImportError:
    class SectionType:
        COLD_FORMED = "COLD_FORMED"
        HOT_ROLLED = "HOT_ROLLED"

class DataBridgeError(Exception):
    """Custom exception for validation failures in the bridge."""
    pass

@dataclass
class BridgeOutput:
    core_input: Dict[str, Any]      # For PurlinAnalyzer (FEM)
    design_payload: Dict[str, Any]  # For DesignDispatcher
    meta: Dict[str, Any]

class DataBridge:
    """The Gatekeeper."""


    @staticmethod
    def process(raw_input: Any) -> BridgeOutput:
        """
        Main entry point.
        ZIRH: Veri tipi kontrolü eklenmiştir.
        """
        try:
            # --- 🔒 GİRİŞ ZIRHI: Eğer veri string gelirse temizle ---
            if isinstance(raw_input, str):
                try:
                    raw_input = json.loads(raw_input)
                except:
                    raise DataBridgeError("Payload geçerli bir JSON değil.")

            if isinstance(raw_input, list):
                raw_input = raw_input[0] if len(raw_input) > 0 else {}

            # 1. Validate & Convert Geometry
            geo = DataBridge._process_geometry(raw_input.get("geometry", {}))

            # 2. Validate & Convert Section
            sec = DataBridge._process_section(raw_input.get("section", {}))

            # 3. Validate & Convert Loads (Burada _process_loads metoduna gidiyoruz)
            loads = DataBridge._process_loads(raw_input.get("loads", {}))

            # 4. Process Restraints
            restraints = raw_input.get("restraints", {})

            # 5. Construct Final Payloads
            fem_payload = {
                "geometry": geo,
                "section": sec,
                "restraints": restraints,
                "loads": loads # Burası artık bir Dict dönüyor
            }

            design_payload = sec.copy()
            max_span_m = max(geo["spans"])
            design_payload["span_mm"] = max_span_m * 1000.0

            return BridgeOutput(
                core_input=fem_payload,
                design_payload=design_payload,
                meta={"source": "DataBridge_v4_Fixed"}
            )

        except Exception as e:
            if isinstance(e, DataBridgeError): raise e
            raise DataBridgeError(f"Bridge Processing Error: {str(e)}")

    @staticmethod
    def _process_geometry(geo_raw: Dict) -> Dict:
        spans = geo_raw.get("spans", [])
        if not spans: spans = [6.0]

        supports = geo_raw.get("supports", [])
        if not supports:
            supports = ["pinned"] + ["roller"] * len(spans)

        return {
            "spans": [float(L) for L in spans],
            "supports": supports,
            "roof_angle": float(geo_raw.get("roof_angle", 0.0))
        }

    @staticmethod
    def _process_section(sec_raw: Dict) -> Dict:
        """
        Enforces Engineering Rules on Section Properties.
        """

        def _get_float(key, default=0.0):
            val = sec_raw.get(key, default)
            return float(val) if val is not None else default

        name = sec_raw.get("name", "Unknown")
        h = _get_float("h_mm", 200.0)
        b = _get_float("b_mm", 100.0)
        t = _get_float("t_mm", 6.0)

        # 🛑 KRİTİK DÜZELTME: A_mm2 ve diğer eksik parametreler eklendi
        return {
            "name": name,
            "section_type": str(sec_raw.get("section_type", "HOT_ROLLED")),
            "h_mm": h,
            "b_mm": b,
            "t_mm": t,
            "A_mm2": _get_float("A_mm2", 2850.0),  # EKSİK OLAN PARAMETRE
            "Iy_mm4": _get_float("Iy_mm4", 19430000.0),
            "Iz_mm4": _get_float("Iz_mm4", 1420000.0),
            "It_mm4": _get_float("It_mm4", 50000.0),  # Burulma sabiti
            "Iw_mm6": _get_float("Iw_mm6", 1.0e9),  # Çarpılma sabiti
            "Wy_mm3": _get_float("Wy_mm3", 194000.0),  # Mukavemet momenti
            "Wz_mm3": _get_float("Wz_mm3", 28400.0),
            "fy_mpa": _get_float("fy_mpa", 235.0)
        }

    @staticmethod
    def _process_loads(loads_raw: Any) -> Dict:
        """
        ZIRH: Loads listesini FEM motorunun beklediği Dict formatına çevirir.
        Terminaldeki 'AttributeError'ı bu kısım çözer.
        """
        processed_loads = {}

        # Eğer veri string olarak sızdıysa temizle
        if isinstance(loads_raw, str):
            try: loads_raw = json.loads(loads_raw)
            except: loads_raw = []

        # React'tan gelen liste yapısını Dict'e çevir
        if isinstance(loads_raw, list):
            for i, item in enumerate(loads_raw):
                lc = item
                if isinstance(item, str):
                    try: lc = json.loads(item)
                    except: continue

                if isinstance(lc, dict):
                    name = lc.get("name") or f"LC_{i+1}"
                    # FEM motorunun (PurlinCore) beklediği anahtarlar
                    lc_type = str(lc.get("type", "ULS")).lower()
                    val = lc.get("value", None)

                    # Gravity / Wind fallback logic:
                    # - If frontend sends {name,type,value}, use value as gravity unless it's a wind-like type
                    # - If wind-like, use value as q_wind
                    is_wind = lc_type in ("wind", "w", "uplift", "pressure", "suction")

                    qg = lc.get("q_gravity_kn_m") or lc.get("G_kn_m")
                    qw = lc.get("q_wind_kn_m") or lc.get("W_kn_m")

                    if qg is None and not is_wind and val is not None:
                        qg = val

                    if qw is None and is_wind and val is not None:
                        qw = val

                    processed_loads[name] = {
                        "name": name,
                        "q_gravity_kn_m": abs(float(qg or 0.0)),
                        "q_wind_kn_m": abs(float(qw or 0.0)),
                        "type": lc.get("type", "ULS")
                    }

        # Eğer zaten bir dict gelmişse (doğrudan kullanım durumu)
        elif isinstance(loads_raw, dict):
            processed_loads = loads_raw

        return processed_loads
