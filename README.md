# ANCHOR · Signal Desk

Evidence-gated research desk: a FastAPI service that runs a Bull/Bear/Macro/Quant debate
over admitted evidence. Claims are cross-reviewed, challenged claims get one rebuttal, a rule-based
Judge retains only source-checked claims, a Red Team pass runs, conformal forecasts abstain when
uncertain, and a constrained paper portfolio is adjusted by a bounded agent signal.
Educational simulation only. Not investment advice.

## Synthetic MVP quick start
From the extracted folder on Windows:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
    .\.venv\Scripts\python.exe synthetic_mvp.py

Open http://127.0.0.1:8000. The launcher generates a reproducible, deliberately trending fictional market, signs its fictional passages with a local rehearsal key, and imports the frozen cutoff into a separate STATE_DIR snapshot. The key is generated locally; it denotes team provenance only. The original demo below retains its noisy cash-only scenario. Both paths use the same forecast and portfolio limits. Synthetic results demonstrate decision paths and cannot establish real-world calibration or returns.

For hosting, deploy the Dockerfile, mount persistent storage at /var/lib/anchor and configure PORT. Set LLM_API_KEY, LLM_MODEL and LLM_URL on the host for a hosted debate; otherwise the UI identifies the local engine. No secrets are required to run the local scenarios. Check the service URL from a separate device before submitting.

## Run

```bash
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LLM_API_KEY = '...'            # optional; without it the local extractive engine runs
$env:LLM_MODEL   = 'openai/gpt-oss-20b'
.\.venv\Scripts\python.exe -m uvicorn app:app --reload
```

Environment variables:

- `MARKET_MODE`: selects the input folder. `demo` (default, fictional fixture), `development`
  (`dev_data/`, yfinance history) or `judging` (immutable snapshot named by `data/active.txt`).
  Limits are locked in judging mode.
- `ORGANISER_KEY`: required in `judging` mode. Trusted passages must carry an organiser HMAC signature made with this key. `provenance.py` signs a document file. Without the key, judging mode refuses to run.
- `STATE_DIR`: where the run ledger `runs.sqlite` is written. Default `./state`. Inputs are never
  written, so point this at a mounted disk in deployment.
- `LLM_API_KEY`, `LLM_MODEL`, `LLM_URL`: optional OpenAI-compatible provider.
- `RUN_LIMIT_PER_MIN` (default 12), `TRUST_PROXY=1` (rate-limit on X-Forwarded-For behind a proxy).

## Tests

```bash
python -m pytest -q test_redteam.py test_checks.py test_debate.py test_contracts.py test_provenance.py
python test_claim.py && python test_graph.py && python test_integrity.py
python smoke.py && python verify.py && python audit_regression.py
python audit_poison.py    # poisoned-evidence audit: false accepts and false rejects must be 0
```

- `test_checks.py`: direction, period, grounding and structured-field checks; type-balanced retrieval; determinism; token summary.
- `test_provenance.py`: organiser signatures decide trust in judging mode; the importer refuses unsigned trusted passages.
- `test_debate.py`: the rebuttal round runs only on disagreement; one decision per claim; a revision must pass the same checks. Uses a mock provider.
- `test_contracts.py`: UI defaults equal `Limits()`; docs state the same limits; the ledger is written to `STATE_DIR` and inputs stay unchanged; `/compare` treats abstention as missing, not 0; the agent signal is bounded.
- `test_claim.py`, `test_graph.py`, `test_integrity.py`, `smoke.py`, `verify.py`, `audit_regression.py`: end-to-end and regression checks.

All tests run offline with no provider key.

## Architecture

