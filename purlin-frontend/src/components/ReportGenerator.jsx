import React from 'react';

export default function ReportGenerator({inputData,resultData,onClose}){
  const blob = new Blob([JSON.stringify({inputData,resultData},null,2)],{type:'application/json'});
  const download=()=>{
    const a=document.createElement('a');
    a.href=URL.createObjectURL(blob);
    a.download='report.json';
    a.click();
  };
  return (
    <div>
      <h2>Report</h2>
      <button onClick={download}>Download JSON</button>
      <button onClick={onClose}>Close</button>
    </div>
  );
}
