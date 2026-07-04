# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

SZ_XER=Pt(18); SZ_SI=Pt(14); SZ_XSI=Pt(12); SZ_WU=Pt(10.5)
FH,FN,FT="黑体","宋体","Times New Roman"
LB=Pt(23)

doc=Document()
for s in doc.sections:
    s.top_margin=Cm(2.54); s.bottom_margin=Cm(2.54)
    s.left_margin=Cm(3.18); s.right_margin=Cm(3.18)

def rf(run,cn,en,sz,b=False):
    run.font.size=sz; run.bold=b
    rPr=run._element.get_or_add_rPr()
    rF=rPr.find(qn("w:rFonts"))
    if rF is None:
        rF=parse_xml("<w:rFonts "+nsdecls("w")+" />")
        rPr.insert(0,rF)
    rF.set(qn("w:eastAsia"),cn); rF.set(qn("w:ascii"),en); rF.set(qn("w:hAnsi"),en)

def ap(text,cn=FN,en=FT,sz=SZ_XSI,b=False,al=None,bf=0,af=0,ln=None,fi=None):
    p=doc.add_paragraph()
    if al is not None: p.alignment=al
    p.paragraph_format.space_before=Pt(bf); p.paragraph_format.space_after=Pt(af)
    if ln:
        p.paragraph_format.line_spacing=ln
        p.paragraph_format.line_spacing_rule=WD_LINE_SPACING.EXACTLY
    if fi: p.paragraph_format.first_line_indent=fi
    r=p.add_run(text); rf(r,cn,en,sz,b)
    return p

def ct(t): return ap(t,FH,FT,SZ_XER,True,WD_ALIGN_PARAGRAPH.LEFT,bf=Pt(0.8*23),af=Pt(0.5*23),ln=LB)
def st(t): return ap(t,FH,FT,SZ_SI,True,WD_ALIGN_PARAGRAPH.LEFT,bf=Pt(0.5*23),af=Pt(0.5*23),ln=LB)
def sb(t): return ap(t,FH,FT,SZ_XSI,True,WD_ALIGN_PARAGRAPH.LEFT,bf=Pt(0.35*23),af=Pt(0.3*23),ln=LB)
def bd(t): return ap(t,FN,FT,SZ_XSI,False,WD_ALIGN_PARAGRAPH.JUSTIFY,ln=LB,fi=Cm(0.74))
def bn(t): return ap(t,FN,FT,SZ_XSI,False,WD_ALIGN_PARAGRAPH.JUSTIFY,ln=LB)
def tl(t,cn=FN,en=FT,sz=SZ_XSI,b=False): return ap(t,cn,en,sz,b,WD_ALIGN_PARAGRAPH.CENTER)
def tc(cell,t,cn,en,sz,b=False):
    cell.text=""; p=cell.paragraphs[0]; p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(t); rf(r,cn,en,sz,b)

print("Framework ready.")

# ==== COVER ====
for _ in range(6): doc.add_paragraph()
tl("智慧旅游推荐系统",FH,FT,Pt(26),True)
doc.add_paragraph()
tl("课程设计报告",FH,FT,Pt(22),True)
for _ in range(4): doc.add_paragraph()
for l in [
    "姓    名：XXX",
    "学    号：XXXXXXXXXX",
    "班    级：2X信本X班",
    "专    业：信息管理与信息系统",
    "学    院：XXXX学院",
    "指导教师：XXX",
]:
    ap(l,FN,FT,SZ_SI,False,WD_ALIGN_PARAGRAPH.CENTER)
doc.add_paragraph()
ap("完成日期：2026年6月",FN,FT,SZ_SI,False,WD_ALIGN_PARAGRAPH.CENTER)
doc.add_page_break()
print("Cover OK")
