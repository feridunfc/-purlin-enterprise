import os
import sys

TARGET_FILE = "/opt/purlin/backend/purlin_design_dispatcher.py"

print(f"🔧 Fixing {TARGET_FILE}...")

with open(TARGET_FILE, "r") as f:
    lines = f.readlines()

new_lines = []
fixed = False

for line in lines:
    # 1. _map_uls fonksiyonuna L_cr parametresi ekle
    if "def _map_uls(" in line and "L_cr: float = 0.0" not in line:
        line = line.replace("M_Ed: float", "M_Ed: float,\n        L_cr: float = 0.0")
        print("✅ Added L_cr parameter to _map_uls")

    # 2. run_design içinde _map_uls çağrısını güncelle
    if "uls = self._map_uls(result, governing_case, max_M)" in line:
        line = line.replace("uls = self._map_uls(result, governing_case, max_M)", 
                            "l_cr_val = design_input.geometry.get('L_cr', 0.0)\n        uls = self._map_uls(result, governing_case, max_M, L_cr=l_cr_val)")
        print("✅ Updated _map_uls call in run_design")

    # 3. L_cr değerini sözlüğe ekle (Eğer result.stability'de yoksa parametreden al)
    if '"chi_LT": result.stability.get("chi_LT"),' in line:
        new_lines.append(line)
        # Hemen altına L_cr_mm ekle (Öncelik: Engine sonucu -> Yoksa parametre)
        new_lines.append('                "L_cr_mm": result.stability.get("L_cr") if result.stability.get("L_cr") else L_cr,\n')
        fixed = True
        continue
    
    # Eğer eski hatalı L_cr_mm satırı varsa sil (Temizle)
    if '"L_cr_mm": result.stability.get("L_cr"),' in line:
        continue 

    new_lines.append(line)

with open(TARGET_FILE, "w") as f:
    f.writelines(new_lines)

if fixed:
    print("🚀 SUCCESS: L_cr fallback logic injected.")
else:
    print("⚠️  WARNING: Could not inject L_cr logic. Check file structure.")
