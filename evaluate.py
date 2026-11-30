"""Reproducible retrieval evaluation; no LLM or external API required."""
import json
from pathlib import Path
from core import Chunk
from retrieval import EvidenceIndex

def evaluate(index,cases,k=2,mode='hybrid'):
    recall=[]; rr=[]
    for case in cases:
        hits=index.search(case['question'],k,mode)
        relevant=set(case['relevant'])
        found=[f'{h.chunk.source}:{h.chunk.page}' for h in hits]
        recall.append(len(set(found)&relevant)/len(relevant))
        rr.append(next((1/i for i,key in enumerate(found,1) if key in relevant),0))
    return {'mode':mode,'questions':len(cases),'k':k,'recall_at_k':sum(recall)/len(cases),'mrr_at_k':sum(rr)/len(cases)}

if __name__=='__main__':
    root=Path(__file__).parent
    docs=[Chunk(**row) for row in json.loads((root/'sample_data/demo.json').read_text())]
    cases=json.loads((root/'sample_data/eval.json').read_text())
    print(json.dumps([evaluate(EvidenceIndex(docs),cases,mode=m) for m in ['bm25','hybrid']],ensure_ascii=False,indent=2))
