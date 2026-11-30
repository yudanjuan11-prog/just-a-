import unittest
from unittest.mock import patch
from io import BytesIO
from core import Chunk
from retrieval import EvidenceIndex
from semantic import embed,semantic_search,fingerprint
from research import make_run,markdown_report
class SemanticTests(unittest.TestCase):
    def test_normalization(self):
        with patch('urllib.request.urlopen',return_value=BytesIO(b'{"data":[{"index":0,"embedding":[3,4]}]}')):
            self.assertEqual(embed(['x'],'https://example.test','m','secret'),[[.6,.8]])
    def test_dimension_guard(self):
        index=EvidenceIndex([Chunk('a',1,'profit')])
        with self.assertRaises(ValueError): semantic_search(index,'q',[[1,0]],[1])
    def test_threshold(self):
        index=EvidenceIndex([Chunk('a',1,'profit')])
        self.assertEqual(semantic_search(index,'q',[[1,0]],[0,1],threshold=.5),[])
    def test_report(self):
        index=EvidenceIndex([Chunk('a',1,'profit')])
        run=make_run('profit','hybrid',index.search('profit'),2)
        self.assertIn('profit',markdown_report(run))
        self.assertEqual(run['evidence'][0]['id'],make_run('q','x',index.search('profit'),3)['evidence'][0]['id'])
    def test_cache_identity(self):
        self.assertNotEqual(fingerprint([], 'url','m1'),fingerprint([], 'url','m2'))
