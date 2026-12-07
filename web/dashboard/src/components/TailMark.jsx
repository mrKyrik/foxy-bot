import React from 'react';

/**
 * Kumiho kuyruk işareti — dokuz kuyruğun tek kökten açılan fırça yayları.
 * Dekor değil, marka: kenar çubuğu ve giriş ekranında aynı dil konuşur.
 */
const TAILS = [
  { d: 'M24 42 C10 34 4 22 5 8', w: 2.2, o: 0.45 },
  { d: 'M24 42 C15 32 10 18 12 4', w: 2.4, o: 0.6 },
  { d: 'M24 42 C19 30 17 15 19 3', w: 2.6, o: 0.8 },
  { d: 'M24 42 C22 28 22 13 24 2', w: 2.8, o: 1 },
  { d: 'M24 42 C26 28 26 13 29 3', w: 2.6, o: 0.8 },
  { d: 'M24 42 C29 30 31 15 34 4', w: 2.4, o: 0.6 },
  { d: 'M24 42 C34 32 38 18 38 8', w: 2.2, o: 0.45 },
  { d: 'M24 42 C14 38 7 30 4 20', w: 1.9, o: 0.35 },
  { d: 'M24 42 C34 38 41 30 44 20', w: 1.9, o: 0.35 },
];

const TailMark = ({ size = 40, className = '' }) => (
  <svg
    className={className}
    width={size}
    height={size}
    viewBox="0 0 48 48"
    fill="none"
    aria-hidden="true"
    focusable="false"
  >
    {TAILS.map((t, i) => (
      <path
        key={i}
        d={t.d}
        stroke="var(--color-cyan)"
        strokeWidth={t.w}
        strokeOpacity={t.o}
        strokeLinecap="round"
      />
    ))}
    <circle cx="24" cy="42" r="2.4" fill="var(--color-cyan)" />
  </svg>
);

export default TailMark;
