import json
from .paper_loader import format_blocks
from .prompts import SYSTEM,make_prompt
from .validation import validate_prediction
from .retrieval import analyze_claim,BM25,select_blocks

def agent(record,paper,client,config,log):
    blocks=paper['blocks']; claim=record['claim']['text']; index=BM25(blocks)
    analysis=analyze_claim(claim); log['claim_analysis']=analysis
    ranking=index.rank(analysis['query'])
    log['retrieval_ranking']=[{'bid':blocks[i]['bid'],'score':round(s,6)} for i,s in ranking]
    first=select_blocks(blocks,ranking,config['top_k'],config['max_chars'])
    text=format_blocks(first)
    if not first or len(text)>config['max_chars']: raise ValueError('Invalid verification context size')
    log['verification_context_ids']=[b['bid'] for b in first]; log['verification_context_chars']=len(text)
    preliminary=client.complete(SYSTEM,make_prompt(record,text),'verification')
    log['preliminary']=preliminary
    # Keep the raw preliminary answer in logs even if it is invalid. Self-check may repair it.
    try: validate_prediction(preliminary,record['instance_id'],first)
    except Exception as e: log['preliminary_validation_error']=str(e)
    if config.get('no_self_check'):
        return validate_prediction(preliminary,record['instance_id'],first)
    ids=preliminary.get('predicted_eids',[])
    required=[x for x in ids if isinstance(x,str) and x in log['verification_context_ids']] if isinstance(ids,list) else []
    # Expand candidates: keep initial blocks and add nearby blocks and lower-ranked hits.
    initial=[b['bid'] for b in first]; by_id={b['bid']:i for i,b in enumerate(blocks)}
    neighbors=[]
    for bid in required or initial[:5]:
        i=by_id[bid]; neighbors.extend((j,0.0) for j in (i-1,i+1) if 0<=j<len(blocks))
    expanded=select_blocks(blocks,neighbors+ranking,max(config['check_k'],len(required)),config['max_chars'],required)
    check_text=format_blocks(expanded)
    if not expanded or len(check_text)>config['max_chars']: raise ValueError('Invalid self-check context size')
    log['self_check_context_ids']=[b['bid'] for b in expanded]; log['self_check_context_chars']=len(check_text)
    prompt=make_prompt(record,check_text)+ '\n\nPreliminary answer (possibly wrong): '+json.dumps(preliminary,ensure_ascii=False)+'\nIndependently audit the answer using these blocks. Look for contradictory results, missing conditions, incorrect numerical calculations, and invalid evidence IDs. Revise any fields as necessary. Output the final JSON only.'
    final=client.complete(SYSTEM,prompt,'self_check'); log['self_check_raw']=final
    validate_prediction(final,record['instance_id'],expanded)
    log['changes']={k:{'before':preliminary.get(k),'after':v} for k,v in final.items() if preliminary.get(k)!=v}
    return final
