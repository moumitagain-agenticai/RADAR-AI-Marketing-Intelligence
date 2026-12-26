"""Measured visual PDFs for the five editorial formats.
Uses self-contained, licensed Lato fonts for editorial formats only.
All visuals are conceptual tables/diagrams, not fake photographs or hardware drawings.
"""
from io import BytesIO
from html import escape
from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, PageBreak, KeepTogether, Flowable
from services.sales_one_pager import OFFICIAL_SITE, CONTACT_PAGE, EMAIL, DEMO_SOURCE

FONT_DIR = Path(__file__).resolve().parent / "fonts" / "editorial_lato"
pdfmetrics.registerFont(TTFont("EditorialLato", str(FONT_DIR / "Lato_400Regular.ttf")))
pdfmetrics.registerFont(TTFont("EditorialLatoBold", str(FONT_DIR / "Lato_700Bold.ttf")))

W,H=A4
M=39
CW=W-2*M
DARK=colors.HexColor("#1B5840")
INK=colors.HexColor("#253A35")
BODY=colors.HexColor("#40534D")
MUTE=colors.HexColor("#60736A")
WHITE=colors.white
SAGE=colors.HexColor("#EAF4EE")
BLUE=colors.HexColor("#EAF2F4")
SAND=colors.HexColor("#F7F4EB")
RULE=colors.HexColor("#DCE9DF")
PALE=colors.HexColor("#F5F8F4")

LINKS={OFFICIAL_SITE,CONTACT_PAGE,DEMO_SOURCE,"mailto:"+EMAIL,
       "https://www.cynlr.com/newsroom/cynlr-tech-mahindra-partnership",
       "https://www.cynlr.com/products/cyro","https://www.cynlr.com/products/cynoid",
       "https://www.teradyne.com/robotics/"}

def para(text,size=11.5,leading=15.5,bold=False,color=BODY,raw=False,after=0):
    txt=text if raw else escape(text).replace("\n","<br/>")
    return Paragraph(txt,ParagraphStyle("p",fontName="EditorialLatoBold" if bold else "EditorialLato",
        fontSize=size,leading=leading,textColor=color,spaceAfter=after,splitLongWords=1))

def single_panel(items, color=SAGE, pad=13):
    t=Table([[items]],colWidths=[CW])
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),color),
                           ("VALIGN",(0,0),(-1,-1),"TOP"),
                           ("TOPPADDING",(0,0),(-1,-1),pad),
                           ("BOTTOMPADDING",(0,0),(-1,-1),pad),
                           ("LEFTPADDING",(0,0),(-1,-1),pad),
                           ("RIGHTPADDING",(0,0),(-1,-1),pad)]))
    return t

def grid(block):
    header=block["headers"]; rows=block["rows"]
    assert len(header)==3 and all(len(row)==3 for row in rows)
    cells=[[para(v,10.8,13.6,True,DARK) for v in header]]
    cells += [[para(v,10.8,14.2,j==0,DARK if j==0 else BODY) for j,v in enumerate(row)] for row in rows]
    t=Table(cells,colWidths=[CW*.29,CW*.36,CW*.35],repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),SAGE),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE,PALE]),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("LINEBELOW",(0,0),(-1,0),.75,DARK),
        ("LINEBELOW",(0,1),(-1,-1),.5,RULE),
        ("TOPPADDING",(0,0),(-1,-1),9),("BOTTOMPADDING",(0,0),(-1,-1),9),
        ("LEFTPADDING",(0,0),(-1,-1),10),("RIGHTPADDING",(0,0),(-1,-1),10)
    ]))
    return t

class Flow(Flowable):
    def __init__(self,items):
        super().__init__()
        self.items=items; self.width=CW; self.gap=17
        self.w=(CW-2*self.gap)/3
        self.parts=[(para(title,14,18,True,DARK),para(desc,11.4,15,False,BODY)) for title,desc in items]
        self.height=max(sum(p.wrap(self.w-24,H)[1] for p in ps)+35 for ps in self.parts)+24
    def draw(self):
        c=self.canv; cardh=self.height-24
        for i,(title,desc) in enumerate(self.parts):
            x=i*(self.w+self.gap)
            c.setFillColor([SAGE,BLUE,SAND][i]);c.roundRect(x,24,self.w,cardh,9,fill=1,stroke=0)
            ty=24+cardh-12
            h=title.wrap(self.w-24,H)[1];title.drawOn(c,x+12,ty-h)
            dy=ty-h-7
            h=desc.wrap(self.w-24,H)[1];desc.drawOn(c,x+12,dy-h)
            if i<2:
                y=24+cardh/2
                c.setStrokeColor(DARK);c.setLineWidth(1.2);c.line(x+self.w+3,y,x+self.w+self.gap-3,y)
                c.line(x+self.w+self.gap-7,y-4,x+self.w+self.gap-3,y);c.line(x+self.w+self.gap-7,y+4,x+self.w+self.gap-3,y)
        caption=para("Illustrative evaluation sequence — not an internal product architecture.",9.5,12,False,MUTE)
        h=caption.wrap(CW,H)[1];caption.drawOn(c,0,4)

