"""Portable research runs with deterministic evidence identifiers."""
import hashlib
from datetime import datetime,timezone

def evidence_id(chunk):
    return hashlib.sha256(f'{chunk.source}\0{chunk.page}\0{chunk.text}'.encode()).hexdigest()[:16]

def make_run(question,mode,hits,elapsed_ms,answer=None):
    return {'schema_version':1,'created_at':datetime.now(timezone.utc).isoformat(),
            'question':question,'retrieval_mode':mode,'elapsed_ms':round(elapsed_ms,2),
            'answer':answer,'evidence':[{'id':evidence_id(h.chunk),'source':h.chunk.source,'page':h.chunk.page,'text':h.chunk.text,'score':h.score} for h in hits]}

def markdown_report(run):
    lines=['# 研究记录',run['question'],f"检索：{run['retrieval_mode']} · {run['elapsed_ms']} ms"]
    if run['answer']: lines.extend(['## 回答',run['answer']['answer']])
    lines.append('## 原文证据')
    for i,e in enumerate(run['evidence'],1):
        lines.extend([f"### [{i}] {e['source']} · 页序 {e['page']}",f"证据ID：{e['id']}",e['text']])
    return '\n\n'.join(lines)
