# -*- coding: utf-8 -*-
"""历史人物角色扮演 Agent — 高中历史教学
Streamlit | M6: 多人物 + 对话 + 史官开关 + 语音 + 任务单/记录 + 费用控制 + 多模型提供方
模型：DeepSeek（付费·约半分/次）/ 智谱 GLM-4.7-Flash（免费）/ 本地 Ollama（免费离线）
启动: streamlit run app.py
"""
import os
import re
import socket
from pathlib import Path

import streamlit as st
from openai import OpenAI

from personas import PERSONAS
from records import all_qa_md, conversation_md, load_qa, log_qa, worksheet_docx
from usage import add_usage, estimate_cost, today_usage
from voice import speak_button

# ---------- 页面配置 ----------
st.set_page_config(
    page_title="历史人物 · 角色扮演 Agent",
    page_icon="🎭",
    layout="centered",
)

# ---------- 云部署密码门禁（可选） ----------
def get_secret(name: str) -> str:
    """优先级：Streamlit Secrets → 环境变量 → 本地 .env 文件"""
    try:
        v = st.secrets.get(name)
        if v:
            return str(v)
    except Exception:
        pass
    v = os.environ.get(name)
    if v:
        return v
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        m = re.search(rf"^{name}\s*=\s*(\S+)",
                      env_file.read_text(encoding="utf-8"), re.M)
        if m:
            return m.group(1)
    return ""


APP_PASSWORD = get_secret("APP_PASSWORD")
if APP_PASSWORD and not st.session_state.get("authed"):
    st.title("🔐 历史人物课堂")
    pw = st.text_input("访问密码 / Password", type="password")
    if pw and pw == APP_PASSWORD:
        st.session_state["authed"] = True
        st.rerun()
    elif pw:
        st.error("密码不正确 / Wrong password")
    st.stop()

# ---------- API Keys：环境变量 → 本地 .env → CyberEnglishAI/.env ----------
def load_key(env_name: str) -> str:
    val = os.environ.get(env_name)
    if val:
        return val
    for candidate in (Path(__file__).parent / ".env",
                      Path.home() / "CyberEnglishAI" / ".env"):
        if candidate.exists():
            m = re.search(rf"^{env_name}\s*=\s*(\S+)",
                          candidate.read_text(encoding="utf-8"), re.M)
            if m:
                return m.group(1)
    return ""

DEEPSEEK_KEY = load_key("DEEPSEEK_API_KEY")
ZHIPU_KEY = load_key("ZHIPU_API_KEY")

# ---------- 模型提供方 ----------
OLLAMA_URL = "http://localhost:11434/v1"


def ollama_available() -> bool:
    """本机能否连上 Ollama（云端部署时恒为 False）。"""
    try:
        with socket.create_connection(("127.0.0.1", 11434), timeout=0.4):
            return True
    except OSError:
        return False


PROVIDERS = {
    "deepseek": {
        "label": "DeepSeek（云端·约0.05分/次）",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
        "key": None,              # 运行时填充
        "paid": True,
        "env": "DEEPSEEK_API_KEY",
    },
    "zhipu": {
        "label": "智谱 GLM-4.7-Flash（云端·免费）",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4.7-flash",
        "key": None,
        "paid": False,
        "env": "ZHIPU_API_KEY",
        "extra_body": {"thinking": {"type": "disabled"}},
    },
}
PROVIDERS["deepseek"]["key"] = DEEPSEEK_KEY
PROVIDERS["zhipu"]["key"] = ZHIPU_KEY

if ollama_available():
    PROVIDERS["ollama"] = {
        "label": "本地 Ollama qwen2.5:3b（免费离线）",
        "base_url": OLLAMA_URL,
        "model": "qwen2.5:3b",
        "key": "ollama",
        "paid": False,
        "env": None,
    }

# ---------- 会话状态 ----------
if "persona" not in st.session_state:
    st.session_state.persona = "shangyang"
if "conversations" not in st.session_state:
    st.session_state.conversations = {}


def get_conv(pid: str) -> list:
    """获取（或初始化）某个人物的对话记录。"""
    convs = st.session_state.conversations
    if pid not in convs:
        convs[pid] = [{"role": "assistant",
                       "content": PERSONAS[pid]["opening"]}]
    return convs[pid]


