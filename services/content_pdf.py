"""Clean marketing PDF drafts; does not modify the shared report generator."""
from io import BytesIO
from html import escape
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from services.sales_one_pager import render_clx1_sales_pdf, link, OFFICIAL_SITE, EMAIL

from services.editorial_pdf import generate_editorial_pdf
from services.editorial_content import EDITORS

GREEN = HexColor("#1B5840")
INK = HexColor("#253A35")
MUTED = HexColor("#60736A")
PALE = HexColor("#EAF4EE")
PAGE_W, PAGE_H = A4
MARGIN = 38
TOP = PAGE_H - 78
BOTTOM = 47
ONE_PAGE = {"Sales one-pager", "LinkedIn post", "B2B outreach email"}


def _paragraph(item, scale, fmt):
    kind = item["kind"]
    sizes = {"title": (23, 27), "lead": (13, 18), "heading": (12.5, 16),
             "subject": (15, 19), "paragraph": (11, 15), "bullet": (11, 15)}
    size, leading = sizes.get(kind, sizes["paragraph"])
    if fmt in {"Sales one-pager", "Product brochure"}:
        sizes = {"title": (27, 32), "lead": (16, 21), "heading": (14, 18),
                 "paragraph": (12, 17), "bullet": (12, 17)}
        size, leading = sizes.get(kind, sizes["paragraph"])
    elif fmt in {"B2B outreach email", "LinkedIn post"} and kind == "paragraph":
        size, leading = 12, 18
    if kind == "official_link":
        size, leading = 11, 14
    bold = kind in {"title", "heading", "subject", "lead"}
    style = ParagraphStyle(
        "Marketing", fontName="DMSansBold" if bold else "DMSans",
        fontSize=size * scale, leading=leading * scale,
        textColor=GREEN if kind in {"title", "heading", "lead"} else INK,
        splitLongWords=1,
    )
    text = escape(item["text"]).replace("\n", "<br/>")
    if kind == "bullet":
        text = "&#8226; " + text
    elif kind == "official_link":
        if item["url"] not in (OFFICIAL_SITE, "mailto:"+EMAIL):
            raise ValueError("Unapproved external link")
        text = '<link href="' + escape(item["url"], quote=True) + '" color="#1B5840"><u>' + text + "</u></link>"
    indent = 12 if kind == "bullet" else 0
    paragraph = Paragraph(text, style)
    _, height = paragraph.wrap(PAGE_W - 2 * MARGIN - indent, PAGE_H)
    spacious = fmt in {"Sales one-pager", "Product brochure"}
    before = (12 if spacious else 8) * scale if kind == "heading" else 0
    after = {"title": 15, "heading": 5, "lead": 15, "bullet": 5}.get(kind, 11 if spacious else 9) * scale
    if kind == "official_link": after = 4 * scale
    return paragraph, height, before, after, indent


def _page(canvas, company, fmt, page_number):
    canvas.setFillColor(GREEN)
    canvas.setFont("DMSansBold", 21)
    canvas.drawString(MARGIN, PAGE_H - 39, company)
    canvas.setFont("DMSans", 11)
    canvas.setFillColor(MUTED)
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 37, fmt)
    canvas.setStrokeColor(HexColor("#DCE9DF"))
    canvas.line(MARGIN, PAGE_H - 53, PAGE_W - MARGIN, PAGE_H - 53)
    canvas.line(MARGIN, 37, PAGE_W - MARGIN, 37)
    canvas.setFillColor(MUTED)
    canvas.setFont("DMSans", 8.8)
    canvas.drawString(MARGIN, 21, "Marketing concept draft | Technical and marketing approval required")
    canvas.drawRightString(PAGE_W - MARGIN, 21, str(page_number))


def generate_content_pdf(result):
    """Return actual PDF bytes. Compact formats must fit exactly one A4 page."""
    blocks = result["blocks"]
    if not blocks:
        raise ValueError("No content draft")
    fmt, company = result["format"], result["company"]
    if fmt == "Sales one-pager" and any(b["kind"] == "sales_feature" for b in blocks):
        return render_clx1_sales_pdf(result)
    if fmt in EDITORS:
        return generate_editorial_pdf(result)
    compact = fmt in ONE_PAGE
    scale = 1.0
    for candidate in (1.0, .97, .94, .91):
        items = [_paragraph(item, candidate, fmt) for item in blocks]
        if sum(h + b + a for _, h, b, a, _ in items) <= TOP - BOTTOM:
            scale = candidate
            break
    else:
        if compact:
            raise ValueError("The compact draft would not fit a readable single page")
        scale = 1.0
    # Recalculate for selected scale, intentionally keep headings with next block.
    items = [_paragraph(item, scale, fmt) for item in blocks]
    out = BytesIO()
    canvas = Canvas(out, pagesize=A4)
    canvas.setTitle(company + " - " + fmt + " - draft")
    canvas.setAuthor("RADAR")
    page = 1
    _page(canvas, company, fmt, page)
    y = TOP
    for index, (p, height, before, after, indent) in enumerate(items):
        required = height + before + after
        if blocks[index]["kind"] == "heading" and index + 1 < len(items):
            required += sum(items[index+1][1:4])
        if y - required < BOTTOM:
            if compact:
                raise ValueError("Compact PDF layout overflow")
            canvas.showPage()
            page += 1
            _page(canvas, company, fmt, page)
            y = TOP
        y -= before
        p.drawOn(canvas, MARGIN + indent, y - height)
        y -= height + after
    canvas.save()
    return out.getvalue()
