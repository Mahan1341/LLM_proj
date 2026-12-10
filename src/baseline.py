from .paper_loader import format_blocks
from .prompts import SYSTEM,make_prompt
from .validation import validate_prediction
from .retrieval import BM25,select_blocks

def baseline(record,paper,client,config,log):
    blocks=paper['blocks']; text=format_blocks(blocks)
    strategy='full_article'
    if len(text)>config['max_chars']:
        strategy='bm25_budget_fallback'
        blocks=select_blocks(blocks,BM25(blocks).rank(record['claim']['text']),len(blocks),config['max_chars'])
        text=format_blocks(blocks)
    if not blocks or len(text)>config['max_chars']: raise ValueError('Invalid baseline context size')
    log.update(context_strategy=strategy,context_ids=[b['bid'] for b in blocks],context_chars=len(text))
    obj=client.complete(SYSTEM,make_prompt(record,text),'baseline')
    log['prediction_unvalidated']=obj
    return validate_prediction(obj,record['instance_id'],blocks)
