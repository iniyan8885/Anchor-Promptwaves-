export default function Sparkline({ values }) {
  if (!values || values.length < 2) {
    return <span />;
  }
  const W = 400;
  const H = 70;
  const mn = Math.min(...values);
  const sp = Math.max(...values) - mn || 1;
  const pts = values
    .map(
      (v, i) =>
        `${((i * W) / (values.length - 1)).toFixed(1)},${(H - 4 - ((v - mn) * (H - 8)) / sp).toFixed(1)}`
    )
    .join(' ');

  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: '70px' }}>
      <polyline points={pts} fill="none" stroke="var(--sea)" strokeWidth="2" />
    </svg>
  );
}
