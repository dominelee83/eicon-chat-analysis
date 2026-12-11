import re, glob
from docx import Document
from docx.shared import Cm, Pt
doc = Document(); st = doc.styles["Normal"]; st.font.name = "Malgun Gothic"; st.font.size = Pt(10)
def add_runs(p, text):
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)", text):
        if part.startswith("**"): p.add_run(part[2:-2]).bold = True
        elif part.startswith("`"): p.add_run(part[1:-1]).font.name = "Consolas"
        elif part.startswith("*") and len(part) > 2: p.add_run(part[1:-1]).italic = True
        else: p.add_run(part)
lines = open("분석_설명자료.md", encoding="utf-8").read().split("\n"); i = 0
while i < len(lines):
    l = lines[i]
    if l.startswith("|"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            if not re.match(r"^\|[-| ]+\|$", lines[i]): rows.append([c.strip() for c in lines[i].strip("|").split("|")])
            i += 1
        t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"
        for r, row in enumerate(rows):
            for c, v in enumerate(row[:len(rows[0])]):
                cell = t.cell(r, c); cell.text = ""; add_runs(cell.paragraphs[0], v)
                if r == 0:
                    for run in cell.paragraphs[0].runs: run.bold = True
        continue
    m = re.match(r"^(#+) (.*)", l)
    if m: doc.add_heading(m.group(2), level=0 if len(m.group(1)) == 1 else min(len(m.group(1)) - 1, 3))
    elif re.match(r"^\s*- ", l): add_runs(doc.add_paragraph(style="List Bullet 2" if l.startswith("  ") else "List Bullet"), re.sub(r"^\s*- ", "", l))
    elif re.match(r"^\d+\. ", l): add_runs(doc.add_paragraph(style="List Number"), re.sub(r"^\d+\. ", "", l))
    elif l.strip(): add_runs(doc.add_paragraph(), l)
    i += 1
doc.add_page_break(); doc.add_heading("부록: 그림", level=1)
for f in sorted(glob.glob("figures/*.png")):
    doc.add_paragraph(f.split("/")[-1]); doc.add_picture(f, width=Cm(16))
doc.save("분석_설명자료.docx")
