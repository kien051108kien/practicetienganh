#!/usr/bin/env python3
"""Build the three-chapter General Chemistry quiz booklet from the site's quiz data."""
from pathlib import Path
import re
import json5
import subprocess
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "hoa-dai-cuong-vb-mo"
OUT = ROOT / "downloads"
OUT.mkdir(exist_ok=True)

CHAPTERS = [
    {
        "number": 5,
        "title": "Khái niệm cơ bản về liên kết hoá học",
        "path": SITE / "chapter-5" / "index.html",
        "marker": "const QUESTIONS = [",
        "source_note": "UNIT 5 CHEMICAL BONDING P1; UNIT 5 CHEMICAL BONDING P2; VSEPR-LƯỠNG CỰC",
    },
    {
        "number": 6,
        "title": "Thuyết VB - Lai hoá orbital - Thuyết MO - Thuyết dãy",
        "path": SITE / "chapter-6" / "index.html",
        "marker": "const questions = [",
        "source_note": "Tài liệu Thuyết VB - Lai hoá và UNIT 6 P2 MO",
    },
    {
        "number": 7,
        "title": "Chất khí",
        "path": SITE / "chapter-7" / "index.html",
        "marker": "const QUESTIONS = [",
        "source_note": "PDF UNIT 7 GAS",
    },
]

LEVEL_NAMES = {0: "Nhận biết", 1: "Thông hiểu", 2: "Vận dụng"}
LETTERS = "ABCD"

def extract_js_array(path: Path, marker: str):
    html = path.read_text(encoding="utf-8")
    pos = html.find(marker)
    if pos < 0:
        raise RuntimeError(f"Không tìm thấy mảng câu hỏi trong {path}")
    start = html.find("[", pos)
    depth = 0
    quote = None
    escaped = False
    end = None
    for i in range(start, len(html)):
        ch = html[i]
        if quote:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    if end is None:
        raise RuntimeError(f"Mảng câu hỏi chưa đóng trong {path}")
    data = json5.loads(html[start:end])
    if not isinstance(data, list):
        raise RuntimeError(f"Dữ liệu câu hỏi không phải danh sách: {path}")
    return data

def normalize_question(raw, chapter_no, number):
    level = raw.get("level", "")
    if isinstance(level, int):
        level = LEVEL_NAMES.get(level, f"Mức {level}")
    q = {
        "number": number,
        "level": str(level),
        "topic": str(raw.get("topic", "")).strip(),
        "question": str(raw.get("q", raw.get("question", ""))).strip(),
        "options": raw.get("opts", raw.get("options", [])),
        "answer": raw.get("a", raw.get("answer")),
        "explanation": str(raw.get("exp", raw.get("explanation", ""))).strip(),
        "option_explanations": raw.get("optionExp", raw.get("optionExplanations", [])),
        "source": str(raw.get("src", raw.get("source", ""))).strip(),
    }
    if not q["question"] or len(q["options"]) != 4:
        raise ValueError(f"Chương {chapter_no}, câu {number}: thiếu nội dung hoặc không đủ 4 lựa chọn")
    if not isinstance(q["answer"], int) or q["answer"] not in range(4):
        raise ValueError(f"Chương {chapter_no}, câu {number}: chỉ số đáp án không hợp lệ")
    if not q["explanation"]:
        raise ValueError(f"Chương {chapter_no}, câu {number}: thiếu giải thích")
    if not isinstance(q["option_explanations"], list) or len(q["option_explanations"]) != 4:
        raise ValueError(f"Chương {chapter_no}, câu {number}: phải có giải thích cho đủ 4 lựa chọn")
    if not q["source"]:
        q["source"] = "Nguồn: nội dung câu hỏi trên website ôn tập."
    return q

def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)

def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for el in (begin, instr, separate, text, end):
        run._r.append(el)

def set_run_font(run, name="Arial", size=10.5, bold=None, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)

def add_text(paragraph, text, bold=False, color=None, size=10.5):
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)
    return run

def keep(paragraph, together=True, next_paragraph=False):
    ppr = paragraph._p.get_or_add_pPr()
    if together:
        el = OxmlElement("w:keepLines")
        ppr.append(el)
    if next_paragraph:
        el = OxmlElement("w:keepNext")
        ppr.append(el)

chapters_data = []
for chapter in CHAPTERS:
    raw_items = extract_js_array(chapter["path"], chapter["marker"])
    questions = [normalize_question(x, chapter["number"], i + 1) for i, x in enumerate(raw_items)]
    chapters_data.append({**chapter, "questions": questions})
total = sum(len(c["questions"]) for c in chapters_data)
if total != 120 or [len(c["questions"]) for c in chapters_data] != [60, 30, 30]:
    raise RuntimeError(f"Số lượng câu hỏi không khớp: {[len(c['questions']) for c in chapters_data]}")

doc = Document()
sec = doc.sections[0]
sec.page_width = Inches(8.27)
sec.page_height = Inches(11.69)
sec.top_margin = Inches(0.68)
sec.bottom_margin = Inches(0.68)
sec.left_margin = Inches(0.78)
sec.right_margin = Inches(0.78)

styles = doc.styles
for style_name in ("Normal", "Body Text"):
    st = styles[style_name]
    st.font.name = "Arial"
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    st.font.size = Pt(10.5)
    st.paragraph_format.space_after = Pt(4)
    st.paragraph_format.line_spacing = 1.12
for name, size, color in [
    ("Title", 25, (24, 57, 105)),
    ("Heading 1", 18, (24, 57, 105)),
    ("Heading 2", 12, (24, 57, 105)),
]:
    st = styles[name]
    st.font.name = "Arial"
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = RGBColor(*color)

