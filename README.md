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

