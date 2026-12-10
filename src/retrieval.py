import math
import re
from collections import Counter

STOP = set('the a an on in of for to by with and is are was were as at from that this which has have only under across its be'.split())

def tokens(text):
    return [t for t in re.findall(r'\d+(?:\.\d+)?|[^\W\d_]+', text.lower()) if t not in STOP]

def analyze_claim(claim):
    terms = list(dict.fromkeys(tokens(claim)))
    numbers = re.findall(r'\d+(?:\.\d+)?\s*%?', claim)
    return {'terms':terms, 'numbers':[n.strip() for n in numbers], 'query':claim}

class BM25:
    def __init__(self, blocks, k1=1.5, b=0.75):
        self.blocks = blocks
        self.docs = [Counter(tokens(' '.join([x.get('section',''), x.get('label',''), x['text']]))) for x in blocks]
        self.lengths = [sum(x.values()) for x in self.docs]
        self.avg = max(sum(self.lengths)/max(len(self.docs),1),1)
        self.df = Counter(t for doc in self.docs for t in doc)
        self.k1, self.b = k1,b
    def rank(self, query):
        terms = set(tokens(query)); n=len(self.docs)
        scores=[]
        for i,doc in enumerate(self.docs):
            denom = self.k1*(1-self.b+self.b*self.lengths[i]/self.avg)
            s=0.0
            for t in terms:
                tf=doc[t]
                if tf:
                    idf=math.log(1+(n-self.df[t]+0.5)/(self.df[t]+0.5))
                    s += idf*tf*(self.k1+1)/(tf+denom)
            scores.append((i,s))
        return sorted(scores,key=lambda x:(-x[1],x[0]))

def select_blocks(blocks, ranking, top_k, max_chars, required=()):
    by_id={b['bid']:i for i,b in enumerate(blocks)}
    ordered=list(dict.fromkeys([by_id[x] for x in required if x in by_id]+[i for i,_ in ranking]))
    selected=[]; total=0
    for i in ordered:
        b=blocks[i]; cost=len(b['text'])+len(str(b.get('section','')))+len(str(b.get('label','')))+100
        if total+cost>max_chars:
            if b['bid'] in required: raise ValueError('Required evidence exceeds context budget')
            continue
        selected.append(b); total+=cost
        if len(selected)>=top_k: break
    return selected
