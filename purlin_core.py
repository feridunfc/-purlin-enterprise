"""
FILE: purlin_core.py
MODULE: Purlin Enterprise Core v3.3
STANDARD: CORE STANDARD (X=Span, Z=Vertical, Y=Lateral)
STATUS: LOCKED PRODUCTION CORE (Fixed OpenSees Warnings)
CHANGES v3.3:
  - ADDED: ops.numberer('RCM') explicitly to silence solver warnings during optimization loops.
"""

import numpy as np
import math
import openseespy.opensees as ops
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass, field, asdict

# ============================================================================
# 1. DATA MODELS
# ============================================================================

@dataclass
class PurlinSection:
    name: str
    A_mm2: float
    Iy_mm4: float
    Iz_mm4: float
    E_mpa: float = 210000.0
    h_mm: float = 0.0
    b_mm: float = 0.0
    tw_mm: float = 0.0
    tf_mm: float = 0.0

    A_m2: float = field(init=False, repr=False)
    Iy_m4: float = field(init=False, repr=False)
    Iz_m4: float = field(init=False, repr=False)
    E_kpa: float = field(init=False, repr=False)

    def __post_init__(self):
        self.A_m2 = self.A_mm2 * 1e-6
        self.Iy_m4 = self.Iy_mm4 * 1e-12
        self.Iz_m4 = self.Iz_mm4 * 1e-12
        self.E_kpa = self.E_mpa * 1000.0

    @classmethod
    def from_dict(cls, data: Dict):
        valid = {k for k in cls.__annotations__ if k not in ['A_m2', 'Iy_m4', 'Iz_m4', 'E_kpa']}
        return cls(**{k: v for k, v in data.items() if k in valid})

@dataclass
class SagRod:
    exists: bool = False
    diameter_mm: float = 12.0
    purlin_spacing_m: float = 2.0
    E_mpa: float = 210000.0

    def get_stiffness_kn_m(self) -> float:
        if not self.exists: return 0.0
        area = math.pi * (self.diameter_mm**2) / 4.0
        return (self.E_mpa * area) / (self.purlin_spacing_m * 1000.0)

    @classmethod
    def from_dict(cls, data: Dict):
        valid = {k for k in cls.__annotations__}
        return cls(**{k: v for k, v in data.items() if k in valid})

@dataclass
class Sheeting:
    exists: bool = False
    stiffness_kn_m_per_m: float = 0.0

    @classmethod
    def from_dict(cls, data: Dict):
        valid = {k for k in cls.__annotations__}
        return cls(**{k: v for k, v in data.items() if k in valid})

@dataclass
class LoadCase:
    name: str
    q_gravity_kn_m: float
    q_wind_kn_m: float = 0.0

    @classmethod
    def from_dict(cls, data: Dict):
        valid = {k for k in cls.__annotations__}
        return cls(**{k: v for k, v in data.items() if k in valid})

# ============================================================================
# 2. PHYSICS ENGINE
# ============================================================================
class LoadProjector:
    def __init__(self, roof_angle_deg: float):
        self.angle = math.radians(roof_angle_deg)
        self.cos_a = math.cos(self.angle)
        self.sin_a = math.sin(self.angle)

    def get_components(self, lc: LoadCase) -> Tuple[float, float]:
        q_major = (lc.q_gravity_kn_m * self.cos_a) + lc.q_wind_kn_m
        q_minor = lc.q_gravity_kn_m * self.sin_a
        return q_major, q_minor

