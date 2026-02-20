import axios from 'axios';

// 🔴 KESİN ÇÖZÜM: Adresi elle yazdık (Hardcode).
// Artık .env okumama ihtimali yok.
const API_URL = 'http://13.63.29.197:8001';

const API_CLIENT = axios.create({
  baseURL: API_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const formatCalculateRequest = (formData) => {
  const spacing = Number(formData.spacing ?? 1.5);

  const payload = {
    geometry: {
      spans: Array.isArray(formData.spans)
        ? formData.spans.map(Number)
        : [Number(formData.spans || 6.0)],
      spacing,
      roof_angle: Number(formData.roof_angle ?? 0),
      supports: Array.isArray(formData.supports)
        ? formData.supports
        : ['pinned', 'roller'],
    },
    section: {
      name: formData.section.name,
      family: formData.section.family,
      h_mm: Number(formData.section.h_mm),
      b_mm: Number(formData.section.b_mm),
      t_mm: Number(formData.section.t_mm),
      Iy_mm4: Number(formData.section.Iy_mm4),
      Iz_mm4: Number(formData.section.Iz_mm4),
      weight_kg_m: Number(formData.section.weight_kg_m),
      fy_mpa: Number(formData.section.fy_mpa ?? 275),
    },
    loads: [],
    design_settings: {
      code: formData.design_settings?.code || 'EC3',
      sag_rod: formData.design_settings?.sag_rod || 'none',
    },
  };

  // Yük Dönüşümleri
  if (formData.loads?.dead > 0)
    payload.loads.push({ type: 'dead', value: Number(formData.loads.dead) * spacing });
  if (formData.loads?.snow > 0)
    payload.loads.push({ type: 'snow', value: Number(formData.loads.snow) * spacing });
  if (formData.loads?.wind > 0)
    payload.loads.push({ type: 'wind', value: Number(formData.loads.wind) * spacing });

  // Güvenlik
  if (payload.loads.length === 0)
    payload.loads.push({ type: 'dead', value: 0.01 });

  return payload;
};

export const calculate = async (formData) => {
  const payload = formatCalculateRequest(formData);
  // BURASI KRİTİK: baseURL zaten dolu, buraya sadece '/calculate' ekliyoruz.
  const response = await API_CLIENT.post('/calculate', payload);
  return response.data;
};

export default API_CLIENT;