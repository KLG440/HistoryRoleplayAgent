# -*- coding: utf-8 -*-
"""M4 测试：问答记录持久化 + Markdown 导出 + Word 任务单结构"""
import sys
from io import BytesIO
from pathlib import Path

from docx import Document

import records
from personas import PERSONAS, WORKSHEETS

failures = []

# ---------- 1. 问答记录读写 ----------
test_pid = "shangyang"
before = len(records.load_qa())
records.log_qa(test_pid, "（测试）徙木立信，你在赌什么？",
               "（测试）我赌的是秦人肯不肯信一个'令'字。")
after = records.load_qa()
ok1 = len(after) == before + 1 and after[-1]["question"].startswith("（测试）")
print(f"1. log_qa 追加: {'PASS' if ok1 else 'FAIL'} ({before} -> {len(after)})")
if not ok1:
    failures.append("log_qa")

ok2 = len(records.load_qa(test_pid)) >= 1
print(f"2. load_qa 按人物过滤: {'PASS' if ok2 else 'FAIL'}")
if not ok2:
    failures.append("load_qa")

# ---------- 2. Markdown 导出 ----------
conv = [{"role": "assistant", "content": "（测试）开场"},
        {"role": "user", "content": "（测试）学生问"},
        {"role": "assistant", "content": "（测试）人物答"}]
md = records.conversation_md(test_pid, conv)
ok3 = all(k in md for k in ("（测试）开场", "（测试）学生问", "商鞅", "导出时间"))
print(f"3. conversation_md: {'PASS' if ok3 else 'FAIL'}")
if not ok3:
    failures.append("conversation_md")

mda = records.all_qa_md()
ok4 = "课堂提问记录" in mda and "（测试）徙木立信" in mda
print(f"4. all_qa_md: {'PASS' if ok4 else 'FAIL'}")
if not ok4:
    failures.append("all_qa_md")

# ---------- 3. Word 任务单（三个人物都生成） ----------
for pid, p in PERSONAS.items():
    buf = records.worksheet_docx(pid)
    raw = buf.getvalue()
    if not (isinstance(raw, bytes) and len(raw) > 5000):
        failures.append(f"worksheet_{pid}")
        print(f"5. {p['name']} 任务单: FAIL (文件过小/无效)")
        continue
    doc = Document(BytesIO(raw))
    text = "\n".join(par.text for par in doc.paragraphs)
    tables = doc.tables
    ws = WORKSHEETS[pid]
    checks = {
        "标题": ws["title"] in text,
        "课前预习": "一、课前预习" in text and ws["pre"][0][:10] in text,
        "课堂记录表": "二、课堂对话记录" in text and
                      "我想问的问题" in "\n".join(
                          c.text for c in tables[0].rows[0].cells),
        "课后思考": "三、课后思考" in text and ws["post"][0][:10] in text,
        "史实核对表": "四、史实核对" in text and len(tables) == 2,
    }
    ok = all(checks.values())
    print(f"5. {p['name']} 任务单: {'PASS' if ok else 'FAIL'} "
          f"({len(raw)//1024}KB, {len(tables)}表) "
          + ("" if ok else str({k: v for k, v in checks.items() if not v})))
    if not ok:
        failures.append(f"worksheet_{pid}")
    else:
        out = Path(__file__).parent / "data" / f"预览_{p['name']}_课堂任务单.docx"
        out.parent.mkdir(exist_ok=True)
        out.write_bytes(raw)
        print(f"   预览已保存: data/{out.name}")

print("\n总体:", "ALL PASS" if not failures else f"FAIL: {failures}")
sys.exit(0 if not failures else 1)
