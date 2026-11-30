import io, json, time
from pathlib import Path
import streamlit as st
from pypdf import PdfReader
from retrieval import EvidenceIndex
from semantic import embed, fingerprint, semantic_search
from research import make_run, markdown_report
from core import Chunk, chunk_page, retrieve, generate, growth

st.set_page_config(page_title="FinEvidence · 财报研究助手",page_icon="📊",layout="wide")
st.title("FinEvidence")
st.markdown("### 从财务问题，到可核对的证据")
st.caption("财报研究助手 · 原文可追溯 · 计算可复核")
st.info("演示数据为虚构企业的合成材料。无 API 时提供原文检索；配置后才启用 AI 回答。")
with st.sidebar:
    st.header("模型设置")
    base=st.text_input("OpenAI 兼容 API 地址",value="https://api.openai.com/v1")
    model=st.text_input("模型名称",placeholder="填写服务商支持的模型")
    key=st.text_input("API Key",type="password")
    st.caption("密钥仅用于当前会话请求。上传的相关片段会发送给上述服务商。")
    st.header("可选语义检索")
    embedding_model=st.text_input("Embedding 模型",placeholder="服务商支持的向量模型")
    enable_semantic=st.checkbox("启用语义向量检索",value=False)
    threshold=st.slider("语义相似度门槛",0.0,1.0,0.2,0.05)
    st.caption("启用后会将全部材料文本发送至当前 API 服务商建立向量；会产生额外费用。向量只缓存在当前会话。")
    st.header("研究材料")
    uploads=st.file_uploader("上传 PDF 或 UTF-8 TXT",type=['pdf','txt'],accept_multiple_files=True)
    demo=st.checkbox("加载虚构示例材料",value=True)
chunks=[]
if demo:
    for row in json.loads((Path(__file__).parent/'sample_data/demo.json').read_text()):
        chunks.extend(chunk_page(row['source'],row['page'],row['text']))
for f in uploads:
    if f.size>20*1024*1024:
        st.warning(f"{f.name} 超过20MB，已跳过"); continue
    try:
        if f.name.lower().endswith('.pdf'):
            reader=PdfReader(io.BytesIO(f.getvalue()))
            if len(reader.pages)>300:
                st.warning(f"{f.name} 超过300页，已跳过"); continue
            for i,page in enumerate(reader.pages,1):
                chunks.extend(chunk_page(f.name,i,page.extract_text() or ''))
        else: chunks.extend(chunk_page(f.name,1,f.getvalue().decode('utf-8-sig')))
    except Exception:
        st.warning(f"无法解析 {f.name}，请检查编码或PDF是否加密。")
st.caption(f"已加载 {len(chunks)} 个文本片段。PDF页码采用文件页序；扫描件需要先进行OCR。")
def build_index(rows):
    return EvidenceIndex([Chunk(*row) for row in rows])
