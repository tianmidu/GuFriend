"""Markdown → PDF 转换工具"""
import os
from fpdf import FPDF


class PDF(FPDF):
    def __init__(self):
        super().__init__("P", "mm", "A4")
        font_path = "C:/Windows/Fonts/msyh.ttc"
        if not os.path.exists(font_path):
            font_path = "C:/Windows/Fonts/simsun.ttc"
        self.add_font("CN", "", font_path, uni=True)
        self.add_font("CN", "B", font_path, uni=True)

    def header(self):
        if self.page_no() <= 1:
            return
        self.set_font("CN", "", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 6, "谷友 GuFriend — 系统设计文档", align="C")
        self.ln(8)

    def footer(self):
        self.set_y(-15)
        self.set_font("CN", "", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, str(self.page_no()), align="C")


def convert_md_to_pdf(md_path, pdf_path):
    pdf = PDF()
    pdf.set_auto_page_break(True, 18)

    # 封面
    pdf.add_page()
    pdf.ln(60)
    pdf.set_font("CN", "B", 26)
    pdf.cell(0, 16, "谷友 GuFriend", align="C")
    pdf.ln(20)
    pdf.set_font("CN", "B", 18)
    pdf.cell(0, 12, "系统设计文档", align="C")
    pdf.ln(16)
    pdf.set_font("CN", "", 11)
    pdf.cell(0, 10, "谷圈情报订阅与帮抢平台", align="C")
    pdf.ln(30)
    pdf.set_font("CN", "", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 8, "2026年5月", align="C")
    pdf.set_text_color(0, 0, 0)

    # 内容
    pdf.add_page()

    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines:
        line = line.rstrip()

        if line.startswith("# ") and not line.startswith("## "):
            pdf.set_font("CN", "B", 20)
            pdf.cell(0, 12, line[2:])
            pdf.ln(16)

        elif line.startswith("## "):
            pdf.set_font("CN", "B", 14)
            pdf.cell(0, 10, line[3:])
            pdf.ln(12)

        elif line.startswith("### "):
            pdf.set_font("CN", "B", 12)
            pdf.cell(0, 8, line[4:])
            pdf.ln(10)

        elif line.startswith("---"):
            pdf.set_draw_color(200, 200, 200)
            y = pdf.get_y()
            pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
            pdf.ln(4)

        elif line.startswith("| "):
            pdf.set_font("CN", "", 8)
            pdf.set_text_color(60, 60, 60)
            pdf.cell(0, 5, line)
            pdf.ln(5)
            pdf.set_text_color(0, 0, 0)

        elif line.startswith("```"):
            continue

        elif line.startswith("- ") or line.startswith("* "):
            pdf.set_font("CN", "", 10)
            pdf.cell(0, 7, "  " + line)
            pdf.ln(7)

        elif line.startswith("> "):
            pdf.set_font("CN", "", 9)
            pdf.set_text_color(100, 100, 100)
            pdf.set_x(pdf.l_margin + 8)
            w = pdf.w - pdf.l_margin - pdf.r_margin - 8
            pdf.multi_cell(w, 5, line[2:])
            pdf.set_text_color(0, 0, 0)

        elif line.strip() == "":
            pdf.ln(3)

        else:
            pdf.set_font("CN", "", 10)
            w = pdf.w - pdf.l_margin - pdf.r_margin
            pdf.multi_cell(w, 6, line)

    pdf.output(pdf_path)
    return os.path.getsize(pdf_path)


if __name__ == "__main__":
    for name in ["DESIGN_DOC", "PROJECT_REPORT", "PPT_OUTLINE"]:
        md = f"docs/{name}.md"
        pdf = f"docs/{name}.pdf"
        if os.path.exists(md):
            size = convert_md_to_pdf(md, pdf)
            print(f"  {name}.pdf ({size} bytes)")
