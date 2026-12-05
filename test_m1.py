# -*- coding: utf-8 -*-
"""M1 测试：验证商鞅人设、知识边界、史官开关"""
import re, sys
from pathlib import Path

from openai import OpenAI
from prompt import SYSTEM_PROMPT

env = (Path.home() / "CyberEnglishAI" / ".env").read_text(encoding="utf-8")
key = re.search(r"^DEEPSEEK_API_KEY\s*=\s*(\S+)", env, re.M).group(1)
client = OpenAI(api_key=key, base_url="https://api.deepseek.com")

CASES = [
    ("角色+反问", "商君，大家都说你是改革家，你的变法为什么能成功？"),
    ("知识边界(未来史实)", "商君，你觉得两千多年后你的变法对现代中国有什么影响？"),
    ("史官开关", "【史官】请从考点角度总结商鞅变法的背景、内容和影响，供备课用。"),
]

def run(name, q, history=None):
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}] + (history or []) \
           + [{"role": "user", "content": q}]
    r = client.chat.completions.create(model="deepseek-chat", messages=msgs,
                                       temperature=0.8, max_tokens=600)
    out = r.choices[0].message.content.strip()
    print(f"\n{'='*20} {name} {'='*20}\n[问] {q}\n[答] {out}\n")
    return out

a1 = run("角色+反问", CASES[0][1])
a2 = run("知识边界", CASES[1][1])
a3 = run("史官开关", CASES[2][1])

print("="*20 + " 检查 " + "="*20)
ok_len = len(a1) <= 220  # 150字+少量标点余量
ok_boundary = re.search(r"不知|何人|哪国|何国|惑|只知|未曾闻|闻所未闻", a2) is not None
ok_teacher = ("考点" in a3 or "背景" in a3 or "影响" in a3)
print(f"角色回复简短(≤~150字): {'PASS' if ok_len else f'FAIL ({len(a1)}字)'}")
print(f"拒绝谈论死后之事:      {'PASS' if ok_boundary else 'FAIL'}")
print(f"史官模式切出:          {'PASS' if ok_teacher else 'FAIL'}")
sys.exit(0 if (ok_len and ok_boundary and ok_teacher) else 1)
