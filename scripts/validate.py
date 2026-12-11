import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.paper_loader import read_jsonl, load_paper
from src.validation import validate_schema, validate_prediction

def main():
    p=argparse.ArgumentParser(); p.add_argument('--kind',choices=['paper','input','prediction'],required=True); p.add_argument('--path',required=True); p.add_argument('--inputs'); a=p.parse_args()
    if a.kind=='paper':
        x=json.loads(Path(a.path).read_text(encoding='utf-8-sig')); validate_schema(x,'paper'); ids=[b['bid'] for b in x['blocks']]; assert len(ids)==len(set(ids)), 'duplicate bid'; print('OK: paper'); return
    records=read_jsonl(a.path); ids=[x['instance_id'] for x in records]
    if not records or len(ids)!=len(set(ids)): raise ValueError('Empty file or duplicate instance IDs')
    if a.kind=='input':
        for r in records: validate_schema(r,'claim_input'); validate_schema(load_paper(r),'paper')
    else:
        if not a.inputs: p.error('Prediction validation requires --inputs')
        inputs={x['instance_id']:x for x in read_jsonl(a.inputs)}
        if set(ids)!=set(inputs): raise ValueError('Prediction coverage does not match input IDs')
        for r in records: validate_prediction(r,r['instance_id'],load_paper(inputs[r['instance_id']])['blocks'])
    print(f'OK: {len(records)} {a.kind} records')
if __name__=='__main__': main()
