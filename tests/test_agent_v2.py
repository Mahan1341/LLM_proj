import unittest
from src.agent_v2 import agent_v2, arithmetic, table_rank, ranked_context
from src.paper_loader import read_jsonl, load_paper, ROOT

BLOCKS=[
    {'bid':'b001','kind':'text','section':'Abstract','text':'Method Z has an accuracy range of at most 5 points.'},
    {'bid':'b002','kind':'table','section':'Results','label':'Table 1','text':'Accuracy, %\nModel | Mean [Min, Max]\nZ | 82 [78.1, 86.4]\nQ | 78 [75, 80]'},
    {'bid':'b003','kind':'caption','section':'Results','label':'Table 1','text':'Table 1: Accuracy range for method Z.'},
    {'bid':'b004','kind':'text','section':'Results','text':'Two evaluation settings were tested.'},
]
RECORD={'instance_id':'test','claim':{'text':BLOCKS[0]['text']}}
CONFIG={'top_k':3,'check_k':4,'max_chars':5000,'no_self_check':False}
PAPER={'blocks':BLOCKS}

class FakeClient:
    def __init__(self, evidence='b002'): self.calls=[]; self.evidence=evidence
    def complete(self, system, prompt, stage):
        self.calls.append((stage,prompt))
        return {'instance_id':'test','verdict':'warranted' if self.evidence=='b001' else 'contradicted','confidence':0.9,'predicted_eids':[self.evidence],'issue_tags':[],'rationale_short':'Synthetic test response.'}

class V2Tests(unittest.TestCase):
    def test_exact_decimal_arithmetic(self):
        self.assertEqual(arithmetic(BLOCKS)[0]['difference'],'8.3')
        self.assertEqual(arithmetic(BLOCKS)[1]['difference'],'5')
    def test_no_invented_ranges(self):
        self.assertEqual(arithmetic([{'kind':'table','bid':'b999','text':'A [3, 5]'}]),[])
    def test_table_context(self):
        c=ranked_context(BLOCKS,table_rank(BLOCKS,RECORD['claim']['text']),3,5000)
        self.assertIn('b002',[b['bid'] for b in c])
    def test_agent_two_calls_and_arithmetic(self):
        client=FakeClient(); log={}; r=agent_v2(RECORD,PAPER,client,CONFIG,log)
        self.assertEqual([x[0] for x in client.calls],['verification','self_check'])
        self.assertIn('8.3',client.calls[0][1]); self.assertIn('counterexample',client.calls[1][1])
        self.assertEqual(r['verdict'],'contradicted'); self.assertIn('self_check_raw',log)
    def test_summary_guard(self):
        log={}; r=agent_v2(RECORD,PAPER,FakeClient('b001'),CONFIG,log)
        self.assertEqual(r['verdict'],'insufficient'); self.assertEqual(r['predicted_eids'],[])
        self.assertEqual(log['self_check_raw']['verdict'],'warranted'); self.assertIn('evidence_guard',log)
    def test_invalid_evidence(self):
        with self.assertRaises(ValueError): agent_v2(RECORD,PAPER,FakeClient('b999'),CONFIG,{})
    def test_ablation(self):
        c=FakeClient(); agent_v2(RECORD,PAPER,c,{**CONFIG,'no_self_check':True},{})
        self.assertEqual(len(c.calls),1)
    @unittest.skipUnless((ROOT/'data/development/P49_inputs.jsonl').is_file() and (ROOT/'data/papers/P49.json').is_file(),'P49 development files not present')
    def test_p49_retrieval(self):
        for rec in read_jsonl(ROOT/'data/development/P49_inputs.jsonl'):
            with self.subTest(instance=rec['instance_id']):
                b=load_paper(rec)['blocks']; c=ranked_context(b,table_rank(b,rec['claim']['text']),12,160000)
                self.assertTrue(arithmetic(c)); self.assertTrue(any(x['kind']=='table' for x in c))

if __name__=='__main__': unittest.main()
