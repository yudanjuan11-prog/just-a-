import unittest
from core import Chunk
from retrieval import EvidenceIndex
class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.index=EvidenceIndex([Chunk('report',2,'经营现金流下降源于应收账款增加'),Chunk('meeting',1,'研发费用增加导致利润下降')])
    def test_filter(self):
        self.assertEqual(self.index.search('利润下降',source='meeting')[0].chunk.source,'meeting')
    def test_empty(self):
        self.assertEqual(EvidenceIndex([]).search('利润'),[])
        self.assertEqual(self.index.search('xyz'),[])
    def test_hybrid(self):
        hit=self.index.search('研发费用')[0]
        self.assertEqual(hit.chunk.source,'meeting')
        self.assertIsNotNone(hit.bm25_rank)
        self.assertIsNotNone(hit.tfidf_rank)
