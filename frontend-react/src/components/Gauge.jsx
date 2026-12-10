export default function Gauge({ probability, abstain }) {
  const C = 2 * Math.PI * 50;
  const p = probability;
  const col = abstain ? 'var(--warn)' : p >= 0.5 ? 'var(--ok)' : 'var(--no)';
  const label = abstain ? 'Abstained' : `${Math.round(100 * p)} percent`;
  const text = abstain ? '—' : `${Math.round(100 * p)}%`;
  const dasharray = abstain ? '4 8' : `${C * (p || 0)} ${C}`;

  return (
    <svg viewBox="0 0 120 120" className="gauge" role="img" aria-label={label}>
      <circle cx="60" cy="60" r="50" fill="none" stroke="var(--line)" strokeWidth="10" />
      <circle
        cx="60"
        cy="60"
        r="50"
        fill="none"
        stroke={col}
        strokeWidth="10"
        strokeLinecap="round"
        transform="rotate(-90 60 60)"
        strokeDasharray={dasharray}
      />
      <text x="60" y="68" textAnchor="middle">
        {text}
      </text>
    </svg>
  );
}