# ============================================================================
# 3. SOLVERS
# ============================================================================
class AbstractPurlinSolver:
    _SIGN_MULTIPLIER = 1.0

    def __init__(self, spans_m: List[float], section: PurlinSection, mesh_density: int = 12):
        self.spans = spans_m
        self.sect = section
        self.mesh_density = mesh_density
        self.node_map = {}
        self.element_topology = []
        self.elements_dict = {}

    def _init_model(self):
        ops.wipe()
        ops.model('basic', '-ndm', 2, '-ndf', 3)

    def _create_mesh_topology(self, extra_nodes: List[float] = []):
        key_points = [0.0]
        curr = 0.0
        for s in self.spans: curr += s; key_points.append(round(curr, 4))
        key_points = sorted(list(set(key_points + extra_nodes)))

        final_nodes = []
        avg_span = sum(self.spans)/len(self.spans) if self.spans else 1.0

        for i in range(len(key_points)-1):
            start, end = key_points[i], key_points[i+1]
            n_seg = max(1, int(self.mesh_density * ((end-start) / avg_span)))
            segment_nodes = np.linspace(start, end, n_seg + 1)
            if i == 0: final_nodes.extend(segment_nodes)
            else: final_nodes.extend(segment_nodes[1:])

        final_nodes = sorted(list(set([round(x, 4) for x in final_nodes])))
        self.node_map = {x: i+1 for i, x in enumerate(final_nodes)}
        for x, tag in self.node_map.items(): ops.node(tag, x, 0.0)

        self.element_topology = []
        sorted_coords = sorted(self.node_map.keys())
        for k in range(len(sorted_coords)-1):
            tag = k + 1
            x_i, x_j = sorted_coords[k], sorted_coords[k+1]
            n_i, n_j = self.node_map[x_i], self.node_map[x_j]
            self.element_topology.append({"tag": tag, "i": n_i, "j": n_j, "L": x_j-x_i, "xi": x_i})

    def _instantiate_elements(self, I_eff: float):
        ops.geomTransf('Linear', 1)
        self.elements_dict = {}
        for data in self.element_topology:
            tag = data["tag"]
            ops.element('elasticBeamColumn', tag, data["i"], data["j"],
                       self.sect.A_m2, self.sect.E_kpa, I_eff, 1)
            self.elements_dict[tag] = data

    def _extract_results(self):
        res = {"x": [], "M": [], "V": [], "w": []}
        sorted_elems = sorted(self.elements_dict.items(), key=lambda x: x[1]["xi"])
        for ele_tag, info in sorted_elems:
            ni, nj = info["i"], info["j"]
            xi_glob, L = info["xi"], info["L"]
            forces = ops.eleResponse(ele_tag, 'forces')
            di = ops.nodeDisp(ni)

            M_val = -forces[2] * self._SIGN_MULTIPLIER

            res["x"].append(xi_glob)
            res["M"].append(M_val)
            res["V"].append(forces[1])
            res["w"].append(di[1])

            if ele_tag == sorted_elems[-1][0]:
                dj = ops.nodeDisp(nj)
                M_end = forces[5] * self._SIGN_MULTIPLIER
                res["x"].append(xi_glob + L)
                res["M"].append(M_end)
                res["V"].append(-forces[4])
                res["w"].append(dj[1])
        return res

    @classmethod
    def calibrate_sign_convention(cls):
        ops.wipe()
        ops.model('basic', '-ndm', 2, '-ndf', 3)
        ops.node(1, 0.0, 0.0); ops.node(2, 10.0, 0.0)
        ops.fix(1, 1, 1, 1); ops.fix(2, 0, 0, 0)
        ops.geomTransf('Linear', 1)
        ops.element('elasticBeamColumn', 1, 1, 2, 0.01, 2e8, 1e-4, 1)
        ops.timeSeries('Linear', 1); ops.pattern('Plain', 1, 1)
        ops.eleLoad('-ele', 1, '-type', '-beamUniform', -1.0)
        ops.system('BandGeneral')
        ops.numberer('RCM') # Silence warning
        ops.constraints('Plain')
        ops.integrator('LoadControl', 1.0)
        ops.algorithm('Linear'); ops.analysis('Static'); ops.analyze(1)
        forces = ops.eleResponse(1, 'forces')
        M_root = -forces[2]
        if M_root > 1.0: cls._SIGN_MULTIPLIER = -1.0
        else: cls._SIGN_MULTIPLIER = 1.0
        ops.wipe()

AbstractPurlinSolver.calibrate_sign_convention()

