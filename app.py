import io, json
from pathlib import Path
import streamlit as st
from pypdf import PdfReader
from core import Chunk, chunk_page, retrieve, generate, growth

st.set_page_config(page_title="FinEvidence · 财报研究助手",page_icon="📊",layout="wide")
st.title("FinEvidence")
st.caption("财报研究助手 · 原文可追溯 · 计算可复核")
st.info("演示数据为虚构企业的合成材料。无 API 时提供原文检索；配置后才启用 AI 回答。")
with st.sidebar:
    st.header("模型设置")
    base=st.text_input("OpenAI 兼容 API 地址",value="https://api.openai.com/v1")
    model=st.text_input("模型名称",placeholder="填写服务商支持的模型")
    key=st.text_input("API Key",type="password")
    st.caption("密钥仅用于当前会话请求。上传的相关片段会发送给上述服务商。")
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
a,b=st.tabs(['证据问答','指标对比'])
with a:
    question=st.text_input("研究问题",value="为什么收入增长但净利润下降？")
    if st.button("检索并分析",type="primary"):
        evidence=retrieve(question,chunks)
        if not evidence: st.warning("未找到相关材料，无法确认。")
        elif key and model:
            try:
                with st.spinner("正在根据证据生成回答…"):
                    result=generate(question,evidence,base,model,key)
                st.write(result['answer'])
                st.caption('引用材料编号：'+', '.join(map(str,result['citations'])))
                st.warning("引用编号已经校验；引用内容是否支持每项结论仍需人工核对。")
                st.download_button("下载回答 JSON",json.dumps(result,ensure_ascii=False,indent=2),'answer.json')
            except Exception:
                st.error("生成失败：请检查网络、地址、模型、密钥及响应格式。下方仍可查看检索原文。")
        else: st.info("当前为检索模式。配置模型和密钥后可生成带引用的回答。")
        for i,c in enumerate(evidence,1):
            with st.expander(f"[{i}] {c.source} · PDF页序 {c.page}",expanded=True):
                st.text(c.text)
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
