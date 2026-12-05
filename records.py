# -*- coding: utf-8 -*-
"""课堂记录与导出模块（M4）
- log_qa: 学生提问与人物回答落盘到 data/qa_log.jsonl（本地持久化）
- conversation_md: 导出一段对话为 Markdown
- all_qa_md: 导出全部提问记录为 Markdown
- worksheet_docx: 按人物生成课堂任务单 .docx（课前预习/课堂记录表/课后思考/史实核对）
"""
import datetime
import json
from io import BytesIO
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from personas import PERSONAS, WORKSHEETS

DATA_DIR = Path(__file__).parent / "data"
LOG_FILE = DATA_DIR / "qa_log.jsonl"


# ---------- 记录 ----------
def log_qa(pid: str, question: str, answer: str) -> None:
    """追加一条问答记录（学生提问 + 人物回答）。"""
    DATA_DIR.mkdir(exist_ok=True)
    rec = {
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "persona": pid,
        "name": PERSONAS[pid]["name"],
        "question": question,
        "answer": answer,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load_qa(pid: str | None = None) -> list[dict]:
    """读取全部（或某人物）问答记录。"""
    if not LOG_FILE.exists():
        return []
    out = []
    for line in LOG_FILE.read_text(encoding="utf-8").splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if pid is None or rec.get("persona") == pid:
            out.append(rec)
    return out


# ---------- Markdown 导出 ----------
def conversation_md(pid: str, messages: list[dict]) -> str:
    p = PERSONAS[pid]
    lines = [
        f"# {p['emoji']} 与{p['name']}的对话记录",
        "",
        f"- 人物：{p['name']}（{p['title']}）",
        f"- 导出时间：{datetime.datetime.now():%Y-%m-%d %H:%M}",
        "",
        "---",
        "",
    ]
    for m in messages:
        who = p["name"] if m["role"] == "assistant" else "学生"
        lines.append(f"**{who}：** {m['content']}")
        lines.append("")
    return "\n".join(lines)


def all_qa_md(pid: str | None = None) -> str:
    recs = load_qa(pid)
    scope = PERSONAS[pid]["name"] if pid else "全部人物"
    lines = [
        f"# 📋 课堂提问记录（{scope}）",
        "",
        f"- 导出时间：{datetime.datetime.now():%Y-%m-%d %H:%M}",
        f"- 记录条数：{len(recs)}",
        "",
        "---",
        "",
    ]
    for i, r in enumerate(recs, 1):
        lines += [
            f"## {i}. [{r['time']}] {r['name']}",
            "",
            f"**学生问：** {r['question']}",
            "",
            f"**{r['name']}答：** {r['answer']}",
            "",
        ]
    if not recs:
        lines.append("（暂无记录）")
    return "\n".join(lines)


# ---------- Word 任务单 ----------
def _set_cn_font(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.font.size = Pt(11)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def _add_blank_table(doc: Document, headers: list[str], rows: int) -> None:
    table = doc.add_table(rows=rows + 1, cols=len(headers))
    table.style = "Table Grid"
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for i in range(1, rows + 1):
        table.rows[i].cells[0].text = str(i)
        for j in range(1, len(headers)):
            table.rows[i].cells[j].text = ""
    for row in table.rows:
        row.height = Cm(1.2)


def worksheet_docx(pid: str) -> BytesIO:
    p = PERSONAS[pid]
    ws = WORKSHEETS[pid]
    doc = Document()
    _set_cn_font(doc)

    # 标题
    t = doc.add_heading(ws["title"], level=0)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER

    info = doc.add_paragraph("姓名：__________    班级：__________    日期：__________")
    info.alignment = WD_ALIGN_PARAGRAPH.CENTER

    note = doc.add_paragraph(
        f"使用说明：本任务单配合「历史人物角色扮演 Agent」使用。你可以向{p['name']}"
        f"自由提问，把最想问的问题和人物的回答要点记入下表；课后完成思考题并核对史实。"
    )
    for run in note.runs:
        run.font.size = Pt(9)

    # 一、课前预习
    doc.add_heading("一、课前预习", level=1)
    for i, q in enumerate(ws["pre"], 1):
        doc.add_paragraph(f"{i}. {q}")

    # 二、课堂对话记录
    doc.add_heading("二、课堂对话记录", level=1)
    doc.add_paragraph(f"提示：与{p['name']}对话后，把问答要点整理到下表中。")
    _add_blank_table(doc, ["序号", "我想问的问题", "人物回答要点", "我的追问/疑问"], rows=4)

    # 三、课后思考
    doc.add_heading("三、课后思考", level=1)
    for i, q in enumerate(ws["post"], 1):
        doc.add_paragraph(f"{i}. {q}")
        doc.add_paragraph("答：")
        doc.add_paragraph("")

    # 四、史实核对
    doc.add_heading("四、史实核对", level=1)
    doc.add_paragraph(
        "AI 角色可能记错史实。请就以下问题查阅教材，并在表中记录核对结果："
    )
    table2 = doc.add_table(rows=len(ws["checkpoints"]) + 1, cols=3)
    table2.style = "Table Grid"
    for j, h in enumerate(["问题", "教材说法", "AI 说法是否准确"]):
        cell = table2.rows[0].cells[j]
        cell.text = h
        for run in cell.paragraphs[0].runs:
            run.bold = True
    for i, q in enumerate(ws["checkpoints"], 1):
        table2.rows[i].cells[0].text = q
        table2.rows[i].cells[1].text = ""
        table2.rows[i].cells[2].text = ""
    for row in table2.rows:
        row.height = Cm(1.4)

    # 页脚
    doc.add_paragraph("")
    foot = doc.add_paragraph(
        "本任务单由「历史人物角色扮演 Agent」生成 · 深圳市某某中学历史组（请自行修改）"
    )
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in foot.runs:
        run.font.size = Pt(8)

    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf
