# Agent v2

> Historical development instructions; the final project entrypoint is documented in the root README.

Install this patch over the existing SciAudit Gemini project **after** the HTTP 429 resume fix. No existing predictions, paper JSON files or annotations are replaced. The original CLI methods `baseline` and `agent` remain unchanged; `agent-v2` is a new method.

## Run on P49

```powershell
python -m unittest discover -s tests -p test_agent_v2.py -v
python run_p49_v2.py
```

Enter your Gemini API key at the hidden prompt. The model and generation settings are the same as the previous experiment. Only the v2 agent is run (two successful LLM calls per claim); the baseline and v1 outputs remain available for comparison. Rate-limit retries are handled by the previously installed client. Outputs and logs are stored in a fresh `outputs/P49_v2_gemini_*` directory and ZIP. To resume an interrupted v2 run, pass `--resume outputs/<the actual P49_v2_gemini_* directory>`.

## Architecture

- BM25 with caption enrichment and section-aware reranking; reserve slots for numeric tables, penalize summary-only passages.
- Deterministic Decimal arithmetic for explicit `[Min, Max]` table intervals. The original rows, block IDs, line positions and differences are supplied to the model. The program does not infer a dataset, units or verdict from the calculation.
- Verification and separate self-check with expanded retrieval and explicit search for counterexamples and inconsistent conditions.
- A logged evidence guard marks a non-insufficient decision as insufficient when it cites only abstract/introduction/related-work/reference passages, exact short claim repetitions, headings or captions. The unmodified model answer is retained in the logs. This is a conservative heuristic, not a proof that a claim lacks evidence; it can reject legitimate evidence and must be evaluated.
- The same original prediction schema and validation apply. Article-block context budgets remain the same; the extra arithmetic and instructions add prompt overhead. No training, labels, human annotations or P50 claims are used by the agent.

The v2 result is a development experiment, not yet a demonstrated improvement. Tests exercise retrieval, arithmetic, schema and the agent with simulated LLM responses; live quality is measured after running Gemini. Freeze settings before running the held-out article.
