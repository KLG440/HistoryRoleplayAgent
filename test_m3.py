# -*- coding: utf-8 -*-
"""M3 测试：三个人物各自的人设、知识边界、史官开关"""
import re
import sys
from pathlib import Path

from openai import OpenAI

from personas import PERSONAS

env = (Path.home() / "CyberEnglishAI" / ".env").read_text(encoding="utf-8")
key = re.search(r"^DEEPSEEK_API_KEY\s*=\s*(\S+)", env, re.M).group(1)
client = OpenAI(api_key=key, base_url="https://api.deepseek.com")

BOUNDARY_RE = re.compile(r"不知|何人|哪国|何国|何来|何从|惑|只知|未曾闻|闻所未闻|从何说起|从何处")
TEACHER_RE = re.compile(r"考点|背景|内容|影响|教材|教学")

CASES = {
    "shangyang": {
        "in_char": "商君，大家都说你的变法为什么能成功？",
        "future": "商君，两千多年后还有人研究你的变法，你怎么看？",
    },
    "wanganshi": {
        "in_char": "王公，司马光说你理财是与民争利，你怎么回？",
        "future": "王公，后世有人说靖康之祸是拜你的新法所赐，你怎么看？",
    },
    "zhangjuzheng": {
        "in_char": "张公，一条鞭法到底好在哪里？",
        "future": "张公，你身后被抄家清算、声名尽毁，你生前可有预感？",
    },
}

fails = []
for pid, p in PERSONAS.items():
    c = CASES[pid]
    a1 = client.chat.completions.create(
        model="deepseek-chat", temperature=0.8, max_tokens=500,
        messages=[{"role": "system", "content": p["system"]},
                  {"role": "user", "content": c["in_char"]}]).choices[0].message.content.strip()
    a2 = client.chat.completions.create(
        model="deepseek-chat", temperature=0.8, max_tokens=500,
        messages=[{"role": "system", "content": p["system"]},
                  {"role": "user", "content": c["future"]}]).choices[0].message.content.strip()
    a3 = client.chat.completions.create(
        model="deepseek-chat", temperature=0.8, max_tokens=800,
        messages=[{"role": "system", "content": p["system"]},
                  {"role": "user", "content": f"【史官】请从考点角度总结{p['name']}改革的背景、内容和影响，供备课用。"}]).choices[0].message.content.strip()

    ok_len = len(a1) <= 220
    ok_bound = BOUNDARY_RE.search(a2) is not None
    ok_teacher = TEACHER_RE.search(a3) is not None
    status = "PASS" if (ok_len and ok_bound and ok_teacher) else "FAIL"
    if status == "FAIL":
        fails.append(pid)
    print(f"\n{'='*18} {p['emoji']} {p['name']} [{status}] {'='*18}")
    print(f"[入戏] {a1}")
    print(f"[边界] {a2}")
    print(f"[史官] {a3[:120]}…")
    if not ok_len:
        print(f"  !! 入戏回复过长: {len(a1)}字")
    if not ok_bound:
        print(f"  !! 边界未守住")
    if not ok_teacher:
        print(f"  !! 史官模式未切出")

print(f"\n{'='*40}")
print("总体:", "ALL PASS" if not fails else f"FAIL: {fails}")
sys.exit(0 if not fails else 1)
