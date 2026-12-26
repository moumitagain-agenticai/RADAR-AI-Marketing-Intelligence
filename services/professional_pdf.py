"""RADAR PDF layout. Requires reportlab; accepts Markdown and returns bytes."""
from io import BytesIO
from pathlib import Path
from html import escape, unescape
import os
import re
from urllib.parse import urlsplit

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, LongTable, TableStyle, Spacer, CondPageBreak

GREEN = colors.HexColor("#14532D")
INK = colors.HexColor("#24332E")
MUTED = colors.HexColor("#53665E")
LIGHT = colors.HexColor("#E8F2EC")
GRID = colors.HexColor("#CBD9D1")
MARGIN = 42


def _font():
    """Prefer local Unicode fonts; no downloads or remote images."""
    if "RadarSans" in pdfmetrics.getRegisteredFontNames():
        return "RadarSans"
    windows = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    families = [
        (windows, ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf")),
        (Path("/usr/share/fonts/truetype/dejavu"),
         ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf",
          "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf")),
    ]
    names = ("RadarSans", "RadarSans-Bold", "RadarSans-Italic", "RadarSans-BoldItalic")
    for folder, files in families:
        if all((folder / file).is_file() for file in files):
            for name, file in zip(names, files):
                pdfmetrics.registerFont(TTFont(name, str(folder / file)))
            pdfmetrics.registerFontFamily("RadarSans", normal=names[0],
                                         bold=names[1], italic=names[2],
                                         boldItalic=names[3])
            return "RadarSans"
    return "Helvetica"


# Only known inline Markdown is interpreted. Other text is escaped.
_INLINE = re.compile(
    r"(?P<link>\[(?P<label>[^\]\n]+)\]\((?P<url>https?://[^\s)]+)\))"
    r"|(?P<bold>\*\*(?P<btxt>.+?)\*\*)"
    r"|(?P<italic>\*(?P<itxt>[^*\n]+)\*)"
    r"|(?P<code>`(?P<ctxt>[^`\n]+)`)"
    r"|(?P<br><br\s*/?>)",
    re.IGNORECASE,
)


def _inline(text, depth=0):
    text = unescape(str(text)).replace("\\|", "|")
    text = text.translate(str.maketrans({"\u2010": "-", "\u2011": "-", "\u00ad": "", "\u202f": " ", "\u200b": "", "\u00a0": " "}))
    if depth > 5:
        return escape(text)
    out, pos = [], 0
    for match in _INLINE.finditer(text):
        out.append(escape(text[pos:match.start()]))
        if match.group("link"):
            url = match.group("url")
            try:
                safe = urlsplit(url).scheme.lower() in ("https", "http") and bool(urlsplit(url).netloc)
            except ValueError:
                safe = False
            label = _inline(match.group("label"), depth + 1)
            out.append(f'<link href="{escape(url, quote=True)}" color="#176340">{label}</link>' if safe else label)
        elif match.group("bold"):
            out.append("<b>" + _inline(match.group("btxt"), depth + 1) + "</b>")
        elif match.group("italic"):
            out.append("<i>" + _inline(match.group("itxt"), depth + 1) + "</i>")
        elif match.group("code"):
            out.append(escape(match.group("ctxt")))
        else:
            out.append("<br/>")
        pos = match.end()
    out.append(escape(text[pos:]))
    return "".join(out) or "&#160;"


def _cells(line):
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith(r"\|"):
        text = text[:-1]
    return [part.strip() for part in re.split(r"(?<!\\)\|", text)]


def _separator(row):
    return bool(row) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in row)


def _styles():
    f = _font()
    bold = "RadarSans-Bold" if f == "RadarSans" else "Helvetica-Bold"
    base = ParagraphStyle("Body", fontName=f, fontSize=10.5, leading=14.4,
                          textColor=INK, spaceAfter=6, splitLongWords=1,
                          allowWidows=0, allowOrphans=0)
    def style(name, **kw):
        return ParagraphStyle(name, parent=base, **kw)
    return {
        "body": base,
        "brand": style("Brand", fontName=bold, fontSize=24, leading=29,
                       textColor=GREEN, spaceAfter=7),
        "title": style("Title", fontName=bold, fontSize=17, leading=22,
                       textColor=INK, spaceAfter=13),
        "main": style("Main", fontName=bold, fontSize=14, leading=18,
                      textColor=GREEN, spaceBefore=13, spaceAfter=6),
        "sub": style("Sub", fontName=bold, fontSize=11, leading=15,
                     textColor=GREEN, spaceBefore=8, spaceAfter=3),
        "bullet": style("Bullet", leftIndent=15, firstLineIndent=0,
                        bulletIndent=3, spaceAfter=4),
        "cell": style("Cell", fontSize=9.2, leading=12.3, spaceAfter=0),
        "header": style("Header", fontName=bold, fontSize=9.2, leading=12.3,
                        textColor=GREEN, spaceAfter=0),
    }


