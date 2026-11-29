from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_RIGHT, TA_LEFT
import arabic_reshaper
from bidi.algorithm import get_display

# تشخیص خودکار زبان متن (انگلیسی یا فارسی/کردی)
def _is_english(text: str) -> bool:
    if not text:
        return False
    latin_chars = sum(1 for c in text if 'a' <= c.lower() <= 'z')
    return (latin_chars / max(len(text), 1)) > 0.5

# آماده‌سازی حروف فارسی و کوردی (ڵ، ڕ، ێ، ۆ، ە) برای PDF
def _reshape_rtl(text: str) -> str:
    if not text or _is_english(text):
        return text
    configuration = {
        'delete_harakat': False,
        'support_ligatures': True,
        'RIAL SIGN': True,
    }
    reshaper = arabic_reshaper.ArabicReshaper(configuration=configuration)
    lines = text.split('\n')
    reshaped_lines = [get_display(reshaper.reshape(line)) for line in lines]
    return '<br/>'.join(reshaped_lines)

# تنظیم جهت پاراگراف در فایل Word (RTL برای فارسی/کردی و LTR برای انگلیسی)
def _set_paragraph_direction(paragraph, is_rtl: bool):
    pPr = paragraph._p.get_or_add_pPr()
    bidi = OxmlElement('w:bidi')
    bidi.set(qn('w:val'), '1' if is_rtl else '0')
    pPr.append(bidi)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT if is_rtl else WD_ALIGN_PARAGRAPH.LEFT

# ==========================================
# ساخت فایل Word (.docx)
# ==========================================
def create_docx(job, output_path: Path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    
    full_text = job.corrected_text or job.transcript or ""
    is_rtl = not _is_english(full_text)

    # عنوان
    title = doc.add_heading('Peyv-Nevis (پەیڤ‌نویس)', level=1)
    _set_paragraph_direction(title, is_rtl)

    # بخش خلاصه
    if job.summary:
        h_sum = doc.add_heading('Summary / خلاصه:' if not is_rtl else 'خلاصه آموزشی:', level=2)
        _set_paragraph_direction(h_sum, is_rtl)
        p_sum = doc.add_paragraph(job.summary)
        _set_paragraph_direction(p_sum, is_rtl)

    # بخش متن کامل
    h_txt = doc.add_heading('Transcript / متن کامل:' if not is_rtl else 'متن اصلاح‌شده:', level=2)
    _set_paragraph_direction(h_txt, is_rtl)
    p_txt = doc.add_paragraph(full_text)
    _set_paragraph_direction(p_txt, is_rtl)

    doc.save(str(output_path))

# ==========================================
# ساخت فایل PDF (.pdf)
# ==========================================
def create_pdf(job, output_path: Path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # جستجوی فونت پشتیبان کردی و فارسی در ویندوز یا پوشه پروژه
    font_name = "Helvetica"
    possible_fonts = [
        Path("app/assets/Vazirmatn.ttf"),
        Path("C:/Windows/Fonts/tahoma.ttf"),
        Path("C:/Windows/Fonts/arial.ttf"),
    ]
    for f_path in possible_fonts:
        if f_path.exists():
            pdfmetrics.registerFont(TTFont("CustomFont", str(f_path)))
            font_name = "CustomFont"
            break

    full_text = job.corrected_text or job.transcript or ""
    is_rtl = not _is_english(full_text)

    style_body = ParagraphStyle(
        name="BodyStyle",
        fontName=font_name,
        fontSize=11,
        leading=18,
        alignment=TA_RIGHT if is_rtl else TA_LEFT,
    )
    style_title = ParagraphStyle(
        name="TitleStyle",
        fontName=font_name,
        fontSize=15,
        leading=22,
        alignment=TA_RIGHT if is_rtl else TA_LEFT,
    )

    doc = SimpleDocTemplate(str(output_path), pagesize=A4)
    story = []

    story.append(Paragraph(_reshape_rtl("Peyv-Nevis - خروجی هوشمند"), style_title))
    story.append(Spacer(1, 12))

    if job.summary:
        story.append(Paragraph(_reshape_rtl("خلاصه / Summary:"), style_title))
        story.append(Paragraph(_reshape_rtl(job.summary), style_body))
        story.append(Spacer(1, 12))

    story.append(Paragraph(_reshape_rtl("متن کامل / Transcript:"), style_title))
    story.append(Paragraph(_reshape_rtl(full_text), style_body))

    doc.build(story)
