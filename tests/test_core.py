import unittest
from core import Chunk, retrieve, growth, chunk_page
class CoreTests(unittest.TestCase):
    def test_relevant_evidence(self):
        docs=[Chunk('annual',12,'净利润下降由于研发费用增加'),Chunk('annual',2,'公司地址与联系电话')]
        self.assertEqual(retrieve('净利润为什么下降',docs)[0].page,12)
    def test_no_evidence(self):
        self.assertEqual(retrieve('quantum',[Chunk('a',1,'营业收入')]),[])
    def test_rates(self):
        self.assertAlmostEqual(growth(100,120),20)
        self.assertEqual(growth(0,10),None)
        self.assertEqual(growth(-10,-5),50)
    def test_provenance(self):
        chunks=chunk_page('x.pdf',7,'财报'*1000)
        self.assertTrue(all(c.page==7 and c.source=='x.pdf' for c in chunks))
if __name__=='__main__': unittest.main()
