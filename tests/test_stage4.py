import unittest
from src.agent import agent
from src.baseline import baseline
from src.retrieval import BM25, analyze_claim
from src.validation import validate_prediction

BLOCKS=[{'bid':'b001','kind':'text','text':'The study uses Dataset A.'}, {'bid':'b002','kind':'table','text':'Dataset A: method Z accuracy 82.0%.','label':'Table 1'},{'bid':'b003','kind':'text','text':'Other dataset, unrelated.'}]
PAPER={'paper_id':'synthetic','title':'Synthetic test only','blocks':BLOCKS}
RECORD={'instance_id':'test_01','paper_id':'synthetic','claim':{'text':'Method Z reaches 82.0% accuracy on Dataset A.'}}
CONFIG={'top_k':2,'check_k':3,'max_chars':5000,'no_self_check':False}
class FakeClient:
    def __init__(self): self.calls=[]
    def complete(self,system,prompt,stage):
        self.calls.append(stage)
        return {'instance_id':'test_01','verdict':'warranted','confidence':0.9,'predicted_eids':['b002'],'issue_tags':[],'rationale_short':'Synthetic table agrees.'}
class Stage4(unittest.TestCase):
    def test_bm25(self): self.assertEqual(BM25(BLOCKS).rank(RECORD['claim']['text'])[0][0],1)
    def test_numbers(self): self.assertIn('82.0%',analyze_claim(RECORD['claim']['text'])['numbers'])
    def test_baseline(self):
        c=FakeClient(); log={}; r=baseline(RECORD,PAPER,c,CONFIG,log); self.assertEqual(c.calls,['baseline']); self.assertEqual(r['predicted_eids'],['b002']); self.assertEqual(log['context_strategy'],'full_article')
    def test_agent(self):
        c=FakeClient(); log={}; agent(RECORD,PAPER,c,CONFIG,log); self.assertEqual(c.calls,['verification','self_check']); self.assertIn('retrieval_ranking',log); self.assertIn('changes',log)
    def test_ablation(self):
        c=FakeClient(); agent(RECORD,PAPER,c,{**CONFIG,'no_self_check':True},{}); self.assertEqual(c.calls,['verification'])
    def test_invalid_bid(self):
        r=FakeClient().complete('','','test'); r['predicted_eids']=['b999'];
        with self.assertRaises(ValueError): validate_prediction(r,'test_01',BLOCKS)
if __name__=='__main__': unittest.main()
