"""Run the frozen SciAudit v2 agent on meaning-preserving variants."""
import argparse
import copy
import getpass
import hashlib
import json
import os
import re
import subprocess
import sys
import textwrap
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = Path('data/robustness')
SPEC = DATA / 'common_variants.json'
ORIGINAL = DATA / 'original_predictions.jsonl'
INPUT = DATA / 'inputs.jsonl'
MANIFEST = DATA / 'manifest.jsonl'
CONFIG = dict(top_k=12, check_k=20, max_chars=160000, no_self_check=False)
MODEL = 'gemini-3.5-flash-lite'

def read_jsonl(path):
    return [json.loads(s) for s in Path(path).read_text(encoding='utf-8-sig').splitlines() if s.strip()]

def write_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in records), encoding='utf-8')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def change_text(text, kind):
    # Preserve table rows and all tokens; only change whitespace.
    if kind == 'table':
        out = '\n'.join('  '+re.sub(r'[ \t]*\|[ \t]*', '   |   ', line) for line in text.split('\n'))
    else:
        out = '\n'.join('  '+textwrap.fill(line, width=65, break_long_words=False, break_on_hyphens=False, replace_whitespace=False, drop_whitespace=True) for line in text.split('\n'))
    if re.sub(r'\s+', '', out) != re.sub(r'\s+', '', text):
        raise ValueError('Non-whitespace content changed')
    if kind != 'table' and text.split() != out.split():
        raise ValueError('Token boundaries changed')
    return out