# ============================================================================
# 4. CONCRETE SOLVERS
# ============================================================================
class MajorSolverXZ(AbstractPurlinSolver):
    def solve(self, load_z: float, supports: List[str]):
        self._init_model()
        self._create_mesh_topology()
        self._instantiate_elements(self.sect.Iy_m4)

        rafter_locs = [0.0]
        curr = 0.0
        for s in self.spans: curr += s; rafter_locs.append(round(curr, 4))
        for i, loc in enumerate(rafter_locs):
            tag = self.node_map[loc]
            sType = supports[i] if i < len(supports) else "free"
            if sType == "fixed": ops.fix(tag, 1, 1, 1)
            elif sType == "pinned": ops.fix(tag, 1, 1, 0)
            elif sType == "roller": ops.fix(tag, 0, 1, 0)

        pat = 1
        ops.timeSeries('Linear', pat); ops.pattern('Plain', pat, pat)
        for tag in self.elements_dict: ops.eleLoad('-ele', tag, '-type', '-beamUniform', load_z)

        # SOLVER CONFIGURATION (FIXED FOR SILENCE)
        ops.system('BandGeneral')
        ops.numberer('RCM')  # <--- CRITICAL FIX
        ops.constraints('Plain')
        ops.integrator('LoadControl', 1.0)
        ops.algorithm('Linear'); ops.analysis('Static'); ops.analyze(1)
        return self._extract_results()

class MinorSolverYZ(AbstractPurlinSolver):
    def solve(self, load_y: float, supports: List[str], sag_rod: SagRod, sheeting: Sheeting):
        self._init_model()
        sag_coords = []
        if sag_rod.exists:
            curr = 0.0
            for span in self.spans:
                sag_coords.append(round(curr + span*0.5, 4))
                curr += span
        self._create_mesh_topology(extra_nodes=sag_coords)
        self._instantiate_elements(self.sect.Iz_m4)

        rafter_locs = [0.0]
        curr = 0.0
        for s in self.spans: curr += s; rafter_locs.append(round(curr, 4))

        rafter_tags = set()
        for i, loc in enumerate(rafter_locs):
            tag = self.node_map[loc]
            sType = supports[i] if i < len(supports) else "free"
            if sType != "free":
                ops.fix(tag, 1, 1, 0)
                rafter_tags.add(tag)

        if sag_rod.exists:
            k_rod = sag_rod.get_stiffness_kn_m()
            ops.uniaxialMaterial('Elastic', 100, k_rod)
            for x in sag_coords:
                tag = self.node_map[x]
                if tag in rafter_tags: continue
                base = tag + 100000
                ops.node(base, x, 0.0); ops.fix(base, 1, 1, 1)
                ops.element('zeroLength', 200000+tag, base, tag, '-mat', 100, '-dir', 2)

        if sheeting.exists and sheeting.stiffness_kn_m_per_m > 0:
            sorted_x = sorted(self.node_map.keys())
            for i, x in enumerate(sorted_x):
                tag = self.node_map[x]
                if tag in rafter_tags: continue

                if i == 0: L_trib = (sorted_x[1] - x) / 2
                elif i == len(sorted_x)-1: L_trib = (x - sorted_x[i-1]) / 2
                else: L_trib = (sorted_x[i+1] - sorted_x[i-1]) / 2

                k_node = sheeting.stiffness_kn_m_per_m * L_trib
                mat_tag = 300000 + tag
                ops.uniaxialMaterial('Elastic', mat_tag, k_node)
                base = tag + 200000
                ops.node(base, x, 0.0); ops.fix(base, 1, 1, 1)
                ops.element('zeroLength', 400000+tag, base, tag, '-mat', mat_tag, '-dir', 2)

        pat = 1
        ops.timeSeries('Linear', pat); ops.pattern('Plain', pat, pat)
        for tag in self.elements_dict: ops.eleLoad('-ele', tag, '-type', '-beamUniform', load_y)

        # SOLVER CONFIGURATION (FIXED FOR SILENCE)
        ops.system('BandGeneral')
        ops.numberer('RCM')  # <--- CRITICAL FIX
        ops.constraints('Plain')
        ops.integrator('LoadControl', 1.0)
        ops.algorithm('Linear'); ops.analysis('Static'); ops.analyze(1)
        return self._extract_results()


