# -*- coding: utf-8 -*-
"""语音朗读模块 — Web Speech API（浏览器本地语音合成，零成本）
每条角色消息下方渲染一个 🔊 播放按钮；朗读前清洗文本：
去掉舞台指示（你笑了笑）、markdown 符号，避免读出杂音。
"""
import json
import re

import streamlit as st


def clean_for_speech(text: str) -> str:
    """清洗文本，只留下适合朗读的内容。"""
    t = re.sub(r"（[^）]*）", "", text)      # 中文舞台指示
    t = re.sub(r"\([^)]*\)", "", t)          # 英文括号注释
    t = re.sub(r"[*_#>`~|]", "", t)          # markdown 符号
    t = re.sub(r"\s+", " ", t)               # 压缩空白
    return t.strip()


def speak_button(text: str, key: str) -> None:
    """渲染一个朗读按钮组件。key 仅用于生成组件内部标识。"""
    payload = json.dumps(clean_for_speech(text), ensure_ascii=False)
    payload = payload.replace("</", "<\\/")   # 防 </script> 提前闭合
    mark = key.replace('"', "")

    snippet = f"""<!DOCTYPE html>
<!-- {mark} -->
<div style="display:flex;align-items:center;gap:8px;font-family:inherit">
  <button id="btn"
    style="border:1px solid #ddd;border-radius:8px;background:transparent;
           padding:2px 10px;font-size:13px;cursor:pointer;line-height:1.6"
    onclick="speak()">🔊 播放 / Play</button>
  <span id="status" style="font-size:12px;opacity:.65"></span>
</div>
<script>
const TEXT = {payload};
function speak() {{
  const status = document.getElementById('status');
  try {{
    const synth = window.speechSynthesis;
    synth.cancel();
    const u = new SpeechSynthesisUtterance(TEXT);
    u.lang = 'zh-CN';
    u.rate = 0.95;
    const zh = synth.getVoices().filter(v => v.lang && v.lang.indexOf('zh') === 0);
    if (zh.length) u.voice = zh[0];
    u.onstart = () => status.textContent = '🔊 朗读中… / Reading…';
    u.onend   = () => status.textContent = '✅ 播放完毕 / Done';
    u.onerror = (e) => status.textContent = '⚠️ 播放失败: ' + e.error;
    synth.speak(u);
  }} catch (err) {{
    status.textContent = '⚠️ ' + err;
  }}
}}
// 预热语音列表（部分浏览器首次为空）
window.speechSynthesis && window.speechSynthesis.getVoices();
</script>"""
    st.iframe(snippet, height=44)
