"""Reusable lexical index with BM25, character TF-IDF and reciprocal rank fusion."""
import math
import re
from collections import Counter
from dataclasses import dataclass
from core import tokens

@dataclass
class Hit:
    chunk: object
    score: float
    bm25_rank: int | None
    tfidf_rank: int | None

def features(text):
    words=re.findall(r'[a-z0-9]+|[\u4e00-\u9fff]+',text.lower())
    return [g for word in words for g in ([word] if word.isascii() else [word[i:i+2] for i in range(len(word)-1)])]

class EvidenceIndex:
    def __init__(self,chunks):
        self.chunks=list(chunks)
        self.docs=[Counter(tokens(c.text)) for c in self.chunks]
        self.vecs=[Counter(features(c.text)) for c in self.chunks]
        self.n=len(self.docs)
        self.avg=sum(map(lambda d:sum(d.values()),self.docs))/max(self.n,1) or 1
        self.df=Counter(t for d in self.docs for t in d)
        self.vdf=Counter(t for d in self.vecs for t in d)
        self.idf={t:math.log((1+self.n)/(1+df))+1 for t,df in self.vdf.items()}
        self.norms=[math.sqrt(sum((v*self.idf[t])**2 for t,v in d.items())) for d in self.vecs]

    def search(self,query,k=5,mode='hybrid',source=None):
        if mode not in ('bm25','hybrid'): raise ValueError('Unknown retrieval mode')
        q=set(tokens(query)); v=Counter(features(query))
        vn=math.sqrt(sum((count*self.idf.get(t,0))**2 for t,count in v.items()))
        scores=[]; cos=[]
        for i,(c,d,vec) in enumerate(zip(self.chunks,self.docs,self.vecs)):
            if source and c.source!=source: continue
            score=sum(math.log(1+(self.n-self.df[t]+.5)/(self.df[t]+.5))*d[t]*2.5/(d[t]+1.5*(.25+.75*sum(d.values())/self.avg)) for t in q if d[t])
            similarity=sum(count*vec[t]*self.idf.get(t,0)**2 for t,count in v.items())/(vn*self.norms[i]) if vn and self.norms[i] else 0
            if score>0: scores.append((i,score))
            if similarity>0: cos.append((i,similarity))
        scores.sort(key=lambda x:x[1],reverse=True); cos.sort(key=lambda x:x[1],reverse=True)
        br={i:rank for rank,(i,_) in enumerate(scores,1)}
        tr={i:rank for rank,(i,_) in enumerate(cos,1)}
        if mode=='bm25': return [Hit(self.chunks[i],score,br[i],tr.get(i)) for i,score in scores[:k]]
        fused={i:1/(60+br[i]) if i in br else 0 for i in br.keys()|tr.keys()}
        for i,rank in tr.items(): fused[i]+=1/(60+rank)
        order=sorted(fused,key=lambda i:(-fused[i],i))[:k]
        return [Hit(self.chunks[i],fused[i],br.get(i),tr.get(i)) for i in order]
