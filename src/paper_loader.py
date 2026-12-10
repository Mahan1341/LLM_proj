import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read_jsonl(path):
    with Path(path).open(encoding='utf-8-sig') as f:
        return [json.loads(line) for line in f if line.strip()]

def load_paper(record):
    path = (ROOT / record['article_path']).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError('article_path must be inside project')
    paper = json.loads(path.read_text(encoding='utf-8-sig'))
    if paper['paper_id'] != record['paper_id']:
        raise ValueError('paper_id mismatch')
    ids = [b['bid'] for b in paper['blocks']]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError('Empty paper or duplicate bid')
    return paper

def format_blocks(blocks):
    return '\n\n'.join(f"[{b['bid']}] page={b.get('page','?')} section={b.get('section','')} kind={b['kind']} {b.get('label','')}\n{b['text']}" for b in blocks)
