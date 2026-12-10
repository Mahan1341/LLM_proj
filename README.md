# SciAudit — common agent and reported consensus

Two scientific papers, 12 claims, frozen common agent v2 and 16 robustness variants. Report: [reports/report.md](reports/report.md). This snapshot contains all computational results and the consensus as reported by a participant. It is not a verified complete submission.

## Offline checks

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python scripts/check_submission.py --allow-incomplete
python scripts/score.py --output reports/final_metrics.json
```

Optional figure regeneration: `python -m pip install matplotlib` then `python scripts/plot_results.py`.

## Reproduce runs

Configure environment variables using `.env.example` (do not commit keys), or use the interactive runners. From the project root:

```powershell
python run.py --method baseline --input data/submission/inputs.jsonl --output outputs/new_baseline.jsonl
python run.py --method agent --input data/submission/inputs.jsonl --output outputs/new_agent.jsonl
```

`agent` and `agent-v2` select the identical frozen v2 implementation; `agent-v1` selects the historical v1. Archived run logs are unchanged. The earlier `run.py` used by the recorded robustness experiment is preserved at `data/review/reproduction_snapshot/run.py`, so its recorded hash remains verifiable. The CLI alias is the only change to the experiment entrypoint. No new LLM runs are needed for the planned results. Use the existing runner for reproducing robustness.

## Submission status

`data/submission/final_annotations.jsonl` and `reviews.jsonl` record reported agreement (12 records each); these are reconstructed summaries, not independently exported review records. `human_minutes` remains null because no per-claim timing was recorded. Retrospective estimates reported by P49_author for each participant are 240 minutes for annotation and 60 minutes for cross-review; see `data/review/human_timing.json`. Baseline/agent correction time remains unknown. The local annotation/review schemas were derived from the assignment examples; the checker warns about null timing and refuses to mark strict completion. `llm_corrected.jsonl` and `agent_corrected.jsonl` were serialized from the candidate corrections after P49_author reported both participants reviewed and accepted all 24 proposals unchanged. No individual review exports or measured correction times were supplied. `manual.jsonl` is absent because the original independent P49 pre-LLM file was not supplied. P50's supplied manual annotations are preserved in `data/review/manual_P50_original.jsonl`; P49's confirmed AI-assisted reference is separate. Candidate corrections are in `data/review/correction_candidates/`; the participant reported that both reviewers verified the proposals without changes; no separate exports were supplied. See `data/review/consensus_provenance.md` and `reports/contributions.md`. The review forms are under `review_kit/`. Confirm actual provenance and the treatment of missing timing with the instructor. The two 2025 ACL papers are distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) according to the [ACL Anthology copyright policy](https://aclanthology.org/faq/copyright/). Source attribution is recorded in `data/submission/paper_sources.jsonl` and `data/papers/attribution.json`. The JSON texts and formatted copies are transformed representations, not verbatim publisher versions. This license statement covers the ACL papers, not automatically any third-party material.
