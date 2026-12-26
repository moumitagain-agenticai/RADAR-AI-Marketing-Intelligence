"""Use the existing report layout with a truthful planning-draft footer."""
from io import BytesIO
from reportlab.platypus import LongTable, TableStyle
from services.professional_pdf import (
    A4, MARGIN, GRID, MUTED, _styles, _inline, _story, _paginate,
    SimpleDocTemplate, Paragraph,
)

def generate_planning_pdf(title, report):
    buffer=BytesIO()
    styles=_styles()
    # Preserve established readable font sizes; reduce redundant vertical gaps.
    styles['body'].spaceAfter=4
    styles['main'].spaceBefore=10
    styles['main'].spaceAfter=5
    styles['sub'].spaceBefore=6
    styles['bullet'].spaceAfter=3
    doc=SimpleDocTemplate(buffer,pagesize=A4,leftMargin=MARGIN,rightMargin=MARGIN,
                          topMargin=42,bottomMargin=42,title=title,author="RADAR")
    story=[Paragraph("RADAR",styles["brand"]),Paragraph(_inline(title),styles["title"])]
    content=_story(report,styles,doc.width-12)
    for item in content:
        if isinstance(item, LongTable):
            item.setStyle(TableStyle([("TOPPADDING",(0,0),(-1,-1),5),
                                      ("BOTTOMPADDING",(0,0),(-1,-1),5)]))
            item.spaceAfter=6
    story.extend(content)
    def footer(canvas,document):
        w,_=A4
        canvas.saveState()
        canvas.setStrokeColor(GRID)
        canvas.line(MARGIN,31,w-MARGIN,31)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica",8)
        canvas.drawString(MARGIN,19,"RADAR | Strategy proposal - internal review required")
        canvas.drawRightString(w-MARGIN,19,f"Page {document.page}")
        canvas.restoreState()
    doc.build(_paginate(story,doc.width-12,doc.height-12),onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()
