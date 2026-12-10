# SciAudit — baseline and agent

> Historical development instructions; the final project entrypoint is documented in the root README.

Extract into the existing repository root. This package replaces the previously empty `run.py`, selected `src` modules and `scripts/validate.py`. It does not replace the instructor schemas, papers, annotation files, or your teammate's data. The six P49 inputs and source metadata are copied into `data/development/` for isolated development runs. No annotation or reference verdict is read by either method.

## Setup (PowerShell)

```powershell
python -m pip install -r requirements-stage4.txt
Copy-Item .env.example .env
```

If `.env` already exists, do not overwrite it. Set `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` in `.env`. Use a model with sufficient context for the full paper and chat-completions support. Keep `.env` out of Git (check `.gitignore`). Provider examples: OpenRouter `https://openrouter.ai/api/v1`; OpenAI `https://api.openai.com/v1`; Ollama `http://localhost:11434/v1` (model must be pulled locally). Provider-specific parameters and live availability are not tested. No model is assumed. The default temperature is 0; this is not a guarantee of determinism.

```powershell
python -m unittest discover -s tests -p test_stage4.py -v
python scripts/validate.py --kind input --path data/development/P49_inputs.jsonl
python run.py --method baseline --input data/development/P49_inputs.jsonl --output outputs/P49_llm_raw.jsonl
python run.py --method agent --input data/development/P49_inputs.jsonl --output outputs/P49_agent_raw.jsonl
python scripts/validate.py --kind prediction --path outputs/P49_agent_raw.jsonl --inputs data/development/P49_inputs.jsonl
```

The baseline uses the full article when the serialized block text fits the configured character budget; otherwise it uses a fixed BM25 budget fallback. The agent analyzes the claim, ranks all blocks with BM25, verifies with 12 candidates and performs a separate self-check with up to 20 candidates, including the cited evidence and nearby blocks. It does not use a model call for the lexical analysis or retrieval. Character limits are not token limits: choose a model with suitable context or reduce `--max-chars` for both methods and document the fallback. P49 full serialized blocks: 58,993 characters; P50: 61,809 characters. Each baseline claim uses one API call; each agent claim uses two. Six P49 claims require 18 total calls without failures. The same model and settings apply to both methods.

Per-run logs contain full prompts, raw model output, rankings, context IDs, changes, errors, request count and token usage/cost if reported. These logs may contain full paper text; check redistribution rights before publishing. Failed requests or invalid output are logged as technical errors, not relabeled insufficient. Partial output is retained, and validation checks coverage. Use a new output path or explicitly pass `--overwrite` for another run. Use `--no-self-check` for an optional ablation.

The shipped tests use synthetic stub responses. An additional local integration check used all six P49 claims and actual prepared article blocks with a mock client; no live predictions have been generated. No human annotation is fabricated. Before the final experiment freeze settings using P49 only; then evaluate P50 separately. Merge inputs/source metadata with the teammate's files by unique IDs, do not overwrite them. Human corrections, independent review, final annotations and robustness experiments remain to be done.
