"""Evaluate the frozen common baseline and agent-v2 on the holdout article."""
import argparse
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime
import zipfile

ROOT = Path(__file__).resolve().parent
INPUT = 'data/holdout/P50_inputs.jsonl'
MODEL = 'gemini-3.5-flash-lite'

def main():
    os.chdir(ROOT)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--resume', type=Path)
    p.add_argument('--check-only', action='store_true', help='Validate inputs without calling Gemini')
    args = p.parse_args()
    from src.paper_loader import read_jsonl, load_paper
    from src.validation import validate_schema
    records = read_jsonl(INPUT)
    if len(records) != 6 or len({r['instance_id'] for r in records}) != 6 or any(r['paper_id'] != 'hua2025' for r in records):
        p.error('Expected six unique P50 claims')
    for r in records:
        validate_schema(r, 'claim_input')
        validate_schema(load_paper(r), 'paper')
    import src.agent_v2
    print('P50 inputs and article validated; common agent v2 import OK.', flush=True)
    if args.check_only:
        return 0
    if args.resume and (not args.resume.is_dir() or not args.resume.name.startswith('P50_common_gemini_')):
        p.error('Resume requires an existing P50_common_gemini_* directory')
    key = getpass.getpass('Gemini API key (hidden input): ').strip()
    if not key:
        p.error('No API key entered')
    os.environ.update(LLM_BASE_URL='https://generativelanguage.googleapis.com/v1beta/openai', LLM_API_KEY=key,
                      LLM_MODEL=MODEL, LLM_TEMPERATURE='0', LLM_MAX_OUTPUT_TOKENS='4096',
                      LLM_TIMEOUT='180', LLM_JSON_MODE='0', LLM_MIN_INTERVAL='5', LLM_MAX_RETRIES='4')
    directory = args.resume or Path('outputs') / ('P50_common_gemini_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    if not args.resume:
        directory.mkdir(parents=True, exist_ok=False)
    for method, name in [('baseline','P50_llm_raw.jsonl'),('agent-v2','P50_agent_v2_raw.jsonl')]:
        print(f'\n=== {method.upper()} ===', flush=True)
        result = subprocess.run([sys.executable,'run.py','--method',method,'--input',INPUT,'--output',str(directory/name),
                                 '--log-dir',str(directory/'logs'),'--top-k','12','--check-k','20','--max-chars','160000','--resume'])
        if result.returncode:
            print(f'Partial results: {directory}\nResume: python run_p50_common.py --resume {directory}',file=sys.stderr,flush=True)
            return result.returncode
    archive = directory.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(directory.rglob('*')):
            if f.is_file(): z.write(f,f.relative_to(directory))
    print(f'Done. Results archive: {archive}',flush=True)
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