import numpy as np
from typing import Dict, Any


class PurlinAnalyzer:
    def run_analysis(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        ZIRHLI ANALİZ MOTORU: Giriş verisini doğrular ve FEM pipeline'ını yürütür.
        """
        # 1. Temel Geometri ve Kesit Hazırlığı
        spans = input_data["geometry"]["spans"]
        supports = input_data["geometry"]["supports"]
        angle = input_data["geometry"].get("roof_angle", 0.0)

        sect = PurlinSection.from_dict(input_data["section"])
        sag_rod = SagRod.from_dict(input_data.get("restraints", {}).get("sag_rod", {}))
        sheeting = Sheeting.from_dict(input_data.get("restraints", {}).get("sheeting", {}))

        projector = LoadProjector(angle)
        output = {"summary": {}, "detailed": {}}

        # 2. 🛡️ LOADS NORMALİZASYONU (KRİTİK DÜZELTME)
        raw_loads = input_data.get("loads", {})

        # Eğer loads bir liste olarak geldiyse (React'tan gelen durum), sözlüğe çevirerek kurtar
        if isinstance(raw_loads, list):
            # Liste elemanlarını index veya isimle sözlüğe map'le
            loads_to_process = {}
            for i, item in enumerate(raw_loads):
                # Her bir eleman string ise JSON parse etmeyi dene, değilse olduğu gibi al
                import json
                clean_item = item
                if isinstance(item, str):
                    try:
                        clean_item = json.loads(item)
                    except:
                        continue

                name = clean_item.get("name") if isinstance(clean_item, dict) else f"LC_{i}"
                loads_to_process[name] = clean_item
        else:
            loads_to_process = raw_loads

        # 3. ANALİZ DÖNGÜSÜ
        # Artık loads_to_process kesinlikle bir Dict[lc_name, lc_data]
        if not isinstance(loads_to_process, dict):
            print(f"CRITICAL ERROR: Loads could not be normalized. Type: {type(loads_to_process)}")
            return output

        for lc_name, lc_data in loads_to_process.items():
            # 🛡️ LC_DATA GÜVENLİK KONTROLÜ (AttributeError Önleyici)
            if not isinstance(lc_data, dict):
                print(f"WARNING: Skipping invalid loadcase data for '{lc_name}': {lc_data}")
                continue

            # LoadCase nesnesini oluştur (from_dict artık zırhlı)
            lc = LoadCase.from_dict(lc_data)

            # Yük bileşenlerini hesapla (Majör/Minör eksen projeksiyonu)
            q_maj, q_min = projector.get_components(lc)

            # --- FEM SOLVER PIPELINE ---
            # Majör Eksen Çözümü (XZ Düzlemi)
            maj_solver = MajorSolverXZ(spans, sect)
            res_maj = maj_solver.solve(q_maj, supports)

            # Minör Eksen Çözümü (YZ Düzlemi - SagRod & Sheeting etkili)
            min_solver = MinorSolverYZ(spans, sect)
            res_min = min_solver.solve(q_min, supports, sag_rod, sheeting)

            # --- VERİ PAKETLEME ---
            # Grafik çizimi için detaylı koordinatlar
            output["detailed"][lc.name] = {
                "major": res_maj,
                "minor": res_min,
                "meta": {"q_major_applied": q_maj, "q_minor_applied": q_min}
            }

            # Dashboard kartları için özet değerler
            output["summary"][lc.name] = {
                "M_max_major_kNm": float(np.max(np.abs(res_maj["M"]))),
                "M_max_minor_kNm": float(np.max(np.abs(res_min["M"]))),
                "d_max_major_m": float(np.max(np.abs(res_maj["w"]))),
                "d_max_minor_m": float(np.max(np.abs(res_min["w"]))),
            }

        return output
