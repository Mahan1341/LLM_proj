# Preliminary experimental results

Reference: current author references, not agreed final gold. All results are from actual archived runs.

| Split | Method | Verdict accuracy | Evidence precision | Evidence recall | Evidence F1 |
|---|---|---:|---:|---:|---:|
| P49 | baseline | 33.3% | 42.9% | 12.5% | 19.4% |
| P49 | agent_v2 | 66.7% | 64.3% | 37.5% | 47.4% |
| hua2025 | baseline | 83.3% | 33.3% | 35.3% | 34.3% |
| hua2025 | agent_v2 | 83.3% | 46.2% | 35.3% | 40.0% |
| all | baseline | 58.3% | 36.0% | 22.0% | 27.3% |
| all | agent_v2 | 75.0% | 55.6% | 36.6% | 44.1% |

| Transformation | Verdict stability | Exact evidence match | Evidence Jaccard |
|---|---:|---:|---:|
| claim_paraphrase | 100.00% | 37.50% | 70.83% |
| article_format | 87.50% | 50.00% | 74.79% |
| all | 93.75% | 43.75% | 72.81% |

The improvement in verdict accuracy is on P49; on the holdout both methods score 5/6. Evidence F1 increases on both papers. The dataset is small, and reference provenance, separate paper parsers, and translated claims are limitations. Robustness is not correctness: the P49_06 numerical inconsistency is missed consistently. P49_02 changes verdict under article formatting. No human timing or consensus results were imputed in this preliminary analysis; later reported aggregate estimates are documented in the final report.