def page_chrome(c,d,company,fmt):
    c.setFillColor(DARK);c.setFont("EditorialLatoBold",20);c.drawString(M,H-39,company)
    c.setFillColor(MUTE);c.setFont("EditorialLato",10.5);c.drawRightString(W-M,H-37,fmt)
    c.setStrokeColor(RULE);c.line(M,H-53,W-M,H-53);c.line(M,37,W-M,37)
    c.setFillColor(MUTE);c.setFont("EditorialLato",8.8)
    c.drawString(M,21,"Marketing concept draft | Technical and marketing approval required")
    c.drawRightString(W-M,21,str(d.page))

def generate_editorial_pdf(result):
    fmt=result["format"]; company=result["company"]
    out=BytesIO()
    doc=SimpleDocTemplate(out,pagesize=A4,leftMargin=M,rightMargin=M,topMargin=76,bottomMargin=52,
                         title=company+" – "+fmt+" – draft",author="RADAR")
    story=[]
    is_short=fmt in {"LinkedIn post","B2B outreach email"}
    for item in result["blocks"]:
        kind=item["kind"]; text=item["text"]
        if kind=="page_title":
            story += [PageBreak(),para(text,23,28,True,DARK,after=15)]
        elif kind=="hero":
            story += [single_panel([para(text,30,37,True,DARK)],SAGE,19),Spacer(1,16)]
        elif kind=="kicker":
            story.append(para(text,12,16,True,DARK,after=9))
        elif kind=="title":
            story.append(para(text,24,29,True,DARK,after=13))
        elif kind=="lead":
            if is_short:
                story.append(para(text,16,22,True,DARK,after=15))
            else:
                story.append(para(text,14,19,False,DARK,after=10))
        elif kind=="heading":
            q=para(text,15,19,True,DARK,after=7);q.style.keepWithNext=True
            story += [Spacer(1,7),q]
        elif kind=="subject":
            story += [single_panel([para(text,16,21,True,DARK)],SAGE,12),Spacer(1,16)]
        elif kind=="cta_panel":
            head,body=text.split("\n",1)
            story += [Spacer(1,8),single_panel([para(head,17.5,22,True,DARK,after=7),para(body,12.4,16.4,False,BODY)],SAGE,16),Spacer(1,10)]
        elif kind=="social_bullet":
            story.append(para("• "+text,12.4,17.5,False,BODY,after=5))
        elif kind=="callout":
            story += [Spacer(1,3),single_panel([para(text,12.3,16.4,False,DARK)],SAGE,13),Spacer(1,9)]
        elif kind=="visual_table":
            story += [grid(item),Spacer(1,12)]
        elif kind=="flow":
            if len(item["items"])!=3: raise ValueError("Diagram requires three conceptual stages")
            story += [Flow(item["items"]),Spacer(1,10)]
        elif kind=="official_link":
            url=item["url"]
            if url not in LINKS: raise ValueError("Unapproved editorial link")
            story.append(para('<link href="'+escape(url,quote=True)+'" color="#1B5840"><u>'+escape(text)+"</u></link>",11,15,raw=True,after=6))
        elif kind=="hashtags":
            story.append(para(text,11,15,True,DARK,after=12))
        else:
            size,leading=(12.5,18) if is_short else (12,16)
            story.append(para(text,size,leading,False,BODY,after=13 if is_short else 8))
    callback=lambda c,d:page_chrome(c,d,company,fmt)
    doc.build(story,onFirstPage=callback,onLaterPages=callback)
    expected=3 if fmt=="Product brochure" else (1 if is_short else 2)
    if doc.page!=expected:
        raise ValueError(f"Editorial layout needs review: {fmt} expected {expected} pages, got {doc.page}")
    return out.getvalue()
