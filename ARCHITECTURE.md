# ANCHOR module guide
| Module | Method | Output and consumer |
|---|---|---|
| Synthetic snapshot and import | Generate two reproducible market regimes; normalise prices and passages, apply the cutoff, sign synthetic evidence and publish a version pointer. | Frozen prices and authenticated passages for judging-mode rehearsal. |
| Evidence gate | Scope by company and date, verify provenance, inspect feed items and group repeated claims. | Admission decision, evidence IDs and rejection reason. |
| Retrieval | Use the question and analyst perspective for type-balanced local TF-IDF search; retrieve again for the exact claim at review time. | Source passages and retrieval trace for each participating role. |
| Debate | LangGraph orchestrates four parallel openings, peer reviews, a conditional rebuttal, rule-based judging and Red Team checks. Hosted mode invokes a configured model; local mode is extractive. | Opening claims, citations, challenges, revisions, dispositions and risk findings. |
| Forecast | Use expanding historical windows, benchmark-relative features and a base-rate comparison. Use the conformal set and evidence checks to decide whether to abstain. | Forecast card with horizon, model version and abstention status. |
| Portfolio | Optimise forecast exposure against estimated covariance under cash, position and sector limits, then apply documented risk and research overlays. | Paper allocation, replay metrics and sizing explanation. |
| Run storage | Commit a result with its evidence, engine, model inputs and settings to a hash-linked SQLite ledger. | Reopenable run ID and downloadable JSON. |
| Thesis comparison | Match analyst slots across two runs; compare claim wording, decision, source, review and review citation separately. Display the exact cited passage. | Auditable before/after panel. A changed slot can represent a new topic; it is not automatically a contradiction or a causal effect. |

## Synthetic transcript experiment
Launch synthetic_mvp.py. On A17 choose Baseline filing and run research. Choose one of the three transcripts and run again with the same question. Click Compare. The experiment uses server-selected team-signed passages. Market prices, cutoff, background passages and risk limits stay fixed. Each alternative is independent. The filing, qualifying contract, renewal and office move are fictional. Hosted generations may also vary across identical inputs; use repeated baselines to estimate that variation before claiming a causal effect.

Run python test_thesis_workflow.py for the exact results. Inspect thesis-results.json for the evidence rather than expecting any particular verdict. Current tests exercise the local engine unless server-side LLM credentials are supplied. The existing submission video and screenshots document the prior release, not the new panel.