- **Source trust** (`provenance.py`): in judging mode a passage is trusted only with a valid signature over every field except the signature and `trust_basis`, so changing `event`, `shock_only`, `type`, `scenario` or `origin` invalidates it. Demo and development fixtures keep their labels, and every document records its `trust_basis`.
- **Snapshot integrity** (`app.py`, `provenance.snapshot_revision`): in judging mode the active snapshot's revision is recomputed from `prices.csv` and `documents.json` on every load. A folder whose files no longer match its name returns HTTP 503 instead of being served.
- **Who signed the synthetic service**: the Docker and `synthetic_mvp.py` judging service signs its fixtures with a rehearsal key generated on the host at first start. That key is not an organiser key and gives the service no organiser trust. Run bodies and `/profile` report this as `trust_issuer`. The fixtures prove the mechanism works, not that the data came from the organiser.
- **Evidence gate** (`evidence.py`): injection filter, authenticated policy-event match, and token-overlap clustering to count independent sources. A corroborating passage must carry the same figures. Exact duplicates of one report count once. Outcomes are ADMIT / QUARANTINE / REJECT. `audit_poison.py` runs labelled poisoning cases through the gate.
- **Retrieval** (`retrieval.py`): TF-IDF. At most two passages per document type are selected first, then the
  remaining slots are filled by score. Type comes from an explicit `type` field, otherwise from the passage ID
  (`filing`, `transcript`, `news`).
- **Debate** (`debate.py`), LangGraph:
  1. Four role openings (Bull, Bear, Macro, Quant), each citing one passage.
  2. Four cross-reviews. Each role reviews the previous role's claim.
  3. A gate. If a review is `contradicted`, or `insufficient` for an attributable claim, that role gets
     one rebuttal. Otherwise the run goes straight to the Judge.
  4. Rebuttals (only for challenged roles). The challenged role revises its claim once. Local mode has no
     generator, so no revision is made.
  5. Agents return structured fields (`metric`, `direction`, `period`, `value`). The Judge compares those fields first and falls back to regex only when they are absent.
  6. The Judge is rule-based and returns exactly one decision per claim. A claim is retained only if it
     passes: a quoted span present in its source, the numeric audit, the number/entity check, a grounding check
     (content overlap with the quote), direction (only when the quote names one direction) and period (must be
     in the quote itself, with `FY 24` / `FY24` / `FY2024` treated alike).
  7. A deterministic Red Team.
  Hosted mode makes 8 model calls without disagreement and at most 12 with it. Each run records provider token usage (`token_usage`: calls, prompt and completion tokens, calls by stage).
- **Events** (`persist_events`, `GET /events`): admitted events are written to an audit table in the ledger. A run's event features come only from its own admitted events, so earlier runs never change its output. Injected synthetic policy events are stored as unverified.
- **Forecast** (`app.py`, `conformal.py`): per-company logistic model against a prior,
  pooled calibration scores, conformal prediction sets. Singleton set → forecast; otherwise abstain.
- **Agent signal** (`signals.py`): the typed interface between research and portfolio. It is built from the
  Judge's retained-claim count and the Red Team severity. Its scale is bounded to 0.5–1.0, applied only to
  the researched company's weight after the optimiser, so caps still hold and freed weight becomes cash.
  Forecast probabilities are never changed.
- **Portfolio** (`portfolio.py`): covariance optimisation under company, sector and cash caps,
  with a solver fallback to cash. Caps are clamped server-side (10% / 25% / 20% defaults).
- **Ledger**: every run is stored in `STATE_DIR/runs.sqlite` with a SHA-256 hash chain covering the full
  run body, including the agent signal and assumptions. `GET /runs/verify/chain` recomputes it and reports
  the first break.
- **Compare** (`GET /compare/{a}/{b}` and the Compare panel): two runs for the same company. Abstention is
  reported as missing, not as 0. Shows probability change, agent exposure change, and admitted evidence added
  and removed.

## Changes in this revision

- Source trust comes from organiser signatures in judging mode (BUILD step 36). Unsigned trusted labels are ignored, unsigned changes to any field invalidate a signature, the importer refuses unsigned trusted passages, and a modified snapshot is refused on load.
- Admitted events are persisted and exposed through `GET /events`, with per-run event features (BUILD step 37).
- The gate requires corroborating passages to carry the same figures, so a doctored number is quarantined. The original gate admitted a doctored figure inside a long sentence. Exact duplicates count once. A labelled poisoning audit reports false accepts and rejects (BUILD step 38).
- Provider token usage is recorded per run (BUILD step 43).
- Agents return structured claim fields. The Judge checks direction, period and value from those fields.
- Rebuttals are conditional and have their own state key. Previously every run made 12 model calls, and
  the Judge saw duplicate reviews. The UI shows reviews and rebuttals once each.
