export const pct = (v, d = 0) => (v == null ? '—' : (100 * v).toFixed(d) + '%');

export const inr = (v) => '₹' + Math.round(v).toLocaleString('en-IN');

export const dedupe = (t) => [...new Set((t || '').split(/(?<=\.)\s+/))].join(' ');
