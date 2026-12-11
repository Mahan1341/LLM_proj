"""Check coverage and evidence IDs. Missing human outputs are never fabricated."""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.paper_loader import read_jsonl, load_paper
from src.validation import validate_schema, validate_prediction, VERDICTS

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-dir', default='data/submission');p.add_argument('--allow-incomplete',action='store_true'); a=p.parse_args()
    d=Path(a.data_dir); records=read_jsonl(d/'inputs.jsonl'); inputs={r['instance_id']:r for r in records}
    if len(inputs)!=len(records) or not inputs: raise ValueError('Duplicate or empty input IDs')
    blocks={}
    for i,r in inputs.items():
        validate_schema(r,'claim_input'); paper=load_paper(r);validate_schema(paper,'paper');blocks[i]=paper['blocks']
    missing=[]; unmeasured=0
    sources=read_jsonl(d/'paper_sources.jsonl')
    if len(sources)!=len({s['paper_id'] for s in sources}) or {s['paper_id'] for s in sources}!={r['paper_id'] for r in records}: raise ValueError('Paper source coverage mismatch')
    for name in ('llm_raw','agent_raw','manual','llm_corrected','agent_corrected','reviews','final_annotations'):
        path=d/(name+'.jsonl')
        if not path.exists(): missing.append(name);print(f'MISSING {name}: human work required');continue
        rows=read_jsonl(path);ids={r['instance_id'] for r in rows}
        if len(ids)!=len(rows) or ids!=set(inputs): raise ValueError(f'{name}: coverage mismatch')
        for r in rows:
            i=r['instance_id']
            if name.endswith('_raw'): validate_prediction(r,i,blocks[i]);continue
            if name=='reviews':
                validate_schema(r,'review')
                if not r.get('source_checked') or not r.get('reviewer_id') or r['reviewer_id']==r.get('author_id') or not isinstance(r.get('agreed'),bool) or not r.get('note'): raise ValueError(f'{name}: invalid review {i}')
                continue
            validate_schema(r,'student_annotation')
            method='final' if name=='final_annotations' else name
            if r.get('method')!=method or r.get('verdict') not in VERDICTS or not r.get('rationale') or not r.get('annotator_id'): raise ValueError(f'{name}: malformed annotation {i}')
            e=r.get('supporting_eids',[])
            if not isinstance(e,list) or len(set(e))!=len(e) or set(e)-{b['bid'] for b in blocks[i]} or (not e and r['verdict']!='insufficient'): raise ValueError(f'{name}: invalid evidence {i}')
            if r.get('human_minutes') is None: unmeasured+=1; print(f'WARNING {name} {i}: human time unmeasured')
            elif not isinstance(r['human_minutes'],(float,int)) or isinstance(r['human_minutes'],bool) or r['human_minutes']<0: raise ValueError(f'{name}: invalid human timing {i}')
            if not isinstance(r.get('changes_from_raw'),list): raise ValueError(f'{name}: missing change list {i}')
            if method=='manual' and r['changes_from_raw']: raise ValueError(f'{name}: manual change list must be empty {i}')
            if method=='final' and (not r.get('reviewer_id') or r['reviewer_id']==r['annotator_id'] or r.get('review_status') not in ('agreed','resolved')): raise ValueError(f'{name}: missing consensus {i}')
        print(f'OK {name}: {len(rows)}')
    if unmeasured: print(f'UNMEASURED human timing records: {unmeasured}; per-record timing analysis cannot be completed; any aggregate estimates are documented separately.')
    if missing:
        print('INCOMPLETE: '+', '.join(missing));return 0 if a.allow_incomplete else 1
    print('Coverage and basic evidence validation passed; provenance still requires human confirmation.');return 0 if not unmeasured or a.allow_incomplete else 1
if __name__=='__main__': raise SystemExit(main())
