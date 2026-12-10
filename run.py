import argparse
import json
import re
import sys
from pathlib import Path
from datetime import datetime, timezone
from src.paper_loader import read_jsonl,load_paper
from src.validation import validate_schema, validate_prediction
from src.llm_client import LLMClient
from src.baseline import baseline
from src.agent import agent
from src.agent_v2 import agent_v2

def main():
    p=argparse.ArgumentParser(); p.add_argument('--method',choices=['baseline','agent','agent-v1','agent-v2'],required=True); p.add_argument('--input',required=True); p.add_argument('--output',required=True); p.add_argument('--top-k',type=int,default=12); p.add_argument('--check-k',type=int,default=20); p.add_argument('--max-chars',type=int,default=160000); p.add_argument('--no-self-check',action='store_true'); p.add_argument('--log-dir',default='logs'); p.add_argument('--overwrite',action='store_true'); p.add_argument('--resume',action='store_true'); args=p.parse_args()
    if args.top_k<1 or args.check_k<args.top_k or args.max_chars<1000: p.error('Invalid retrieval settings')
    if args.no_self_check and args.method not in ('agent','agent-v1','agent-v2'): p.error('--no-self-check requires agent or agent-v2')
    records=read_jsonl(args.input); ids=[r['instance_id'] for r in records]
    if not records or len(ids)!=len(set(ids)): p.error('Empty input or duplicate instance IDs')
    for r in records:
        validate_schema(r,'claim_input'); validate_schema(load_paper(r),'paper')
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True)
    if args.resume and args.overwrite: p.error('--resume and --overwrite are mutually exclusive')
    if out.exists() and not (args.overwrite or args.resume): p.error('Output exists; choose a new path or use --overwrite explicitly')
    completed=set()
    if args.resume and out.exists():
        by_id={r['instance_id']:r for r in records}
        for prediction in read_jsonl(out):
            iid=prediction['instance_id']
            if iid in completed or iid not in by_id: p.error('Existing output has duplicate or unexpected ID: '+iid)
            validate_prediction(prediction,iid,load_paper(by_id[iid])['blocks'])
            completed.add(iid)
        print(f'Resuming: {len(completed)}/{len(records)} existing predictions preserved.',flush=True)
        if len(completed)==len(records): return 0
        if out.stat().st_size and not out.read_bytes().endswith(b'\n'):
            with out.open('ab') as stream: stream.write(b'\n')
    client=LLMClient(); config={'top_k':args.top_k,'check_k':args.check_k,'max_chars':args.max_chars,'no_self_check':args.no_self_check}
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'); logdir=Path(args.log_dir)/f'{args.method}_{stamp}'; logdir.mkdir(parents=True)
    (logdir/'settings.json').write_text(json.dumps({'method':args.method,'model':client.model,'temperature':client.temperature,'max_output_tokens':client.max_tokens,'json_mode':client.json_mode,'config':config,'input':args.input,'output':args.output},indent=2),encoding='utf-8')
    fn={'baseline':baseline,'agent':agent_v2,'agent-v1':agent,'agent-v2':agent_v2}[args.method]; errors=0
    with out.open('a' if args.resume else 'w',encoding='utf-8') as f:
        for i,r in enumerate(records,1):
            if r['instance_id'] in completed: continue
            client.calls=[]; log={'instance_id':r['instance_id'],'paper_id':r['paper_id']}
            try:
                result=fn(r,load_paper(r),client,config,log); f.write(json.dumps(result,ensure_ascii=False)+'\n'); f.flush(); print(f'[{i}/{len(records)}] {r["instance_id"]}: {result["verdict"]}',flush=True)
            except Exception as e:
                errors+=1; log['error']=str(e); print(f'[{i}/{len(records)}] {r["instance_id"]}: ERROR: {e}',file=sys.stderr,flush=True)
            finally:
                log['llm_calls']=client.calls; safe=re.sub(r'[^A-Za-z0-9_.-]','_',r['instance_id']); (logdir/f'{i:03d}_{safe}.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Completed {len(records)-errors}/{len(records)}; logs: {logdir}')
    return 1 if errors else 0

if __name__=='__main__': raise SystemExit(main())
