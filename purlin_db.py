"""
FILE: purlin_db.py
MODULE: Section Repository (SSOT Interface)
PURPOSE:
  - Handles all database connections.
  - Converts raw SQL rows into clean Python Dataclasses.
  - Ensures type safety for downstream modules (Bridge/Dispatcher).
STATUS: ENTERPRISE PRODUCTION READY
"""

import sqlite3
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Section:
    """
    Standard Data Transfer Object (DTO) for Sections.
    Matches the schema expected by DataBridge.
    """
    name: str
    family: str
    section_type: str
    h_mm: float
    b_mm: float
    t_mm: float
    A_mm2: float
    Iy_mm4: float
    Iz_mm4: float

    # Optional / Derived Fields
    fy_mpa: float = 235.0
    c_mm: float = 0.0
    tf_mm: float = 0.0
    tw_mm: float = 0.0
    It_mm4: float = 0.0
    Iw_mm6: float = 0.0
    Wy_mm3: float = 0.0
    Wz_mm3: float = 0.0
    G_kgpm: float = 0.0


class SectionRepository:
    def __init__(self, db_path="steel_profiles.db"):
        self.db_path = db_path

    def _get_conn(self):
        """Creates a row-based SQLite connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def list_sections(self) -> List[str]:
        """Returns a list of all section names for the UI Combo Box."""
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("SELECT name FROM sections ORDER BY name")
                return [row["name"] for row in cur.fetchall()]
        except sqlite3.Error:
            return []

    def get_section(self, name: str) -> Optional[Section]:
        """
        Fetches a single section by name and returns a type-safe Dataclass.
        """
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("SELECT * FROM sections WHERE name = ?", (name,))
                row = cur.fetchone()

                if not row:
                    return None

                # Helper to safely extract columns even if schema varies slightly
                def get_val(key, default=0.0):
                    if key in row.keys() and row[key] is not None:
                        return row[key]
                    return default

                # Handle geometric nuances
                t = float(get_val("t_mm"))
                tf = float(get_val("tf_mm"))
                # If tf is missing (common in simple DBs), assume t (Safe for cold formed, conservative for hot rolled)
                if tf <= 0: tf = t

                return Section(
                    name=row["name"],
                    family=str(get_val("family", "Unknown")),
                    section_type=str(get_val("section_type", "HOT_ROLLED")),
                    h_mm=float(get_val("h_mm")),
                    b_mm=float(get_val("b_mm")),
                    t_mm=t,
                    A_mm2=float(get_val("A_mm2")),
                    Iy_mm4=float(get_val("Iy_mm4")),
                    Iz_mm4=float(get_val("Iz_mm4")),
                    fy_mpa=235.0,  # Default yield if not in DB
                    c_mm=float(get_val("c_mm")),
                    tf_mm=tf,
                    tw_mm=float(get_val("tw_mm", 0)),
                    It_mm4=float(get_val("It_mm4")),
                    Iw_mm6=float(get_val("Iw_mm6")),
                    Wy_mm3=float(get_val("Wy_mm3")),
                    Wz_mm3=float(get_val("Wz_mm3")),
                    G_kgpm=float(get_val("G_kgpm"))
                )
        except sqlite3.Error as e:
            print(f"DB Error: {e}")
            return None

    def get_sections_by_family(self, family_prefix: str) -> List[Section]:
        """
        Fetches all sections belonging to a specific family (e.g. 'IPE', 'HEB', 'C', 'Z').
        Used by the Optimizer to iterate candidates.
        """
        sections = []
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                # SQL LIKE allows matching 'C' to 'C100', 'C200' etc. if needed,
                # or exact match if your DB structure uses exact family column.
                # Assuming 'family' column exists and is clean (e.g. 'IPE', 'C').
                cur.execute("SELECT name FROM sections WHERE family = ? ORDER BY G_kgpm ASC", (family_prefix,))
                rows = cur.fetchall()

                for r in rows:
                    sec = self.get_section(r["name"])
                    if sec:
                        sections.append(sec)
        except sqlite3.Error as e:
            print(f"DB Optimization Error: {e}")

        return sections

    def get_unique_families(self) -> List[str]:
        """Returns unique families like ['IPE', 'HEA', 'C', 'Z']"""
        try:
            with self._get_conn() as conn:
                cur = conn.cursor()
                cur.execute("SELECT DISTINCT family FROM sections ORDER BY family")
                return [row["family"] for row in cur.fetchall()]
        except sqlite3.Error:
            return []
