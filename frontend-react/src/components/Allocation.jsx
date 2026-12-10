import { COLORS, LIMITS } from '../lib/constants';
import { inr, pct } from '../lib/format';

export default function Allocation({ weights, cash }) {
  const filtered = Object.entries(weights || {}).filter(([, w]) => w > 0.0005);
  const rows = [
    ...filtered,
    ['Cash', cash ?? 1 - filtered.reduce((s, [, w]) => s + w, 0)],
  ];

  return (
    <div>
      <div className="alloc">
        {rows.map(([c, w], i) => (
          <span
            key={c}
            title={`${c} ${pct(w, 1)}`}
            style={{
              width: `${100 * w}%`,
              background: c === 'Cash' ? 'var(--line)' : COLORS[i % COLORS.length],
            }}
          />
        ))}
      </div>
      <table>
        <tbody>
          {rows.map(([c, w], i) => (
            <tr key={c}>
              <td>
                <span
                  style={{
                    display: 'inline-block',
                    width: '9px',
                    height: '9px',
                    borderRadius: '2px',
                    marginRight: '8px',
                    background: c === 'Cash' ? 'var(--line)' : COLORS[i % COLORS.length],
                  }}
                />
                {c}
              </td>
              <td>{pct(w, 1)}</td>
              <td>{inr(LIMITS.capital * w)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