- The grounding check is back in the Judge. `test_claim.py` fails without it.
- Direction is only compared when the quote names exactly one direction. A quote that says both "rose" and
  "fell" no longer decides the claim's direction.
- Periods are normalised (`FY 24`, `FY24`, `FY2024`). The period must appear in the quote, not elsewhere in the source.
- Retrieval keeps type balance in the final selection. Previously the final sort-and-slice could evict the
  balanced picks, so a filing could be dropped in favour of higher-scoring news.
- `STATE_DIR` separates the ledger from inputs. Judging inputs are never written.
- `AgentSignal` replaces the unused `portfolio_signal` dict.
- `/compare` treats an abstained run as missing, not 0, and has a UI panel and tests.
- `research.replay` removed. It was unused and computed Sharpe without the risk-free rate.
- Risk-limit defaults are 10% / 25% / 20% in code, UI and docs. A test enforces this.
- New tests: `test_checks.py`, `test_debate.py`, `test_contracts.py`.

## Known limitations

- **The demo abstains everywhere.** With about 9 validation windows the conformal sets are
  never singletons, so the portfolio is 100% cash. This is the intended safe default. Do not
  lower alpha or thresholds to force forecasts; that would produce false confidence.
- **Event features are recorded but do not feed the forecast.** Verified events change equity exposure only, through the bounded shock rule. They are not model inputs.
- **Event shocks change equity exposure, not the probability.** `apply_bounded_delta` is
  inert for events dated on or before the feature cutoff, and the gate blocks events dated
  after it. Model "new information" by comparing announcement time to the feature cutoff.
- The backtest replays the baseline allocation, not the full live gate, and transaction costs
  are reported but not deducted. Sharpe uses a fixed daily risk-free rate of 2 bps (`portfolio.RISK_FREE_DAILY`), reported under `assumptions`.
- Independence is a token-overlap proxy. The `origin` field is used only to group duplicate reports, not as a full source-independence model.
- Organiser signatures prove who signed a passage, not that the passage is true. Key custody is an operational matter.
- The packaged judging service is self-signed with a local rehearsal key. It is useful for rehearsal and shows the mechanism, but it is not an organiser deployment.
- Demo and development modes trust fixture labels by design, and the run body says so.
- Without a provider key, the "debate" is extractive and the Judge is rule-based. It is a
  wiring demo, not reasoning. Rebuttal revisions only happen with a provider.
- Structured fields describe the claim. The quoted passage is still read by regex, so direction and period in the quote remain heuristics.
- Rate limiting is in-memory and per process.

## Not delivered

- Event features are recorded but not used by the forecast (by design; see Known limitations).
- The quoted passage is not parsed structurally. Only the claim side uses structured fields.

## Disclosure

Educational simulation. Virtual positions only. AI-assisted code; verify sources.
Keep secrets, `.venv`, `state/` and restricted organiser datasets out of Git.

## Submission
Hack2Skill is Round 1; Devfolio is the final round. Include the deployed URL, GitHub repo, screenshots, and working video. Forecasts and portfolio outputs are in submission/. All packaged rehearsal outputs use fictional data.

## Type-balanced retrieval (item 30)

Retrieval balances by document type so filings and transcripts are not crowded out by repetitive news.

## Deployment

```bash
pip install -r requirements.txt
python -m uvicorn app:app --host 0.0.0.0 --port $PORT
```

Set secrets (`LLM_API_KEY`, `LLM_MODEL`, `LLM_URL`, `ORGANISER_KEY`) in the host environment.
Sign the trusted passages before publishing a judging snapshot: `ORGANISER_KEY=... python provenance.py documents.json signed.json`.
For a persistent ledger, mount a disk and set `STATE_DIR` to it. The inputs are read-only and do not need to be writable.

## Compare two runs

`GET /compare/{id_a}/{id_b}` returns probability, verdict, agent exposure and allocation differences,
with the admitted evidence added and removed. Both runs must be for the same company. The Compare panel in the
UI fills in the last two runs from the current session.

## Limits (item 39)

Defaults: 10% position, 25% sector, 20% minimum cash. Editable in the UI; locked in judging mode.

## Sharpe

Computed on excess returns (daily risk-free rate of 2 bps assumed). Zero-volatility periods return null.

See ARCHITECTURE.md for the module guide and transcript comparison walkthrough.
