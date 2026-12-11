"""Extract the three selected ACL PDFs into the official SciAudit paper schema.

Usage: python scripts/prepare_papers.py (run from repository root or any cwd).
Dependencies: pymupdf==1.26.7, jsonschema.
The table rectangles describe every numbered table, not selected evidence.
Coordinates are PDF points for the exact ACL proceedings versions.
"""
from __future__ import annotations
import argparse
import json
import re
from collections import Counter
from pathlib import Path
import fitz
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
PAPERS = {
    'P26': ('2025.findings-acl.472', 'HellaSwag-Pro: A Large-Scale Bilingual Benchmark for Evaluating the Robustness of LLMs in Commonsense Reasoning', ['Xiaoyuan Li','Moxin Li','Rui Men','Yichang Zhang','Keqin Bao','Wenjie Wang','Fuli Feng','Dayiheng Liu','Junyang Lin'], 35),
    'P49': ('2025.naacl-industry.39', 'SCORE: Systematic COnsistency and Robustness Evaluation for Large Language Models', ['Grigor Nalbandyan','Rima Shahbazyan','Evelina Bakhturina'], 15),
    'P50': ('2025.emnlp-main.1006', 'Flaw or Artifact? Rethinking Prompt Sensitivity in Evaluating LLMs', ['Andong Hua','Kenan Tang','Chenhe Gu','Jindong Gu','Eric Wong','Yao Qin'], 11),
}
# table number, PDF page (1-based), x0, y0, x1, y1
TABLES = {
'P26': [(1,2,70,70,526,435),(2,4,92,330,268,363),(3,6,70,70,525,291),(4,6,70,318,526,456),(5,8,70,269,293,577),(6,19,112,99,483,723),(7,20,90,141,506,680),(8,21,101,70,494,752),(9,22,112,99,483,711),(10,23,101,266,494,556),(11,24,147,199,449,622),(12,25,99,132,497,665),(13,26,121,85,474,711),(14,27,82,218,513,579),(15,28,105,132,490,665),(16,29,89,218,506,579),(17,30,88,138,507,658),(18,31,100,132,495,665),(19,32,86,218,510,579),(20,33,70,103,525,694),(21,34,135,316,461,481)],
'P49': [(1,8,70,342,225,442),(2,8,305,69,501,291),(3,8,305,471,468,599),(4,9,306,101,527,526),(5,10,70,98,292,392),(6,10,306,101,527,526),(7,11,70,101,292,526),(8,12,71,112,532,698),(9,13,71,91,532,663),(10,14,71,91,532,677)],
'P50': [(1,3,320,480,511,569),(2,5,70,69,293,180),(3,5,310,106,520,207),(4,11,77,69,283,170),(5,11,89,276,271,341)],
}
CAP = re.compile(r'^(Table|Figure)\s+(\d+)\s*:', re.I)
HEAD = re.compile(r'^(?:\d+(?:\.\d+)*|[A-Z](?:\.\d+)*)\s+\S')


def center_in(box, rect):
    return rect.contains(fitz.Point((box[0]+box[2])/2, (box[1]+box[3])/2))


def table_text(page, rect):
    # Preserve row order and horizontal gaps. No inferred numbers or cell values.
    words = [w for w in page.get_text('words') if center_in(w, rect)]
    rows = []
    def row_y(w):
        return (w[1]+w[3])/2 - (3.7 if w[4]=='±' else 0)
    for w in sorted(words, key=lambda w: (row_y(w), w[0])):
        y = row_y(w)
        if not rows or abs(y-rows[-1][0]) > 2.2:
            rows.append([y, [w]])
        else:
            rows[-1][1].append(w)
    out = []
    for _, row in rows:
        row.sort(key=lambda w:w[0])
        line, end = '', None
        for w in row:
            if end is not None:
                gap = w[0]-end
                line += ' | ' if gap >= 4 else ' '
            line += w[4]
            end = w[2]
        out.append(line)
    return '\n'.join(out)


def normalize(lines):
    # Keep line breaks: scientific formulae, hyphens and symbols are not rewritten.
    return '\n'.join(s.strip() for s in lines if s.strip()).strip()


