"""Optional embedding retrieval with bounded batches and session-owned vector cache."""
import hashlib
import json
import math
import urllib.request
from dataclasses import dataclass


def embed(texts, base_url, model, key):
    vectors=[]
    for start in range(0,len(texts),32):
        batch=texts[start:start+32]
        request=urllib.request.Request(base_url.rstrip('/')+'/embeddings',data=json.dumps({'model':model,'input':batch}).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+key})
        with urllib.request.urlopen(request,timeout=60) as response:
            data=json.load(response)['data']
        data=sorted(data,key=lambda row:row['index'])
        if [row['index'] for row in data]!=list(range(len(batch))):
            raise ValueError('Embedding response indices mismatch')
        for row in data:
            vector=row['embedding']
            if not vector or any(type(x) not in (float,int) or not math.isfinite(x) for x in vector):
                raise ValueError('Invalid embedding vector')
            norm=math.sqrt(sum(x*x for x in vector))
            if not norm: raise ValueError('Zero embedding vector')
            vectors.append([x/norm for x in vector])
    if vectors and len({len(v) for v in vectors})!=1:
        raise ValueError('Embedding dimensions mismatch')
    return vectors


def fingerprint(chunks,base_url,model):
    body=[(c.source,c.page,c.text) for c in chunks]
    return hashlib.sha256(json.dumps([base_url,model,body],ensure_ascii=False).encode()).hexdigest()

@dataclass
class SemanticHit:
    chunk: object
    score: float
    bm25_rank: int | None
    tfidf_rank: int | None
    semantic_rank: int


def semantic_search(index,query,vectors,query_vector,k=5,source=None,threshold=.2):
    if len(vectors)!=len(index.chunks): raise ValueError('Index size mismatch')
    if any(len(v)!=len(query_vector) for v in vectors): raise ValueError('Query dimension mismatch')
    ranked=[]
    for i,(chunk,vector) in enumerate(zip(index.chunks,vectors)):
        if source and chunk.source!=source: continue
        score=sum(a*b for a,b in zip(vector,query_vector))
        if score>=threshold: ranked.append((i,score))
    ranked.sort(key=lambda pair:pair[1],reverse=True)
    # Fuse semantic candidates with lexical ranking. Thresholded-out semantic
    # candidates are excluded to support an explicit no-match outcome.
    lexical=index.search(query,len(index.chunks),'hybrid',source)
    positions={(h.chunk.source,h.chunk.page,h.chunk.text):i for i,h in enumerate(lexical,1)}
    results=[]
    for rank,(i,_) in enumerate(ranked,1):
        chunk=index.chunks[i]
        lr=positions.get((chunk.source,chunk.page,chunk.text))
        score=1/(60+rank)+(1/(60+lr) if lr else 0)
        results.append(SemanticHit(chunk,score,None,None,rank))
    return sorted(results,key=lambda h:h.score,reverse=True)[:k]