def prepare(spec, reviewers):
    from src.paper_loader import load_paper
    from src.validation import validate_schema
    variants, manifest = [], []
    formatted = {}
    for item in spec:
        original = item['original']
        paper = load_paper(original)
        validate_schema(paper, 'paper')
        pid = original['paper_id']
        if pid not in formatted:
            new = copy.deepcopy(paper)
            for block in new['blocks']:
                block['text'] = change_text(block['text'], block['kind'])
                assert block['text'].strip()
            assert [b['bid'] for b in new['blocks']] == [b['bid'] for b in paper['blocks']]
            validate_schema(new, 'paper')
            target = DATA / 'papers' / (pid+'_formatted.json')
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(new, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
            formatted[pid] = target.as_posix()
        for transform in ('claim_paraphrase', 'article_format'):
            row = copy.deepcopy(original)
            row['instance_id'] = original['instance_id'] + ('__rephrase' if transform == 'claim_paraphrase' else '__format')
            if transform == 'claim_paraphrase': row['claim']['text'] = item['paraphrase']
            else: row['article_path'] = formatted[pid]
            validate_schema(row, 'claim_input')
            variants.append(row)
            reviewer = reviewers.get(pid)
            manifest.append(dict(source_instance_id=original['instance_id'], variant_instance_id=row['instance_id'], transformation=transform, semantic_equivalence_checked=bool(reviewer), checked_by=reviewer))
    write_jsonl(INPUT,variants)
    write_jsonl(MANIFEST,manifest)
    return variants,manifest

def compare(predictions, originals, manifest):
    base = {r['instance_id']:r for r in originals}
    pred = {r['instance_id']:r for r in predictions}
    if len(pred)!=len(predictions) or set(pred)!={r['variant_instance_id'] for r in manifest}: raise ValueError('Incomplete or duplicate variant predictions')
    rows=[]
    for m in manifest:
        a=base[m['source_instance_id']];b=pred[m['variant_instance_id']]
        x,y=set(a['predicted_eids']),set(b['predicted_eids'])
        rows.append(dict(**m,original_verdict=a['verdict'],variant_verdict=b['verdict'],verdict_unchanged=a['verdict']==b['verdict'],original_eids=sorted(x),variant_eids=sorted(y),evidence_exact_match=x==y,evidence_jaccard=len(x&y)/len(x|y) if x|y else 1.0,original_rationale=a['rationale_short'],variant_rationale=b['rationale_short']))
    summary={}
    for t in ('claim_paraphrase','article_format','all'):
        rr=[r for r in rows if t=='all' or r['transformation']==t]
        summary[t]=dict(n=len(rr),verdict_unchanged=sum(r['verdict_unchanged'] for r in rr),verdict_stability=sum(r['verdict_unchanged'] for r in rr)/len(rr),evidence_exact_matches=sum(r['evidence_exact_match'] for r in rr),evidence_exact_rate=sum(r['evidence_exact_match'] for r in rr)/len(rr),mean_evidence_jaccard=sum(r['evidence_jaccard'] for r in rr)/len(rr))
    return rows, summary

def main():
    os.chdir(ROOT)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--prepare-only',action='store_true')
    p.add_argument('--confirm-p49',help='ID of the OTHER participant who actually checked P49 variants')
    p.add_argument('--confirm-p50',help='ID of the OTHER participant who actually checked P50 variants')
    p.add_argument('--resume',type=Path)
    args=p.parse_args()
    spec=json.loads(SPEC.read_text(encoding='utf-8'))
    # A confirmed reviewer is a user attestation, not an automatic check of semantics.
    reviewers={'P49':args.confirm_p49,'hua2025':args.confirm_p50}
    if args.resume:
        directory=args.resume
        if not directory.is_dir() or not directory.name.startswith('common_robustness_'):p.error('Invalid resume directory')
        meta=json.loads((directory/'experiment.json').read_text(encoding='utf-8'))
        for name,h in meta['hashes'].items():
            if sha(name)!=h:p.error('File changed since run start: '+name)
        manifest=read_jsonl(directory/'manifest.jsonl')
    else:
        if not args.prepare_only and (not args.confirm_p49 or not args.confirm_p50 or args.confirm_p49==args.confirm_p50 or args.confirm_p49.strip().lower()=='p49_author' or args.confirm_p50.strip().lower()=='zhumabekov'):
            p.error('Review paraphrases first; pass the actual independent reviewer IDs for both papers, or use --prepare-only.')
        variants,manifest=prepare(spec,reviewers)
        print(f'Prepared {len(variants)} variants; source text preserved; bid IDs preserved.',flush=True)
        if args.prepare_only:return 0
        directory=Path('outputs')/('common_robustness_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        directory.mkdir(parents=True,exist_ok=False)
        write_jsonl(directory/'manifest.jsonl',manifest)
        write_jsonl(directory/'inputs.jsonl',variants)
        files=[SPEC,ORIGINAL,INPUT,MANIFEST,Path('run.py')]+list(Path('src').glob('*.py'))+[Path(r['article_path']) for r in variants]+[Path(r['original']['article_path']) for r in spec]
        meta=dict(model=MODEL,temperature=0,max_output_tokens=4096,config=CONFIG,original_policy='Reuse successful original v2 predictions with identical settings; one run per variant.',hashes={f.as_posix():sha(f) for f in files})
        (directory/'experiment.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    key=getpass.getpass('Gemini API key (hidden input): ').strip()
    if not key:p.error('No API key')
    os.environ.update(LLM_BASE_URL='https://generativelanguage.googleapis.com/v1beta/openai',LLM_API_KEY=key,LLM_MODEL=MODEL,LLM_TEMPERATURE='0',LLM_MAX_OUTPUT_TOKENS='4096',LLM_TIMEOUT='180',LLM_JSON_MODE='0',LLM_MIN_INTERVAL='5',LLM_MAX_RETRIES='4')
    result=subprocess.run([sys.executable,'run.py','--method','agent-v2','--input',str(INPUT),'--output',str(directory/'predictions.jsonl'),'--log-dir',str(directory/'logs'),'--top-k','12','--check-k','20','--max-chars','160000','--resume'])
    if result.returncode:
        print(f'Partial results. Resume: python run_robustness.py --resume {directory}',flush=True)
        return result.returncode
    rows,summary=compare(read_jsonl(directory/'predictions.jsonl'),read_jsonl(ORIGINAL),manifest)
    write_jsonl(directory/'comparisons.jsonl',rows)
    write_jsonl(directory/'original_predictions.jsonl',read_jsonl(ORIGINAL))
    (directory/'stability.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    # Accuracy will be evaluated against independently agreed final annotations later.
    archive=directory.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(directory.rglob('*')):
            if f.is_file():z.write(f,f.relative_to(directory))
        for f in sorted((DATA/'papers').glob('*_formatted.json')):z.write(f,'papers/'+f.name)
    print(json.dumps(summary,indent=2)); print('Done. Results archive:',archive)
    return 0

if __name__=='__main__':raise SystemExit(main())