# ---------- 侧边栏 ----------
with st.sidebar:
    st.header("🎭 历史人物 · 角色扮演")
    st.caption("高中历史课堂 | History Role-play Agents")

    sel = st.radio(
        "选择人物 / Choose a figure",
        list(PERSONAS.keys()),
        format_func=lambda p: f"{PERSONAS[p]['emoji']} {PERSONAS[p]['name']}"
                              f"（{PERSONAS[p]['title']}）",
        label_visibility="collapsed",
    )
    if sel != st.session_state.persona:
        st.session_state.persona = sel
        st.rerun()

    persona = PERSONAS[st.session_state.persona]
    messages = get_conv(st.session_state.persona)

    st.divider()

    # ---------- 模型与预算 ----------
    with st.expander("⚙️ 模型与预算 / Cost", expanded=False):
        prov_key = st.radio(
            "模型 / Provider",
            list(PROVIDERS.keys()),
            format_func=lambda k: PROVIDERS[k]["label"],
            label_visibility="collapsed",
        )
        provider = PROVIDERS[prov_key]
        if provider["paid"]:
            budget = st.number_input("每日预算上限（元，0 = 不限）",
                                     min_value=0.0, max_value=100.0,
                                     value=1.0, step=0.5)
            tu = today_usage()
            st.caption(f"今日已用 **¥{tu['cost']:.4f}**"
                       f"（{tu['turns']} 次问答）")
        else:
            budget = 0.0
            st.caption("免费模型，无费用 / Free tier, no cost")
        if not ollama_available():
            st.caption("☁️ 云端模式：本地模型仅在老师电脑上运行时可用")

    st.divider()
    st.markdown(
        f"**{persona['emoji']} {persona['name']}** · {persona['title']}\n\n"
        "🧑‍🏫 **教师开关**：消息以 `【史官】` 开头，"
        "即切换为教研员模式讲解考点；"
        "之后正常提问即回到角色。\n\n"
        "🔊 **语音朗读**：点击消息下方 `播放 / Play` 按钮，"
        "让人物开口（浏览器本地语音）。\n\n"
        "⚠️ AI 可能记错史实，重要史实以教材为准。"
    )

    with st.expander("📋 课堂工具 / Downloads"):
        st.download_button(
            "⬇️ 本人物对话记录 (.md)",
            data=conversation_md(st.session_state.persona, messages),
            file_name=f"{persona['name']}_对话记录.md",
            mime="text/markdown",
            use_container_width=True,
        )
        st.download_button(
            "📄 课堂任务单 (.docx)",
            data=worksheet_docx(st.session_state.persona),
            file_name=f"{persona['name']}_课堂任务单.docx",
            mime="application/vnd.openxmlformats-officedocument"
                 ".wordprocessingml.document",
            use_container_width=True,
        )
        st.download_button(
            "🗂️ 全部提问记录 (.md)",
            data=all_qa_md(),
            file_name="课堂提问记录.md",
            mime="text/markdown",
            use_container_width=True,
        )
        st.caption(f"已记录 {len(load_qa())} 组问答（全部人物），"
                   f"保存在 data/qa_log.jsonl")

    if st.button("🔄 重新开始本对话", use_container_width=True):
        st.session_state.conversations[st.session_state.persona] = [
            {"role": "assistant", "content": persona["opening"]}
        ]
        st.rerun()

# ---------- 历史消息渲染 ----------
for i, msg in enumerate(messages):
    avatar = persona["emoji"] if msg["role"] == "assistant" else "🧑‍🎓"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])
        if msg["role"] == "assistant":
            speak_button(msg["content"],
                         key=f"speak-{st.session_state.persona}-{i}")

# ---------- 输入与回复（流式） ----------
if user_input := st.chat_input(f"向{persona['name']}提问… (Ask {persona['en']})"):
    messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(user_input)

    # 前置检查：key / 预算
    blocked = None
    if provider["env"] and not provider["key"]:
        blocked = (f"⚠️ 未配置 {provider['env']}。请在本机 .env 或云端 "
                   f"Secrets 中添加后刷新。")
    elif provider["paid"] and budget > 0 and today_usage()["cost"] >= budget:
        blocked = (f"⚠️ 今日云端预算 ¥{budget:.2f} 已用完。"
                   f"可以切到免费模型，或明天再来～")
    if blocked:
        messages.append({"role": "assistant", "content": blocked})
        with st.chat_message("assistant", avatar=persona["emoji"]):
            st.markdown(blocked)
        st.stop()

    client = OpenAI(api_key=provider["key"], base_url=provider["base_url"])
    model_kwargs = ({"stream_options": {"include_usage": True}}
                    if prov_key == "deepseek" else {})
    if provider.get("extra_body"):
        model_kwargs["extra_body"] = provider["extra_body"]

    with st.chat_message("assistant", avatar=persona["emoji"]):
        try:
            stream = client.chat.completions.create(
                model=provider["model"],
                messages=[{"role": "system", "content": persona["system"]}]
                + messages,
                temperature=0.8,
                max_tokens=800,
                stream=True,
                **model_kwargs,
            )
            usage_box = {}

            def text_gen():
                for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta.content:
                        yield chunk.choices[0].delta.content
                    if getattr(chunk, "usage", None):
                        usage_box["u"] = chunk.usage

            reply = st.write_stream(text_gen())
            speak_button(reply, key=f"speak-final-{st.session_state.persona}"
                                    f"-{len(messages)}")
        except Exception as e:
            reply = f"⚠️ 调用失败：{type(e).__name__}（{str(e)[:80]}）"
            st.markdown(reply)

    messages.append({"role": "assistant", "content": reply})
    log_qa(st.session_state.persona, user_input, reply)

    if prov_key == "deepseek" and "u" in usage_box:
        u = usage_box["u"]
        cost = estimate_cost(u.prompt_tokens, u.completion_tokens,
                             getattr(u, "prompt_cache_hit_tokens", 0) or 0)
        add_usage(cost)
        st.caption(f"本次约 ¥{cost:.4f} · 今日累计 "
                   f"¥{today_usage()['cost']:.4f}")
    elif not provider["paid"]:
        st.caption("☁️ 免费模型 · 本次 ¥0")
