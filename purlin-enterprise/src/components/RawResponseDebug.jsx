/**
 * RawResponseDebug
 *
 * DEV-ONLY component — renders raw backend JSON alongside normalized output.
 * Drop into App.jsx below <Charts /> during debugging, remove for production.
 *
 * Usage in App.jsx:
 *   import RawResponseDebug from './components/RawResponseDebug';
 *   ...
 *   {import.meta.env.DEV && analysisData && (
 *     <RawResponseDebug data={analysisData} />
 *   )}
 */

import React, { useState } from 'react';

export default function RawResponseDebug({ data }) {
  const [open, setOpen] = useState(false);
  const [tab, setTab]   = useState('normalized');

  if (!import.meta.env.DEV) return null;

  const normalized = { summary: data?.summary, detailed: data?.detailed };
  const raw        = data?._raw;

  const json = tab === 'normalized'
    ? JSON.stringify(normalized, null, 2)
    : JSON.stringify(raw, null, 2);

  return (
    <div style={{
      border: '1px dashed rgba(245,158,11,0.4)',
      borderRadius: 8,
      background: 'rgba(245,158,11,0.04)',
      overflow: 'hidden',
    }}>
      {/* Toggle header */}
      <button
        onClick={() => setOpen(o => !o)}
        style={{
          width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          padding: '10px 16px', background: 'none', border: 'none',
          color: 'rgba(245,158,11,0.8)', fontFamily: 'var(--mono)', fontSize: 11,
          cursor: 'pointer', letterSpacing: '0.5px',
        }}
      >
        <span>⚠ DEV — Raw Response Inspector</span>
        <span>{open ? '▲ collapse' : '▼ expand'}</span>
      </button>

      {open && (
        <div style={{ padding: '0 16px 16px' }}>
          {/* Tabs */}
          <div style={{ display: 'flex', gap: 4, marginBottom: 10 }}>
            {['normalized', 'raw'].map(t => (
              <button key={t} onClick={() => setTab(t)} style={{
                padding: '4px 12px', borderRadius: 4, border: 'none', cursor: 'pointer',
                fontFamily: 'var(--mono)', fontSize: 11,
                background: tab === t ? 'rgba(245,158,11,0.7)' : 'rgba(255,255,255,0.07)',
                color: tab === t ? '#000' : 'rgba(255,255,255,0.5)',
              }}>{t}</button>
            ))}
            {/* Quick-check badges */}
            <div style={{ marginLeft: 'auto', display: 'flex', gap: 6, alignItems: 'center' }}>
              {data?.summary && Object.entries(data.summary).map(([k, v]) => {
                const color = v?.status === 'FAIL' ? '#ef4444' : v?.status === 'WARNING' ? '#f59e0b' : '#22c55e';
                return (
                  <span key={k} style={{
                    padding: '2px 8px', borderRadius: 10, fontSize: 10,
                    background: color + '22', color, border: `1px solid ${color}44`,
                    fontFamily: 'var(--mono)',
                  }}>
                    {k.split('_')[0]} · {v?.status}
                  </span>
                );
              })}
            </div>
          </div>

          {/* Schema path info */}
          {tab === 'raw' && raw && (
            <div style={{
              fontSize: 10, fontFamily: 'var(--mono)', color: 'rgba(245,158,11,0.6)',
              marginBottom: 8, padding: '6px 10px',
              background: 'rgba(0,0,0,0.2)', borderRadius: 4,
            }}>
              {raw.summary
                ? <>summary keys: [{Object.keys(raw.summary).join(', ')}]
                    {raw.detailed && <> · detailed keys: [{Object.keys(raw.detailed).join(', ')}]</>}
                  </>
                : 'No summary key found in raw response'
              }
            </div>
          )}

          <pre style={{
            background: '#070d18', color: 'rgba(165,243,252,0.75)',
            padding: 14, borderRadius: 6, fontSize: 10.5,
            fontFamily: 'var(--mono)', lineHeight: 1.6,
            maxHeight: 360, overflowY: 'auto',
            scrollbarWidth: 'thin',
          }}>
            {json}
          </pre>
        </div>
      )}
    </div>
  );
}
