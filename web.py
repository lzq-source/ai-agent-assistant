import os

import requests
import streamlit as st

API_URL = os.getenv("AGENT_API_URL", "http://127.0.0.1:8000/agent")

st.set_page_config(page_title="本地办公助手",page_icon="🤖")
st.title("本地办公助手")
st.caption("基于 LangGraph + Ollama. 支持自动选择工具")

if "history" not in st.session_state:
    st.session_state.history = []

for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

question = st.chat_input("请输入问题，例如：现在几点了？")
if question:
    st.session_state.history.append({
        "role": "user",
        "content": question,
    })

    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):
        with st.spinner("思考中..."):
            try:
                resp = requests.post(
                    API_URL,
                    json={"question": question},
                    timeout=120,
                )
                resp.raise_for_status()
                answer = resp.json()["answer"]
            except Exception as exc:
                answer = f"请求失败：{exc}"

        st.write(answer)
    st.session_state.history.append({
        "role": "assistant",
        "content": answer,
    })