header = sec.header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
add_text(header, "HÓA ĐẠI CƯƠNG 1  |  TÀI LIỆU ÔN TẬP 3 CHƯƠNG", bold=True, color=(93, 108, 129), size=8)
footer = sec.footer.paragraphs[0]
add_text(footer, "Bộ câu hỏi trắc nghiệm và giải thích đáp án  •  Trang ", color=(93, 108, 129), size=8)
add_page_number(footer)

# Cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(90)
add_text(p, "HÓA ĐẠI CƯƠNG 1", bold=True, color=(24, 57, 105), size=16)
p = doc.add_paragraph(style="Title")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(12)
p.paragraph_format.space_after = Pt(12)
p.add_run("120 CÂU TRẮC NGHIỆM KHÓ HƠN (+30%)\nVÀ GIẢI THÍCH 4 PHƯƠNG ÁN")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_text(p, "Tổng hợp Chương 5 - Chương 6 - Chương 7", bold=True, color=(75, 89, 107), size=13)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(24)
add_text(p, "60 câu Chương 5  •  30 câu Chương 6  •  30 câu Chương 7", color=(75, 89, 107), size=11)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(88)
add_text(p, "Tài liệu học tập cá nhân", color=(120, 130, 145), size=10)
doc.add_page_break()

# Guide and contents
doc.add_heading("Hướng dẫn sử dụng", level=1)
p = doc.add_paragraph()
add_text(p, "Mỗi câu gồm bốn lựa chọn A, B, C, D. Đáp án đúng được ghi ngay sau các lựa chọn, tiếp theo là phần giải thích và nguồn trang tham khảo. Nội dung được tổng hợp từ bộ câu hỏi trên website ôn tập của bạn.")
p = doc.add_paragraph()
add_text(p, "Lưu ý: ", bold=True, color=(24, 57, 105))
add_text(p, "Phần giải thích được giữ theo dữ liệu của từng câu trên website; số trang nguồn được giữ như trên website để bạn tiện đối chiếu PDF.")
doc.add_heading("Mục lục nội dung", level=1)
for c in chapters_data:
    p = doc.add_paragraph(style="List Bullet")
    add_text(p, f"Chương {c['number']}: {c['title']} - {len(c['questions'])} câu", bold=True)
doc.add_page_break()

for ci, chapter in enumerate(chapters_data):
    doc.add_heading(f"CHƯƠNG {chapter['number']}. {chapter['title'].upper()}", level=1)
    p = doc.add_paragraph()
    add_text(p, f"{len(chapter['questions'])} câu trắc nghiệm · Có đáp án và giải thích · Theo tài liệu nguồn", color=(93, 108, 129), size=9)
    for q in chapter["questions"]:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(9)
        p.paragraph_format.space_after = Pt(3)
        keep(p, together=True, next_paragraph=True)
        title = f"Câu {q['number']}"
        if q["topic"]:
            title += f"  |  {q['topic']}"
        if q["level"]:
            title += f"  |  {q['level']}"
        add_text(p, title, bold=True, color=(24, 57, 105), size=10)
        
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        keep(p, together=True, next_paragraph=True)
        add_text(p, q["question"], bold=True, size=10.5)

        for i, option in enumerate(q["options"]):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.18)
            p.paragraph_format.first_line_indent = Inches(-0.18)
            p.paragraph_format.space_after = Pt(2)
            keep(p, together=True, next_paragraph=(i < 3))
            add_text(p, f"{LETTERS[i]}. ", bold=True, color=(49, 68, 92))
            add_text(p, str(option))

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(2)
        keep(p, together=True, next_paragraph=True)
        add_text(p, "ĐÁP ÁN ĐÚNG: ", bold=True, color=(20, 121, 78))
        add_text(p, f"{LETTERS[q['answer']]}. {q['options'][q['answer']]}", bold=True, color=(20, 121, 78))

        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        keep(p, together=True, next_paragraph=True)
        add_text(p, "Giải thích: ", bold=True, color=(24, 57, 105))
        add_text(p, q["explanation"])

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        keep(p, together=True, next_paragraph=True)
        add_text(p, "Giải thích từng lựa chọn:", bold=True, color=(24, 57, 105), size=9.5)

        for i, option_explanation in enumerate(q["option_explanations"]):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.18)
            p.paragraph_format.first_line_indent = Inches(-0.18)
            p.paragraph_format.space_after = Pt(1)
            keep(p, together=True, next_paragraph=(i < 3))
            add_text(p, f"{LETTERS[i]}: ", bold=True, color=(49, 68, 92), size=9)
            add_text(p, str(option_explanation), size=9)

        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(5)
        keep(p, together=True)
        add_text(p, "Nguồn: ", bold=True, color=(93, 108, 129), size=8.5)
        add_text(p, q["source"], color=(93, 108, 129), size=8.5)

    if ci < len(chapters_data) - 1:
        doc.add_page_break()

docx_path = OUT / "Hoa_dai_cuong_1_120_cau_3_chuong.docx"
doc.save(docx_path)

# Convert to PDF with LibreOffice.
subprocess.run([
    "libreoffice", "--headless", "--convert-to", "pdf",
    "--outdir", str(OUT), str(docx_path)
], check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
pdf_path = OUT / "Hoa_dai_cuong_1_120_cau_3_chuong.pdf"
if not pdf_path.exists() or pdf_path.stat().st_size < 10_000:
    raise RuntimeError("Không tạo được PDF hợp lệ.")

print(f"OK: {total} câu hỏi; " +
      ", ".join(f"Chương {c['number']}: {len(c['questions'])}" for c in chapters_data))
print(f"DOCX: {docx_path} ({docx_path.stat().st_size} bytes)")
print(f"PDF: {pdf_path} ({pdf_path.stat().st_size} bytes)")
