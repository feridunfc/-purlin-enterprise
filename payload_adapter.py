import logging
from typing import Dict, Any

logger = logging.getLogger("PayloadAdapter")

class PayloadAdapter:
    @staticmethod
    def normalize(raw_data: Dict[str, Any]) -> Dict[str, Any]:
        # Eğer veri hiç gelmediyse boş sözlük başlat
        if raw_data is None:
            raw_data = {}
        
        data = raw_data.copy()

        # --- 1. SECTION FIX ---
        # "section" anahtarı yoksa veya None ise boş sözlük ata
        sec = data.get("section")
        if sec is None: 
            # Belki "sections.purlin" içindedir?
            sections = data.get("sections", {})
            if sections and isinstance(sections, dict):
                sec = sections.get("purlin", {})
            else:
                sec = {}
        
        # Varsayılan değerlerle doldur (Sistemin çökmemesi için)
        defaults = {
            "name": "IPE 100", "family": "IPE",
            "h_mm": 100.0, "b_mm": 55.0, "t_mm": 4.1,
            "Iy_mm4": 1710000.0, "Iz_mm4": 159000.0,
            "weight_kg_m": 8.1, "fy_mpa": 275.0
        }
        for k, v in defaults.items():
            if k not in sec or sec[k] is None:
                sec[k] = v
        
        data["section"] = sec

        # --- 2. GEOMETRY FIX ---
        geo = data.get("geometry")
        if geo is None: geo = {}
        
        if "spacing" not in geo or geo["spacing"] is None: geo["spacing"] = 1.5
        if "roof_angle" not in geo or geo["roof_angle"] is None: geo["roof_angle"] = 0.0
        if "spans" not in geo or not geo["spans"]: geo["spans"] = [6.0]
        if "supports" not in geo: geo["supports"] = ["pinned", "roller"]
        
        data["geometry"] = geo

        # --- 3. LOADS FIX ---
        loads = data.get("loads")
        if loads is None: loads = []
        
        clean_loads = []
        # Eğer liste geldiyse
        if isinstance(loads, list):
            for item in loads:
                if isinstance(item, dict) and "type" in item and "value" in item:
                    try:
                        clean_loads.append({"type": str(item["type"]), "value": float(item["value"])})
                    except: pass
        # Eğer sözlük geldiyse (Eski frontend formatı)
        elif isinstance(loads, dict):
            for k, v in loads.items():
                try:
                    clean_loads.append({"type": k, "value": float(v)})
                except: pass
                
        if not clean_loads:
            clean_loads = [{"type": "dead", "value": 0.01}]
            
        data["loads"] = clean_loads

        # --- 4. SETTINGS FIX ---
        settings = data.get("design_settings")
        if settings is None: settings = {}
        if "code" not in settings: settings["code"] = "EC3"
        if "sag_rod" not in settings: settings["sag_rod"] = "none"
        data["design_settings"] = settings

        return data
