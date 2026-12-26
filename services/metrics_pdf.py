"""Readable deterministic dashboard report and real chart from channel values."""
from io import BytesIO
from reportlab.lib import colors
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.platypus import LongTable, TableStyle, CondPageBreak
from services.professional_pdf import A4,MARGIN,GRID,MUTED,_styles,_inline,_story,_paginate,SimpleDocTemplate,Paragraph

def _chart_num(v,kind="amount"):
    if v is None:return "N/A"
    if abs(v)>=1000000000:return f"{v:.3E}"+("%" if kind=="pct" else "")
    return f"{v:,.2f}"+("%" if kind=="pct" else "")

def channel_chart(rows,currency,width):
    # Use actual spend, no fabricated axis or chart value.
    ys=[(r["channel"],r["spend"]) for r in rows]
    if not ys: return None
    h=28+len(ys)*15
    d=Drawing(width,h)
    d.add(String(0,h-13,f"Channel spend ({currency})",fontName="Helvetica-Bold",fontSize=11,fillColor=colors.HexColor("#205845")))
    maxv=max(v for c,v in ys)
    left=96; right=112; usable=max(70,width-left-right)
    for i,(label,v) in enumerate(ys):
        y=h-29-i*15
        d.add(String(0,y+2,label,fontName="Helvetica",fontSize=9,fillColor=colors.HexColor("#20372D")))
        d.add(Rect(left,y-1,usable,11,fillColor=colors.HexColor("#e7eee9"),strokeColor=None))
        if maxv>0 and v>0:
            d.add(Rect(left,y-1,usable*float(v/maxv),11,fillColor=colors.HexColor("#24815d"),strokeColor=None))
        d.add(String(left+usable+5,y+1,_chart_num(v),fontName="Helvetica",fontSize=8.5))
    return d

def signed_roi_chart(rows,category,width):
    data=[(r[category],r.get("marketing_roi")) for r in rows]
    if not data:return None
    h=32+len(data)*17
    d=Drawing(width,h)
    green=colors.HexColor("#24815D");red=colors.HexColor("#AB5546")
    d.add(String(0,h-13,"Estimated contribution ROI (%)",fontName="Helvetica-Bold",fontSize=11,fillColor=green))
    left=96;right=112;usable=width-left-right
    values=[v for _,v in data if v is not None]+[0]
    lo,hi=min(values),max(values)
    span=hi-lo or 1
    zero=left+usable*float(-lo/span)
    from reportlab.graphics.shapes import Line
    d.add(Line(zero,0,zero,h-24,strokeColor=colors.HexColor("#73877F"),strokeWidth=.7))
    for i,(name,v) in enumerate(data):
        y=h-30-i*17
        d.add(String(0,y+2,name,fontSize=9,fillColor=colors.HexColor("#20372D")))
        if v is not None:
            end=left+usable*float((v-lo)/span)
            if end!=zero:d.add(Rect(min(zero,end),y-1,abs(end-zero),11,fillColor=green if v>=0 else red,strokeColor=None))
        d.add(String(left+usable+5,y+1,_chart_num(v,"pct"),fontSize=8.5))
    return d

def stage_chart(t,width):
    rows=[("Leads",t["leads"]),("Qualified leads",t["qualified_leads"]),("Acquired customers",t["customers"])]
    h=88;d=Drawing(width,h);green=colors.HexColor("#24815D")
    d.add(String(0,h-13,"Recorded stage volumes (not a tracked funnel)",fontName="Helvetica-Bold",fontSize=11,fillColor=green))
    maxv=max(v for _,v in rows) or 1
    left=125;usable=width-left-80
    for i,(name,v) in enumerate(rows):
        y=h-30-i*17
        d.add(String(0,y+2,name,fontSize=9))
        d.add(Rect(left,y-1,usable,11,fillColor=colors.HexColor("#E7EEE9"),strokeColor=None))
        if v:d.add(Rect(left,y-1,usable*float(v/maxv),11,fillColor=green,strokeColor=None))
        d.add(String(left+usable+5,y+1,f"{v:,.0f}",fontSize=8.5))
    return d

def generate_metrics_pdf(title,report,rows,currency,demo=False,result=None):
    buffer=BytesIO();styles=_styles()
    styles["body"].spaceAfter=4;styles["bullet"].spaceAfter=3;styles["main"].spaceBefore=10;styles["main"].spaceAfter=5
    doc=SimpleDocTemplate(buffer,pagesize=A4,leftMargin=MARGIN,rightMargin=MARGIN,topMargin=42,bottomMargin=42,title=title,author="RADAR")
    story=[Paragraph("RADAR",styles["brand"]),Paragraph(_inline(title),styles["title"])]
    content=_story(report,styles,doc.width-12)
    for item in content:
        if isinstance(item,LongTable):
            item.setStyle(TableStyle([("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
            item.spaceAfter=6
    width=doc.width-12
    chart=channel_chart(rows,currency,width)
    def insert_before(heading,drawing):
        if drawing is None:return
        for i,item in enumerate(content):
            if isinstance(item,Paragraph) and item.getPlainText()==heading:
                content.insert(i,drawing);return
        content.append(drawing)
    if result is not None:
        if "scenarios" in result:
            insert_before("Scenario comparison",chart)
            insert_before("Decision and review actions",signed_roi_chart(result["scenarios"],"name",width))
        else:
            insert_before("Channel performance",stage_chart(result["totals"],width))
            insert_before("Plan versus performance",chart)
            insert_before("Data and performance checks",signed_roi_chart(result["channels"],"channel",width))
    else:
        insert_before("Metric definitions and limitations" if "Metric definitions and limitations" in report else "Definitions and limitations",chart)
    # Prevent one-row scenario/action tables at the bottom of a page when the
    # complete short table can fit on the following page without reducing type.
    for i in range(len(content)-2,-1,-1):
        heading=content[i];next_item=content[i+1]
        if isinstance(heading,Paragraph) and isinstance(next_item,LongTable) and heading.getPlainText() in ("Scenario comparison","Scenario decision gates","Priority action register"):
            _,height=next_item.wrap(width,doc.height)
            extra=heading.wrap(width,doc.height)[1]+heading.getSpaceBefore()+heading.getSpaceAfter()+8
            if height+extra<doc.height*.64:
                content.insert(i,CondPageBreak(height+extra))
    story.extend(content)
    def footer(canvas,document):
        w,_=A4
        canvas.saveState(); canvas.setStrokeColor(GRID);canvas.line(MARGIN,31,w-MARGIN,31)
        canvas.setFillColor(MUTED);canvas.setFont("Helvetica",8)
        canvas.drawString(MARGIN,19,"RADAR | "+("Illustrative / demo data" if demo else "User-supplied data; not independently verified"))
        canvas.drawRightString(w-MARGIN,19,f"Page {document.page}");canvas.restoreState()
    doc.build(_paginate(story,doc.width-12,doc.height-12),onFirstPage=footer,onLaterPages=footer)
    return buffer.getvalue()
