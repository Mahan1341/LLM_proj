# SciAudit — P49 reference revision and P50 holdout

> Historical development instructions; the final project entrypoint is documented in the root README.

Extract into the existing SciAudit project with the Agent v2 and Gemini 429 patches installed. This package does not replace the existing agent, raw results, submission files, or paper P49.

## P49

`data/review/P49_reviewed_reference.jsonl` contains the reference revised after the author's reported human review and agreement with the two suggested changes. The original AI-assisted reference and change history are retained. The revised file is an author-confirmed reference, not a claim of independent manual annotation; actual manual review time and the other student's independent review are not supplied. `P49_updated_metrics.json` recomputes provisional scores against this revised reference, not a team-adjudicated gold standard.

## P50

The partner's original six claims and original article blocks are preserved. The input file for the common experiment uses English translations of the six Russian claims, because the frozen v2 uses lexical retrieval on an English article. Verify semantic equivalence with the partner before running; no evidence or verdict is included. Original instance IDs and article block IDs are unchanged. The English claims must be used for both common baseline and common agent-v2. Original partner outputs remain separate, not pooled into the common-agent evaluation. The partner's corpus was prepared separately, which should be documented as a potential confound.

```powershell
python run_p50_common.py --check-only
python run_p50_common.py
```

If interrupted, use the resume command printed by the script. Existing successful predictions remain intact. The API key is requested locally and not saved. Requires 18 successful model calls for six claims, excluding retries. No real API run was performed when preparing this patch.

The archived partner material under `data/partner_original` is for audit only, not active input to the agent. The partner's original code is preserved there for the alternative retrieval experiment; it does not replace v2. Human corrections need to refer to the new common predictions. Independent reviews, real human timing, agreed final labels and robustness on at least eight original team claims still need completion.
