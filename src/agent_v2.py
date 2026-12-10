"""Table-aware retrieval, deterministic arithmetic and evidence audit.
No labels, manual annotations or paper-specific block IDs are used.
"""
import json
import re
from decimal import Decimal
from .retrieval import BM25, analyze_claim, tokens, select_blocks
from .paper_loader import format_blocks
from .prompts import SYSTEM, make_prompt
from .validation import validate_prediction

VERSION = 'v2'
NUMBER = r'[+-]?\d+(?:\.\d+)?'
INTERVAL = re.compile(r'\[\s*('+NUMBER+r')\s*[,;]\s*('+NUMBER+r')\s*\]')


def normalize(text):
    return ' '.join(tokens(re.sub(r'(?<=\w)-\s*\n\s*(?=\w)', '', text)))


def summary_only(block, claim):
    section = block.get('section', '').lower().strip()
    if block['kind'] == 'table':
        return False
    if re.match(r'^(?:\d+(?:\.\d+)*\s+)?(?:abstract|introduction|related work|references)\b', section):
        return True
    c, t = normalize(claim), normalize(block['text'])
    return bool(c and c in t and len(t.split()) <= len(c.split()) + 6)


def table_rank(blocks, claim):
    # Captions provide experimental context for table rows, without changing original IDs.
    captions = {}
    for b in blocks:
        if b['kind'] == 'caption' and b.get('label'):
            captions.setdefault(b['label'], []).append(b['text'])
    enriched = []
    for b in blocks:
        extra = ' '.join(captions.get(b.get('label'), [])) if b['kind'] == 'table' else ''
        enriched.append({**b, 'text': b['text']+' '+extra})
    query = claim
    # Generic lexical variants for performance comparisons and perturbation studies.
    lower = claim.lower()
    for pattern, expansion in [(r'paraphras|prompt variation|prompt changes', 'prompt robustness paraphrase'),
                               (r'reorder|order of|choice order', 'choice order robustness'),
                               (r'non.greedy|stochastic|random seed', 'non greedy inference random seed'),
                               (r'fluctuat|variat|range|spread', 'range minimum maximum min max'),
                               (r'consisten', 'consistency rate CR')]:
        if re.search(pattern, lower): query += ' '+expansion
    base = dict(BM25(enriched).rank(query))
    section_docs = [{**b, 'text': b.get('section','')+' '+(' '.join(captions.get(b.get('label'),[])) if b['kind']=='table' else '')} for b in blocks]
    sections = dict(BM25(section_docs).rank(query))
    scored = []
    for i,b in enumerate(blocks):
        score = base[i] + 0.65*sections[i]
        if b['kind']=='table' and re.search(NUMBER, b['text']):
            # Numeric data rows, rather than tables containing prompt examples.
            numeric_rows=sum(bool(re.search(r'(?<![A-Za-z0-9])'+NUMBER+r'(?![A-Za-z0-9])', line)) and '|' in line for line in b['text'].splitlines())
            score *= 1.65 if numeric_rows>=2 else 1.05
        elif b['kind']=='heading': score *= 0.2
        if summary_only(b, claim): score *= 0.40
        scored.append((i,score))
    return sorted(scored, key=lambda x:(-x[1],x[0]))