def text_events(page, tables):
    """Retain text outside tables; split a PDF block if a table intersects it."""
    events = []
    for b in page.get_text('dict', flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks']:
        if b['type'] != 0:
            continue
        groups, current = [], []
        for line in b.get('lines', []):
            spans = []
            for s in line['spans']:
                if any(center_in(s['bbox'], r) for _, r in tables):
                    continue
                spans.append(s)
            if not spans or not any(s['text'].strip() for s in spans):
                if current: groups.append(current); current=[]
                continue
            value = ''.join(s['text'] for s in spans).strip()
            # A caption can be embedded inside a larger PDF text block.
            is_heading_start = (bool(re.fullmatch(r'(?:\d+(?:\.\d+)*|[A-Z](?:\.\d+)*)', value))
                                or bool(HEAD.match(value))) and all(
                (s['flags'] & 16) and s['size'] >= 10.5 for s in spans if s['text'].strip())
            if (CAP.match(value) or is_heading_start) and current:
                groups.append(current); current=[]
            current.append((value, line['bbox'], spans))
        if current: groups.append(current)
        for group in groups:
            text = normalize([v for v,_,_ in group])
            if not text: continue
            box = fitz.Rect(group[0][1])
            for _, bb, _ in group[1:]: box |= fitz.Rect(bb)
            # Only omit isolated printed page numbers, not scientific numbers.
            if box.y0 > 778 and re.fullmatch(r'\d+', text) and 270 < box.x0 < 310:
                continue
            flat = ' '.join(text.split())
            cap = CAP.match(flat)
            bold = all((s['flags'] & 16) and s['size'] >= 10.5 for _,_,ss in group for s in ss if s['text'].strip())
            heading = flat in ('Abstract','References','Limitations','Acknowledgments','Acknowledgements','Ethical Considerations') or (bold and len(flat)<160 and bool(HEAD.match(flat)))
            kind = 'caption' if cap else 'heading' if heading else 'text'
            label = f'{cap.group(1).title()} {cap.group(2)}' if cap else None
            events.append((box, kind, text, label))
    for number, rect in tables:
        content=table_text(page,rect)
        if not content: raise RuntimeError(f'Empty table {number} on page {page.number+1}')
        events.append((rect,'table',f'Table {number}\n{content}',f'Table {number}'))
    return events


def reading_order(events):
    """Full-width blocks separate two-column reading bands."""
    wide, narrow = [], []
    for event in events:
        r=event[0]
        (wide if r.x0 < 292 and r.x1 > 303 else narrow).append(event)
    wide.sort(key=lambda e:(e[0].y0,e[0].x0))
    def band(seq): return sorted(seq,key=lambda e:(e[0].x0>=298,e[0].y0,e[0].x0))
    out=[]
    for event in wide:
        before=[e for e in narrow if (e[0].y0+e[0].y1)/2 < event[0].y0]
        out.extend(band(before)); narrow=[e for e in narrow if e not in before]; out.append(event)
    out.extend(band(narrow)); return out


def prepare(paper_id, pdf):
    stem,title,authors,expected=PAPERS[paper_id]
    blocks=[]; section='Front matter'; audit=[]
    with fitz.open(pdf) as doc:
        if len(doc)!=expected: raise ValueError(f'{pdf.name}: expected {expected} pages, got {len(doc)}')
        for p in doc:
            number=p.number+1
            if abs(p.rect.width-595.276)>1 or abs(p.rect.height-841.89)>1:
                raise ValueError(f'Unexpected page dimensions: {pdf.name}, page {number}')
            tables=[(n,fitz.Rect(x0,y0,x1,y1)) for n,pn,x0,y0,x1,y1 in TABLES[paper_id] if pn==number]
            events=reading_order(text_events(p,tables))
            for _,kind,text,label in events:
                if kind=='heading': section=' '.join(text.split())
                item={'bid':f'b{len(blocks)+1:03d}','kind':kind,'section':section,'page':number,'text':text}
                if label: item['label']=label
                blocks.append(item)
            audit.append({'page':number,'blocks':len(events),'tables':len(tables)})
    paper={'paper_id':paper_id,'title':title,'source':{'url':f'https://aclanthology.org/{stem}/','authors':authors,'year':2025},'blocks':blocks}
    assert {b['page'] for b in blocks}==set(range(1,expected+1))
    assert len({b['bid'] for b in blocks})==len(blocks)
    assert sum(b['kind']=='table' for b in blocks)==len(TABLES[paper_id])
    return paper,audit


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pdf-dir',type=Path,default=ROOT/'papers')
    ap.add_argument('--output-dir',type=Path,default=ROOT/'data'/'papers')
    ap.add_argument('--schema',type=Path,default=ROOT/'schemas'/'paper.schema.json')
    ap.add_argument('--audit-dir',type=Path,default=ROOT/'logs'/'preparation')
    args=ap.parse_args()
    validator=Draft202012Validator(json.loads(args.schema.read_text(encoding='utf-8')))
    args.output_dir.mkdir(parents=True,exist_ok=True); args.audit_dir.mkdir(parents=True,exist_ok=True)
    for pid,(stem,*_) in PAPERS.items():
        pdf=args.pdf_dir/(stem+'.pdf')
        paper,audit=prepare(pid,pdf); validator.validate(paper)
        (args.output_dir/f'{pid}.json').write_text(json.dumps(paper,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        (args.audit_dir/f'{pid}.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
        counts=Counter(b['kind'] for b in paper['blocks'])
        print(f'{pid}: {len(audit)} pages, {len(paper["blocks"])} blocks, {counts["table"]} tables; schema OK')
    print('Inspect table rows, headings and figures against PDFs before freezing bid IDs.')

if __name__=='__main__': main()