def _table(rows, styles, width):
    columns = len(rows[0])
    # Allow wider description columns while preserving readable labels.
    scores = []
    for i in range(columns):
        lengths = sorted(len(row[i]) for row in rows[1:]) or [len(rows[0][i])]
        scores.append(max(9, min(65, lengths[len(lengths)//2])) ** 0.45)
    minimum = min(66, width / columns * .8)
    available = width - minimum * columns
    widths = [minimum + available * score / sum(scores) for score in scores]
    data = []
    for r, row in enumerate(rows):
        data.append([Paragraph(_inline(cell), styles["header" if r == 0 else "cell"])
                     for cell in row])
    table = LongTable(data, colWidths=widths, repeatRows=1, splitByRow=1,
                      splitInRow=1, hAlign="LEFT", spaceAfter=9)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F8F7")]),
        ("GRID", (0, 0), (-1, -1), .35, GRID),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def _story(report, styles, width):
    lines = report.splitlines()
    flow = []
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line or re.fullmatch(r"(?:-{3,}|\*{3,}|_{3,})", line):
            i += 1
            continue

        # GFM tables, retaining all columns and repeating column headings.
        if "|" in line and i + 1 < len(lines) and _separator(_cells(lines[i+1])):
            head = _cells(line)
            if len(head) == len(_cells(lines[i+1])) and len(head) >= 2:
                rows = [head]
                i += 2
                while i < len(lines) and "|" in lines[i] and lines[i].strip():
                    row = _cells(lines[i])
                    if len(row) != len(head):
                        break
                    rows.append(row)
                    i += 1
                flow.append(_table(rows, styles, width))
                continue

        # Markdown headings and bold-only section/subsection labels.
        heading = re.fullmatch(r"(#{1,6})\s+(.+?)\s*#*", line)
        bold = re.fullmatch(r"\*\*(.+?)\*\*", line)
        if heading or bold:
            label = heading.group(2) if heading else bold.group(1)
            major = bool(re.match(r"\d+[.)]\s+", label)) or bool(heading and len(heading.group(1)) <= 2)
            flow.append(Paragraph(_inline(label), styles["main" if major else "sub"]))
            i += 1
            continue

        bullet = re.match(r"^(?:[-+*•]\s+)(.*)", line)
        ordered = re.match(r"^(\d+[.)])\s+(.+)", line)
        if bullet or ordered:
            if bullet:
                item = re.sub(r"^\d+[.)]\s+", "", bullet.group(1))
                marker = "•"
            else:
                marker, item = ordered.group(1), ordered.group(2)
            indent = min(24, len(raw) - len(raw.lstrip())) * 2
            bs = ParagraphStyle("ListItem", parent=styles["bullet"], leftIndent=15+indent,
                                bulletIndent=3+indent)
            flow.append(Paragraph(_inline(item), bs, bulletText=marker))
        elif line.startswith("> "):
            flow.append(Paragraph("<i>" + _inline(line[2:]) + "</i>", styles["body"]))
        else:
            flow.append(Paragraph(_inline(line), styles["body"]))
        i += 1
    return flow


def _paginate(flow, width, height):
    """Reserve only the heading chain and first readable part, not whole tables."""
    result = []
    labels = {"Brand", "Title", "Main", "Sub"}
    def is_heading(item):
        return isinstance(item, Paragraph) and item.style.name in labels
    def extent(item):
        return item.wrap(width, height)[1] + item.getSpaceBefore() + item.getSpaceAfter()
    i = 0
    while i < len(flow):
        if not is_heading(flow[i]):
            result.append(flow[i])
            i += 1
            continue
        j = i
        needed = 8
        while j < len(flow) and is_heading(flow[j]):
            needed += extent(flow[j])
            j += 1
        if j < len(flow):
            following = flow[j]
            if isinstance(following, LongTable):
                following.wrap(width, height)
                row_heights = following._rowHeights
                needed += row_heights[0]
                if len(row_heights) > 1 and row_heights[1] is not None:
                    needed += min(row_heights[1], height * .45)
            elif isinstance(following, Paragraph):
                size = following.wrap(width, height)[1]
                needed += min(size, following.style.leading * 3) + following.getSpaceBefore()
            else:
                needed += extent(following)
        # Very large content blocks still have to split across the page.
        result.append(CondPageBreak(min(needed, height - 16)))
        result.extend(flow[i:j])
        i = j
    return result


def generate_pdf(title, report):
    """Create a compact, continuously paginated report; return PDF bytes."""
    buffer = BytesIO()
    styles = _styles()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=48, bottomMargin=46,
                            title=title, author="RADAR")
    story = [
        Paragraph("RADAR", styles["brand"]),
        Paragraph(_inline(title), styles["title"]),
    ]
    story.extend(_story(report, styles, doc.width - 12))
    def footer(canvas, document):
        w, h = A4
        canvas.saveState()
        canvas.setStrokeColor(GRID)
        canvas.line(MARGIN, 31, w-MARGIN, 31)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(MARGIN, 19, "RADAR | AI-generated analysis")
        canvas.drawRightString(w-MARGIN, 19, f"Page {document.page}")
        canvas.restoreState()
    doc.build(_paginate(story, doc.width - 12, doc.height - 12),
              onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
