"""Run the P49 development experiment locally with Gemini."""
import argparse
import getpass
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
MODEL = 'gemini-3.5-flash-lite'
INPUT = 'data/development/P49_inputs.jsonl'


def main():
    os.chdir(ROOT)
    parser=argparse.ArgumentParser()
    parser.add_argument("--resume", type=Path, help="Existing experiment directory to resume")
    args=parser.parse_args()
    if args.resume and (not args.resume.is_dir() or not args.resume.name.startswith("P49_v2_gemini_")): parser.error("Resume requires an existing P49_v2_gemini_* directory")
    required = [INPUT, 'data/papers/P49.json', 'schemas/paper.schema.json',
                'schemas/claim_input.schema.json', 'schemas/prediction.schema.json']
    missing = [p for p in required if not (ROOT / p).is_file()]
    if missing:
        print('Missing project files: ' + ', '.join(missing), file=sys.stderr)
        return 1
    try:
        import jsonschema
    except ImportError:
        print('Install dependencies: python -m pip install -r requirements-stage4.txt', file=sys.stderr)
        return 1
    from src.llm_client import LLMClient
    from src.paper_loader import read_jsonl, load_paper
    from src.validation import validate_schema
    records = read_jsonl(INPUT)
    if len(records) != 6 or len({r['instance_id'] for r in records}) != 6 or any(r['paper_id'] != 'P49' for r in records):
        print('Expected exactly six unique P49 claims.', file=sys.stderr)
        return 1
    for record in records:
        validate_schema(record, 'claim_input')
        validate_schema(load_paper(record), 'paper')
    key = getpass.getpass('Gemini API key (hidden input): ').strip()
    if not key:
        print('No API key entered.', file=sys.stderr)
        return 1
    os.environ.update(LLM_BASE_URL='https://generativelanguage.googleapis.com/v1beta/openai',
                      LLM_API_KEY=key, LLM_MODEL=MODEL, LLM_TEMPERATURE='0',
                      LLM_MAX_OUTPUT_TOKENS='4096', LLM_TIMEOUT='180', LLM_JSON_MODE='0',
                      LLM_MIN_INTERVAL='5', LLM_MAX_RETRIES='4')
    if args.resume:
        directory=args.resume
        print(f'Resuming {directory}. Existing predictions will be preserved.',flush=True)
    else:
        directory = Path('outputs') / ('P49_v2_gemini_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        directory.mkdir(parents=True, exist_ok=False)
    print(f'Using {MODEL}; rate limit protection enabled.',flush=True)
    for method, name in [('agent-v2', 'P49_agent_v2_raw.jsonl')]:
        print(f'\n=== {method.upper()} ===', flush=True)
        result = subprocess.run([sys.executable, 'run.py', '--method', method, '--input', INPUT,
                                 '--output', str(directory / name), '--log-dir', str(directory / 'logs'), '--resume'])
        if result.returncode:
            print(f'{method} did not complete successfully. Partial results and logs: {directory}', file=sys.stderr)
            return result.returncode
        if method=='baseline':
            import time
            time.sleep(5)
    archive = directory.with_suffix('.zip')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for path in sorted(directory.rglob('*')):
            if path.is_file():
                z.write(path, path.relative_to(directory))
    print(f'\nDone. Results archive: {archive}', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
