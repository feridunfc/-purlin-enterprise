# Purlin Enterprise — Test Notes

## Start backend
```bash
cd backend
pip install -r requirements.txt   # first time only
uvicorn purlin_api_v5:app --host 0.0.0.0 --port 8001 --reload
```

## a) Test /profiles
```bash
curl http://localhost:8001/profiles | python3 -m json.tool | head -40
# → array of section objects with family, h_mm, G_kgpm, etc.
```

## b) Test /calculate
```bash
curl -X POST http://localhost:8001/calculate \
  -H "Content-Type: application/json" \
  -d '{
    "geometry": {"spans":[6.0],"spacing":1.5,"roof_angle":10,"supports":["pinned","roller"]},
    "section":  {"name":"IPE 200","family":"IPE","h_mm":200,"b_mm":100,"t_mm":5.6,
                 "Iy_mm4":19430000,"Iz_mm4":1420000,"weight_kg_m":22.4,"fy_mpa":235},
    "loads":    [{"name":"ULS_01","type":"dead","value":0.9,
                  "q_gravity_kn_m":0.9,"q_wind_kn_m":0.0}],
    "design_settings": {"code":"EC3","sag_rod":"1_row"}
  }' | python3 -m json.tool
# → { summary: {ULS_01:{M_max_major_kNm,...}}, detailed:{...}, design:{uls,sls} }
```

## c) Test /generate-report
```bash
curl -X POST http://localhost:8001/generate-report \
  -H "Content-Type: application/json" \
  -d '{
    "type": "html",
    "data": {
      "input":    <paste /calculate request payload>,
      "analysis": <paste /calculate response>
    }
  }' -o report.html && open report.html
```
Or use the "Generate Report" button in the UI — it posts automatically.

## Frontend
```bash
cd purlin-enterprise
echo "VITE_API_URL=http://localhost:8001" > .env
npm install --legacy-peer-deps
npm run dev
# → http://localhost:5173
```

## What's new in the UI
1. Result cards show **Major (My)** + **Minor (Mz)** values
2. Chart has **Major/Minor axis toggle** top-left
3. After analysis: **Export input.json**, **Export output.json**, **Generate Report** buttons
4. Report opens in new tab — dark section drawing + dual moment diagrams + ULS/SLS tables + JSON appendix