def ranked_context(blocks, ranking, k, budget, required=()):
    # Reserve up to four slots for relevant numeric tables; then fill by rank.
    table_hits = [(i,s) for i,s in ranking if s>0 and blocks[i]['kind']=='table' and re.search(NUMBER,blocks[i]['text'])]
    chosen = table_hits[:min(4,max(1,k//3))]
    # Place table captions near the associated table where available.
    extra=[]
    for i,_ in chosen:
        b=blocks[i]
        if b.get('label'):
            extra.extend((j,0) for j,c in enumerate(blocks) if c['kind']=='caption' and c.get('label')==b['label'])
    result=select_blocks(blocks,chosen+extra+ranking,k,budget,required)
    if not result or len(format_blocks(result))>budget: raise ValueError('Invalid v2 context size')
    return result


def arithmetic(blocks):
    """Compute max-minus-min for explicit [Min, Max] table intervals only.
    Units are inherited from the source; no inferred units, conditions or verdicts.
    """
    results=[]
    for b in blocks:
        if b['kind']!='table' or not re.search(r'min\s*,\s*max',b['text'],re.I): continue
        for row_number,line in enumerate(b['text'].splitlines(),1):
            for m in INTERVAL.finditer(line):
                lo,hi=map(Decimal,m.groups())
                if hi<lo: continue
                results.append({'bid':b['bid'],'row_number':row_number,'row':line.strip(),'min':str(lo),'max':str(hi),'difference':str(hi-lo)})
    return results


AUDIT = '''Prefer primary experimental results, tables, and methodological details over summaries or assertions. A repeated claim, abstract sentence, introduction or table caption alone is not evidence that an experimental claim is true. Read table rows, headers and captions together. For a universal statement or maximum, actively look for counterexamples over all relevant rows. Distinguish an observed range from the maximum after exclusions; do not combine conditions or silently assume omitted exclusions. Compare numerical values with the deterministic arithmetic if available, noting that rounding may limit precision. Do not treat arithmetic on unrelated rows as evidence. If the evidence conflicts, explain the conflict and decide whether it directly refutes the claim or leaves it unresolved. Cite the actual result block, not only its caption. Confidence is a subjective estimate, not a calibrated probability. Avoid defaulting to 1.0.'''


def prompt(record, blocks, calculations):
    return make_prompt(record,format_blocks(blocks))+'\n\nDETERMINISTIC INTERVAL ARITHMETIC (derived from supplied blocks; units and scope must be checked):\n'+json.dumps(calculations,ensure_ascii=False)+'\n\n'+AUDIT


def guard(obj, record, blocks, log):
    # Explicit, logged fallback for a decision based solely on a summary or repeated claim.
    validate_prediction(obj,record['instance_id'],blocks)
    by_id={b['bid']:b for b in blocks}
    evidence=[by_id[i] for i in obj['predicted_eids']]
    if obj['verdict'] in ('warranted','overclaimed','contradicted') and evidence and all(summary_only(b,record['claim']['text']) or b['kind'] in ('caption','heading') for b in evidence):
        log['evidence_guard']={'reason':'Only summary, repeated claim, heading or caption cited; primary evidence not established by the model.','before':obj}
        return {**obj,'verdict':'insufficient','confidence':min(obj['confidence'],0.5),'predicted_eids':[], 'issue_tags':['evidence_missing_or_incomplete'],'rationale_short':'The model cited only summaries, repeated claims, headings or captions. The retrieved primary evidence was not established as supporting or refuting the claim.'}
    return obj


def agent_v2(record,paper,client,config,log):
    blocks=paper['blocks']; claim=record['claim']['text']
    log.update(agent_version=VERSION,claim_analysis=analyze_claim(claim))
    ranking=table_rank(blocks,claim)
    log['retrieval_ranking']=[{'bid':blocks[i]['bid'],'score':round(s,6)} for i,s in ranking]
    first=ranked_context(blocks,ranking,config['top_k'],config['max_chars'])
    calc=arithmetic(first)
    log.update(verification_context_ids=[b['bid'] for b in first],verification_context_chars=len(format_blocks(first)),verification_arithmetic=calc)
    preliminary=client.complete(SYSTEM,prompt(record,first,calc),'verification')
    log['preliminary']=preliminary
    try: validate_prediction(preliminary,record['instance_id'],first)
    except Exception as e: log['preliminary_validation_error']=str(e)
    if config.get('no_self_check'):
        final=guard(preliminary,record,first,log)
        return validate_prediction(final,record['instance_id'],first)
    # Retain initial evidence, expand with lower-ranked and adjacent evidence.
    initial=[b['bid'] for b in first]
    by_id={b['bid']:i for i,b in enumerate(blocks)}
    cited=preliminary.get('predicted_eids',[])
    cited=[i for i in cited if isinstance(i,str) and i in initial] if isinstance(cited,list) else []
    neighbors=[]
    for bid in cited:
        i=by_id[bid]; neighbors.extend((j,0.0) for j in (i-1,i+1) if 0<=j<len(blocks))
    # Prefer table hits first; add neighboring blocks before lower-ranked text.
    priority=ranking[:config['top_k']]+neighbors+ranking[config['top_k']:]
    expanded=ranked_context(blocks,priority,config['check_k'],config['max_chars'],cited)
    calc=arithmetic(expanded)
    log.update(self_check_context_ids=[b['bid'] for b in expanded],self_check_context_chars=len(format_blocks(expanded)),self_check_arithmetic=calc)
    audit_prompt=prompt(record,expanded,calc)+'\n\nPRELIMINARY RESPONSE (not authoritative): '+json.dumps(preliminary,ensure_ascii=False)+'\nRe-evaluate from primary data. Explicitly search for a counterexample or conflicting measurement before accepting the claim. If revising the verdict, explain which experimental evidence justifies the revision. Return only the final JSON.'
    raw=client.complete(SYSTEM,audit_prompt,'self_check'); log['self_check_raw']=raw
    final=guard(raw,record,expanded,log)
    validate_prediction(final,record['instance_id'],expanded)
    log['changes']={k:{'before':preliminary.get(k),'after':v} for k,v in final.items() if preliminary.get(k)!=v}
    return final
