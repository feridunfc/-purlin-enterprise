import React, { useState } from 'react';
import { calculate } from './services/api';
import ReportGenerator from './components/ReportGenerator';

const initialFormData = {
  spans:[6.0],
  spacing:1.5,
  roof_angle:10,
  supports:['pinned','roller'],
  section:{
    name:'IPE 200',
    family:'IPE',
    h_mm:200,
    b_mm:100,
    t_mm:5.6,
    Iy_mm4:19430000,
    Iz_mm4:1420000,
    weight_kg_m:22.4,
    fy_mpa:355
  },
  loads:{ dead:0.3, snow:0.75, wind:0.5 },
  design_settings:{ code:'EC3', sag_rod:'none' }
};

export default function App(){
  const [formData,setFormData]=useState(initialFormData);
  const [result,setResult]=useState(null);
  const [loading,setLoading]=useState(false);
  const [error,setError]=useState(null);
  const [showReport,setShowReport]=useState(false);

  const run=async()=>{
    setLoading(true); setError(null);
    try{ setResult(await calculate(formData)); }
    catch(e){ setError(e.message); }
    finally{ setLoading(false); }
  };

  return (
    <div>
      <h1>Purlin Enterprise</h1>
      <button onClick={run} disabled={loading}>
        {loading?'Calculating...':'Calculate'}
      </button>
      {error && <pre>{error}</pre>}
      {result && <pre>{JSON.stringify(result,null,2)}</pre>}
      {result && <button onClick={()=>setShowReport(true)}>Generate Report</button>}
      {showReport && <ReportGenerator inputData={formData} resultData={result} onClose={()=>setShowReport(false)} />}
    </div>
  );
}