index=build_index(tuple((c.source,c.page,c.text) for c in chunks))
c1,c2,c3=st.columns(3)
c1.metric("材料来源",len(set(c.source for c in chunks)))
c2.metric("证据片段",len(chunks))
c3.metric("检索方案","BM25 + TF-IDF")
a,b,lab,history=st.tabs(['证据问答','指标对比','检索实验室','研究记录'])
with a:
    col1,col2,col3=st.columns(3)
    mode=col1.selectbox("检索策略",['hybrid','bm25'])
    topk=col2.slider("证据数量",1,10,5)
    selected=col3.selectbox("材料范围",['全部']+sorted(set(c.source for c in chunks)))
    question=st.text_input("研究问题",value="为什么收入增长但净利润下降？")
    if st.button("检索并分析",type="primary"):
        started=time.perf_counter()
        answer=None
        source=None if selected=='全部' else selected
        if enable_semantic:
            try:
                if not key or not embedding_model: raise ValueError("请配置密钥和Embedding模型")
                if not chunks: raise ValueError("请先加载材料")
                cache_id=fingerprint(chunks,base,embedding_model)
                cached=st.session_state.get('vectors')
                if not cached or cached['id']!=cache_id:
                    with st.spinner("正在建立语义索引…"):
                        cached={'id':cache_id,'data':embed([c.text for c in chunks],base,embedding_model,key)}
                    st.session_state['vectors']=cached
                qvector=embed([question],base,embedding_model,key)[0]
                hits=semantic_search(index,question,cached['data'],qvector,topk,source,threshold)
            except Exception:
                st.error("语义检索失败，请检查配置和模型兼容性。本次未执行生成。")
                st.stop()
        else:
            hits=index.search(question,topk,mode,source)
        evidence=[h.chunk for h in hits]
        st.caption(f"检索耗时 {(time.perf_counter()-started)*1000:.1f} ms · {len(hits)} 条证据")
        if not evidence: st.warning("未找到相关材料，无法确认。")
        elif key and model:
            try:
                with st.spinner("正在根据证据生成回答…"):
                    result=generate(question,evidence,base,model,key)
                answer=result
                st.write(result['answer'])
                st.caption('引用材料编号：'+', '.join(map(str,result['citations'])))
                st.warning("引用编号已经校验；引用内容是否支持每项结论仍需人工核对。")
                st.download_button("下载回答 JSON",json.dumps(result,ensure_ascii=False,indent=2),'answer.json')
            except Exception:
                st.error("生成失败：请检查网络、地址、模型、密钥及响应格式。下方仍可查看检索原文。")
        else: st.info("当前为检索模式。配置模型和密钥后可生成带引用的回答。")
        for i,c in enumerate(evidence,1):
            with st.expander(f"[{i}] {c.source} · PDF页序 {c.page}",expanded=True):
                st.caption(f"排序分数 {hits[i-1].score:.4f} · BM25 排名 {hits[i-1].bm25_rank} · TF-IDF 排名 {hits[i-1].tfidf_rank}")
                st.text(c.text)
        run=make_run(question,'semantic+hybrid' if enable_semantic else mode,hits,(time.perf_counter()-started)*1000,answer)
        st.session_state.setdefault('research_runs',[]).append(run)
        st.session_state['research_runs']=st.session_state['research_runs'][-20:]
        if hits:
            export=[{'source':h.chunk.source,'page':h.chunk.page,'text':h.chunk.text,'score':h.score} for h in hits]
            st.download_button("导出证据包",json.dumps(export,ensure_ascii=False,indent=2),'evidence.json')
with b:
    st.write("手工录入并核对原始指标，代码计算变化率。请确保两期币种、单位和会计口径一致。")
    metric=st.selectbox("指标",['营业收入','归母净利润','经营活动现金流净额'])
    unit=st.text_input("单位",value="亿元")
    x,y=st.columns(2)
    previous=x.number_input("上期",value=100.0)
    current=y.number_input("本期",value=120.0)
    value=growth(previous,current)
    st.metric(metric,f"{current:,.2f} {unit}")
    if value is None: st.warning("上期为0，变化率不定义。")
    else: st.write(f"变化率：{value:+.2f}%")
    st.caption("公式：(本期 − 上期) / |上期| × 100%。上期为负时仅表示相对变化，不解释为常规同比增长。")
    st.bar_chart({'期间':['上期','本期'],'数值':[previous,current]},x='期间',y='数值')

with lab:
    st.write("对比 BM25 与字符二元组 TF-IDF 的 RRF 融合。两路均为词法检索，可选语义向量模式在证据问答中启用，此处评测仅比较离线词法策略。")
    st.caption("内置5题、3条合成材料，仅用于回归演示，不能代表真实财报表现。")
    if st.button("运行内置检索评测"):
        from evaluate import evaluate
        rows=json.loads((Path(__file__).parent/'sample_data/demo.json').read_text())
        cases=json.loads((Path(__file__).parent/'sample_data/eval.json').read_text())
        experiment=EvidenceIndex([Chunk(**r) for r in rows])
        report=[evaluate(experiment,cases,mode=m) for m in ['bm25','hybrid']]
        st.dataframe(report,width='stretch')
        st.download_button("下载评测报告",json.dumps(report,indent=2),'evaluation.json')

with history:
    runs=st.session_state.get('research_runs',[])
    st.caption("仅保留当前会话最近20次研究。记录不包含API密钥；导出的报告包含检索原文。")
    if not runs: st.info("完成一次检索后，研究记录会出现在这里。")
    for n,run in reversed(list(enumerate(runs))):
        with st.expander(f"{n+1}. {run['question']}"):
            st.write(run['created_at'])
            st.download_button("下载研究报告",markdown_report(run),f'research-{n+1}.md',key=f'md-{n}')
            st.download_button("下载复核数据",json.dumps(run,ensure_ascii=False,indent=2),f'research-{n+1}.json',key=f'json-{n}')
