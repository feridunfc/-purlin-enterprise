import os

# 1. SCHEMA FIX (API Kapısı)
f_schema = "/opt/purlin/backend/purlin_schemas.py"
with open(f_schema) as f: s = f.read()
if "L_cr_mm" not in s:
    s = s.replace("Mb_Rd_kNm: Optional[float] = None", 
                  "Mb_Rd_kNm: Optional[float] = None\n    L_cr_mm: Optional[float] = None")
    with open(f_schema, "w") as f: f.write(s)
    print("✅ Schemas updated (L_cr_mm added).")

# 2. ENGINE FIX (Hesap Motoru)
f_engine = "/opt/purlin/backend/structural_design_engine.py"
with open(f_engine) as f: e = f.read()
if '"L_cr": L_cr' not in e:
    # calculate_LTB_reduction dönüşüne L_cr ekle
    e = e.replace('"M_cr": M_cr', '"M_cr": M_cr,\n            "L_cr": L_cr')
    with open(f_engine, "w") as f: f.write(e)
    print("✅ Engine updated (Returning L_cr).")

# 3. DISPATCHER FIX (Veri Taşıyıcı)
f_disp = "/opt/purlin/backend/purlin_design_dispatcher.py"
with open(f_disp) as f: d = f.read()
if '"L_cr_mm"' not in d:
    # API cevabına eşle
    d = d.replace('"chi_LT": result.stability.get("chi_LT"),', 
                  '"chi_LT": result.stability.get("chi_LT"),\n                "L_cr_mm": result.stability.get("L_cr"),')
    with open(f_disp, "w") as f: f.write(d)
    print("✅ Dispatcher updated (Mapping L_cr).")

print("🚀 Backend patched successfully for v7.1 Standards.")
