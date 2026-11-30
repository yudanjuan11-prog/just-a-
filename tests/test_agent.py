import unittest
from core import Chunk
from research_agent.agent import ResearchAgent
class AgentTests(unittest.TestCase):
 def test_multistep(self):
  actions=iter([{'tool':'search','args':{'query':'收入'}},{'tool':'growth','args':{'previous':100,'current':120,'evidence_ids':['E1']}},{'finish':{'answer':'收入变化20%','citations':['E1']}}])
  a=ResearchAgent([Chunk('demo',1,'收入上期100亿元，本期120亿元')],lambda *args:next(actions))
  result=a.run('收入变化')
  self.assertEqual(result['status'],'completed')
  self.assertEqual(result['trace'][1]['result']['change_percent'],20)
 def test_step_limit(self):
  a=ResearchAgent([],lambda *args:{'tool':'shell','args':{}},max_steps=2)
  self.assertEqual(a.run('x')['status'],'step_limit')
 def test_invalid_reference(self):
  a=ResearchAgent([],lambda *args:{'finish':{'answer':'x','citations':['invented']}},max_steps=1)
  self.assertEqual(a.run('x')['status'],'step_limit')
 def test_calculation_requires_evidence(self):
  with self.assertRaises(ValueError): ResearchAgent([]).tool('growth',{'previous':1,'current':2,'evidence_ids':[]})
