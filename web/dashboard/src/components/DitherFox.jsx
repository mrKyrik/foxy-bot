import React from 'react';

/**
 * Dithered dokuz kuyruk — Hermes sitelerindeki iki tonlu noktalı
 * gravürlerin Kumiho karşılığı. Yüz yok: yalnızca tek kökten açılan
 * dokuz nokta-dizili kuyruk yayı (yüz kuyruklarla üst üste bindiği için kaldırıldı).
 * Tek baskın renk: koyu lime, açık tema üzerinde baskı gibi durur.
 */
const TAILS = [
  { d: 'M120 184 C64 150 30 104 22 44', o: 0.5 },
  { d: 'M120 184 C78 142 54 92 52 26', o: 0.65 },
  { d: 'M120 184 C92 136 80 82 84 14', o: 0.8 },
  { d: 'M120 184 C106 132 102 74 108 8', o: 0.95 },
  { d: 'M120 184 C120 130 120 70 120 4', o: 1 },
  { d: 'M120 184 C134 132 138 74 132 8', o: 0.95 },
  { d: 'M120 184 C148 136 160 82 156 14', o: 0.8 },
  { d: 'M120 184 C162 142 186 92 188 26', o: 0.65 },
  { d: 'M120 184 C176 150 210 104 218 44', o: 0.5 },
];

const DitherFox = ({ width = 240, className = '', style }) => (
  <svg
    className={className}
    style={style}
    width={width}
    height={Math.round(width * 0.83)}
    viewBox="0 0 240 200"
    fill="none"
    aria-hidden="true"
    focusable="false"
  >
    {/* Dokuz kuyruk — nokta dizili yaylar */}
    {TAILS.map((t, i) => (
      <path
        key={i}
        d={t.d}
        stroke="#65A30D"
        strokeWidth="8"
        strokeOpacity={t.o}
        strokeLinecap="round"
        strokeDasharray="0.1 8.5"
      />
    ))}
    {/* Kuyrukların bağlandığı kök noktası */}
    <circle cx="120" cy="184" r="5" fill="#65A30D" />
    {/* Zemin çizgisi */}
    <path d="M28 192 H212" stroke="#111508" strokeWidth="3" strokeLinecap="round" strokeDasharray="0.1 7" strokeOpacity="0.45" />
  </svg>
);

export default DitherFox;
