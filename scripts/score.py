"""Score raw verdicts and micro-averaged evidence against an explicit reference."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    rows = [json.loads(s) for s in Path(path).read_text(encoding='utf-8-sig').splitlines() if s.strip()]
    result = {r['instance_id']: r for r in rows}
    if len(result) != len(rows):
        raise ValueError(f'Duplicate instance ID: {path}')
    return result

def score(pred, ref):
    if set(pred) != set(ref) or not ref:
        raise ValueError('Prediction and reference coverage must match and be nonempty')
    tp = np = nr = correct = 0
    for k,r in ref.items():
        p = pred[k]
        a,b = set(p['predicted_eids']),set(r['supporting_eids'])
        tp += len(a & b); np += len(a); nr += len(b)
        correct += p['verdict'] == r['verdict']
    return dict(n=len(ref), correct=correct, accuracy=correct/len(ref), evidence_tp=tp,
                predicted_eids=np, reference_eids=nr, precision=tp/np if np else 0,
                recall=tp/nr if nr else 0, f1=2*tp/(np+nr) if np+nr else 0)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--provisional', action='store_true',help='Use author references; not consensus gold')
    p.add_argument('--output', type=Path)
    args=p.parse_args()
    sub=ROOT/'data/submission'
    if args.provisional:
        ref=read(ROOT/'data/review/P49_reviewed_reference.jsonl')
        other=read(ROOT/'data/partner_original/data/submission/manual.jsonl')
        if set(ref)&set(other): raise ValueError('Reference IDs overlap')
        ref.update(other)
    else:
        ref=read(sub/'final_annotations.jsonl')
        if any(r.get('method')!='final' or r.get('review_status') not in ('agreed','resolved') or not r.get('reviewer_id') or r['reviewer_id']==r.get('annotator_id') for r in ref.values()):
            raise ValueError('Reference must contain team-agreed final records')
    inputs=read(sub/'inputs.jsonl')
    if set(ref)!=set(inputs): raise ValueError('Reference coverage mismatch')
    preds={m:read(sub/f'{f}_raw.jsonl') for m,f in [('baseline','llm'),('agent_v2','agent')]}
    if any(set(v)!=set(ref) for v in preds.values()): raise ValueError('Prediction coverage mismatch')
    out={'reference_status':'provisional_author_references' if args.provisional else 'team_consensus_reported_by_participant','original':{}}
    groups={'all':set(ref)}
    for i,r in inputs.items(): groups.setdefault(r['paper_id'],set()).add(i)
    for group,ids in groups.items():
        out['original'][group]={m:score({i:v[i] for i in ids},{i:ref[i] for i in ids}) for m,v in preds.items()}
    rob=ROOT/'data/robustness'
    variants=read(rob/'predictions.jsonl')
    manifest=[json.loads(s) for s in (rob/'manifest.jsonl').read_text(encoding='utf-8-sig').splitlines() if s.strip()]
    out['robustness']={}
    for kind in ('claim_paraphrase','article_format','all'):
        rows=[r for r in manifest if kind=='all' or r['transformation']==kind]
        exact=[]; jac=[]; unchanged=[]; orig={}; transformed={}; gold={}
        for r in rows:
            a,b=r['source_instance_id'],r['variant_instance_id']; x,y=preds['agent_v2'][a],variants[b]
            e,f=set(x['predicted_eids']),set(y['predicted_eids'])
            exact.append(e==f);jac.append(len(e&f)/len(e|f) if e|f else 1);unchanged.append(x['verdict']==y['verdict'])
            orig[b]=x; transformed[b]=y;gold[b]=ref[a]
        n=len(rows)
        out['robustness'][kind]=dict(n=n,verdict_stability=sum(unchanged)/n,evidence_exact_rate=sum(exact)/n,mean_evidence_jaccard=sum(jac)/n,before=score(orig,gold),after=score(transformed,gold))
    text=json.dumps(out,ensure_ascii=False,indent=2)
    if args.output: args.output.write_text(text+'\n',encoding='utf-8')
    print(text)
if __name__=='__main__': main()
