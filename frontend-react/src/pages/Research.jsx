import { useEffect, useRef, useState } from 'react';
import Allocation from '../components/Allocation';
import Chips from '../components/Chips';
import Gauge from '../components/Gauge';
import Sparkline from '../components/Sparkline';
import Stepper from '../components/Stepper';
import { fetchCompanies, runDesk } from '../lib/api';
import { dedupe, pct } from '../lib/format';

const DEFAULT_QUESTION = 'Could this quarter’s revenue growth continue?';

const SUGGESTIONS = [
  'Could this quarter’s revenue growth continue?',
  'What changed in borrowing costs?',
  'Is the margin improvement repeatable?',
];

export default function Research() {
  const [companies, setCompanies] = useState([]);
  const [company, setCompany] = useState('');
  const [question, setQuestion] = useState(DEFAULT_QUESTION);
  const [loading, setLoading] = useState(false);
  const [stepStatus, setStepStatus] = useState('hidden');
  const [stepRunId, setStepRunId] = useState(0);
  const [status, setStatus] = useState({ text: '', err: false });
  const [result, setResult] = useState(null);
  const passageRefs = useRef({});

  useEffect(() => {
    document.title = 'ANCHOR · Research';
  }, []);

  useEffect(() => {
    let active = true;
    fetchCompanies()
      .then((xs) => {
        if (!active) return;
        setCompanies(xs);
        if (xs.length > 0) {
          setCompany(xs[0]);
        }
      })
      .catch(() => {
        if (!active) return;
        setStatus((prev) => ({
          ...prev,
          text: 'Could not load companies — check price and evidence files.',
        }));
      });
    return () => {
      active = false;
    };
  }, []);

  async function run(questionOverride) {
    const q = questionOverride ?? question;
    setLoading(true);
    setStatus((prev) => ({ ...prev, text: '' }));
    setStepRunId((n) => n + 1);
    setStepStatus('running');
    try {
      const d = await runDesk({ company, question: q });
      setStepStatus('done');
      setResult(d);
      window.history.replaceState(window.history.state, '', '#run=' + d.id);
    } catch (e) {
      setStepStatus('error');
      setStatus({ text: e.message, err: true });
    } finally {
      setLoading(false);
    }
  }

  function jump(id) {
    const p = passageRefs.current[id] || document.getElementById('p-' + id);
    if (p) {
      p.scrollIntoView({ behavior: 'smooth', block: 'center' });
      p.classList.remove('hl');
      void p.offsetWidth;
      p.classList.add('hl');
    }
  }

  function renderCite(id, key) {
    if (!id) return null;
    return (
      <button key={key} type="button" className="cite" onClick={() => jump(id)}>
        {`[${id}]`}
      </button>
    );
  }

  const d = result;
  const f = d?.forecasts?.[d.company] || {};
  const card = d?.forecast_cards?.[d.company] || {};
  const abst = !!(card.abstain || d?.abstain);
  const decisions = d
    ? Object.fromEntries((d.judge?.decisions || []).map((x) => [x.claim_id, x]))
    : {};
  const sev = d?.judge?.red_team?.severity || 'low';
  const rp = d?.replay || {};

  return (
    <main>
      <h1>Ask the desk. Keep only what the sources prove.</h1>
      <p className="lede">
        Four agents argue over signed evidence. A rule-based judge drops any claim it can't trace
        to a passage, and the forecast abstains when the evidence is thin.
      </p>

      <section className="card">
        <div className="ask">
          <select
            id="company"
            aria-label="Company"
            value={company}
            onChange={(e) => setCompany(e.target.value)}
          >
            {companies.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <input
            id="question"
            maxLength={600}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') run();
            }}
            aria-label="Research question"
          />
          <button id="run" disabled={loading} onClick={() => run()}>
            Run research
          </button>
        </div>

        <Chips
          id="suggest"
          items={SUGGESTIONS}
          onSelect={(q) => {
            setQuestion(q);
            run(q);
          }}
        />

        <div id="stepbox">
          <Stepper status={stepStatus} runId={stepRunId} />
        </div>
        <p id="status" className={status.err ? 'err' : 'mute'} role="status">
          {status.text}
        </p>
      </section>

      <div id="results">
        {!d ? (
          <div className="empty">
            Pick a company and ask a question. Every claim in the answer will link to the passage
            behind it.
          </div>
        ) : (
          <>
            <section className="card">
              <div className="verdict">
                <Gauge probability={f.probability} abstain={abst} />
                <div>
                  <h2>
                    {abst
                      ? 'Too uncertain to call'
                      : `${pct(f.probability)} chance ${d.company} beats the Nifty 50 over ${
                          f.horizon_sessions || 20
                        } sessions`}
                  </h2>
                  <p style={{ margin: '0 0 8px' }}>
                    {abst
                      ? card.abstain_reason ||
                        (d.abstain_reasons || []).join('; ') ||
                        'Evidence is thin or conflicting.'
                      : dedupe(d.judge?.argument)}
                  </p>
                  <div className="chips" style={{ margin: 0 }}>
                    <span className="tag">
                      {`Conformal set: ${(card.set || []).join(' / ') || '—'}`}
                    </span>
                    <span
                      className={`tag ${
                        d.claims_ledger?.verdict_status === 'ADMIT' ? 'ok' : ''
                      }`}
                    >
                      {`Gate: ${d.verdict}`}
                    </span>
                    <span className={`tag ${sev === 'high' ? 'no' : 'ok'}`}>
                      {`Red Team: ${sev}`}
                    </span>
                    <span className="tag">
                      {`${d.judge?.retained_count ?? 0} claims retained`}
                    </span>
                  </div>
                  <small>
                    {`As of ${card.as_of || d.cutoff} · ${d.engine} · ${
                      d.elapsed_seconds
                    }s · snapshot `}
                    <span className="mono">{(card.snapshot_hash || '').slice(0, 12)}</span>
                  </small>
                </div>
              </div>
            </section>

            <section className="card">
              <h2>The debate</h2>
              <div className="agents">
                {(d.opening || []).map((o, idx) => {
                  const dec = decisions[o.claim_id];
                  return (
                    <div className="agent" key={o.claim_id || idx}>
                      <b>
                        {o.role}
                        {dec ? (
                          <span
                            className={`tag ${dec.decision === 'retained' ? 'ok' : 'no'}`}
                          >
                            {dec.decision}
                          </span>
                        ) : null}
                      </b>
                      <div>
                        {o.argument} {renderCite(o.id)}
                      </div>
                      {dec?.reason ? (
                        <small>
                          {`${dec.reviewer}: ${dec.reason.replace(
                            /^Review of [^:]+:\s*/,
                            ''
                          )}`}
                        </small>
                      ) : null}
                    </div>
                  );
                })}
              </div>

              <details>
                <summary>
                  {`Cross-examination (${(d.reviews || []).length}) · rebuttals (${
                    (d.rebuttals || []).length
                  })`}
                </summary>
                {(d.reviews || []).map((r, idx) => (
                  <p key={idx}>
                    <strong>{`${r.role} → ${r.target_claim_id || ''}`}</strong>{' '}
                    <span className="tag">{(r.verdict || '').replaceAll('_', ' ')}</span>{' '}
                    {r.argument} {renderCite(r.id)}
                  </p>
                ))}
                {(d.rebuttals || []).length ? (
                  d.rebuttals.map((r, idx) => (
                    <p key={idx}>
                      <strong>{`${r.role} rebuts `}</strong>
                      {r.argument}
                    </p>
                  ))
                ) : (
                  <p className="mute">No claim was challenged, so no rebuttal round ran.</p>
                )}
              </details>

              <details>
                <summary>Retrieval trace</summary>
                {(d.judge?.retrieval_trace || []).map((t, idx) => (
                  <p className="mute" key={idx}>
                    {`${t.role} · ${t.stage} → `}
                    {t.hits.length
                      ? t.hits.map((hid, hIdx) => renderCite(hid, `${hid}-${hIdx}`))
                      : 'no relevant passage'}
                  </p>
                ))}
              </details>
            </section>

            <div className="grid">
              <section className="card">
                <h2>Source passages</h2>
                {(d.evidence || []).map((e) => (
                  <div
                    className="passage"
                    id={`p-${e.id}`}
                    key={e.id}
                    ref={(el) => {
                      if (el) passageRefs.current[e.id] = el;
                      else delete passageRefs.current[e.id];
                    }}
                  >
                    <div>{e.text}</div>
                    <small>
                      <span className="mono">{e.id}</span>
                      {` · ${e.date} · ${
                        e.trust_basis || (e.trusted ? 'trusted' : 'untrusted')
                      }`}
                    </small>
                  </div>
                ))}
              </section>

              <section className="card">
                <h2>Paper portfolio</h2>
                <Allocation weights={d.weights} cash={d.cash} />
                {d.agent_signal?.reasons?.length ||
                d.decision_trace?.shock_multiplier < 1 ? (
                  <p className="tag warn">
                    {`Equity overlay ×${d.decision_trace?.shock_multiplier ?? 1} — ${
                      d.agent_signal?.reasons?.join('; ') || 'verified policy shock'
                    }`}
                  </p>
                ) : null}
                <h3>Historical replay</h3>
                <Sparkline values={rp.equity_curve} />
                <div className="kv">
                  {[
                    ['Return', pct(rp.total_return, 1)],
                    ['Max drawdown', pct(rp.max_drawdown, 1)],
                    ['Sharpe', rp.sharpe?.toFixed(2) ?? '—'],
                    ['10% equity shock', pct(d.stress_loss_if_equities_drop_10pct, 1)],
                    ['Rate stress', pct(d.rate_stress, 1)],
                    ['Test Brier', f.test_brier?.toFixed(4) ?? '—'],
                  ].map(([k, v]) => (
                    <div key={k}>
                      {k}
                      <strong>{v}</strong>
                    </div>
                  ))}
                </div>
                <details>
                  <summary>Why these sizes</summary>
                  {Object.entries(d.explanations || {}).map(([c, r]) => (
                    <p key={c}>
                      <strong>{`${c} `}</strong>
                      {r}
                    </p>
                  ))}
                </details>
              </section>
            </div>

            <section className="card">
              <h2>Audit trail</h2>
              <p className="mono" style={{ wordBreak: 'break-all', whiteSpace: 'pre-wrap' }}>
                {`run ${d.id}\nhash ${d.audit_hash}\nprev ${d.prev_hash}`}
              </p>
              <a href={`/runs/${d.id}`} download={`${d.id}.json`}>
                Download the full run as JSON
              </a>
            </section>
          </>
        )}
      </div>

      <p className="mute">
        Educational simulation only. Not investment advice. All positions are virtual paper trades.
      </p>
    </main>
  );
}
