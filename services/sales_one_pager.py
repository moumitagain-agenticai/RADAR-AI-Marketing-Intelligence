from pathlib import Path
from io import BytesIO
from copy import deepcopy
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph
from html import escape

FONT_DIR=Path(__file__).resolve().parent / 'fonts'
pdfmetrics.registerFont(TTFont('DMSans',str(FONT_DIR/'DMSans_400Regular.ttf')))
pdfmetrics.registerFont(TTFont('DMSansBold',str(FONT_DIR/'DMSans_700Bold.ttf')))
W,H=A4
M=35; WIDTH=W-2*M
WHITE=HexColor('#FFFFFF'); INK=HexColor('#253A35'); BODY=HexColor('#40534D')
GREEN=HexColor('#37745A'); DARK=HexColor('#1B5840'); SOFT=HexColor('#EAF4EE')
PALE=HexColor('#F5F8F4'); RULE=HexColor('#DCE9DF'); MUTE=HexColor('#60736A')
BLUE=HexColor('#EAF2F4'); OCHRE=HexColor('#F7F4EB')

# The approved CLX1 manufacturing collateral is a controlled copy template.
# Other products must use their own evidence catalogue and copy.
HEADLINE = "A new part shouldn't stop your shift."
SCENARIO = "Imagine your line is on schedule. A new part arrives with a shiny surface or unfamiliar shape. Now your team has to pause and check the setup."
SOLUTION_TITLE = "Meet CLX1"
SOLUTION = "CLX1 combines vision hardware and software to help robots perceive and handle objects. It is designed around challenging parts and changing conditions."
FEATURE_HEAD = "Built around real-world vision challenges"
CARDS = [
    ('shiny','Shiny parts','Designed to recognize reflective parts.','Evaluate difficult surface finishes.'),
    ('light','Changing light','Designed for changing lighting conditions.','Test vision under real factory lighting.'),
    ('depth','Depth and motion','CLX stereo vision was demonstrated for depth and motion tracking.','Explore moving or unfamiliar objects.'),
]
VALUE_HEAD = "What could change for your team?"
VALUES = ['More types of parts','Simpler changeovers','Better use of equipment']
QUALIFICATION = "Goals to test against your own line, not guaranteed results."
PROOF_HEAD = "Seen in a real-world demonstration"
PROOF = "At SusHi Tech Tokyo 2025, CynLr reported showing CLX stereo vision amid changing light and movement. This was a demonstration, not a factory performance test."
CTA_TITLE = "Show us the part your robot struggles with."
CTA_SUB = "Talk to CynLr about testing your application."
OFFICIAL_SITE = 'https://www.cynlr.com/'
CONTACT_PAGE = 'https://www.cynlr.com/contact-us'
EMAIL = 'contact@cynlr.com'
DEMO_SOURCE = 'https://www.cynlr.com/newsroom/sushitech-tokyo'
CONTACT_SOURCE = 'https://www.cynlr.com/terms-of-use'
LINKS = [
    ("Read the official demonstration story", DEMO_SOURCE),
    ("Request a demo", CONTACT_PAGE),
    ("Explore CLX1 at cynlr.com", OFFICIAL_SITE),
    ("General enquiries: " + EMAIL, "mailto:" + EMAIL),
]

def _claim(id, copy, source, feature, limitation, profile_id=None):
    return dict(id=id, profile_id=profile_id, type="Official manufacturer material",
                publisher="CynLr", source=source, copy=copy, feature=feature,
                differentiation=feature, limitation=limitation)

def sales_evidence():
    return [
        _claim('S0', SOLUTION, OFFICIAL_SITE, 'Vision hardware and software',
               'Manufacturer description; verify integrated handling and operating constraints.', 'P2'),
        _claim('S1', CARDS[0][2], OFFICIAL_SITE, 'Reflective parts',
               'Validate material, geometry and lighting; no guarantee.', 'P2'),
        _claim('S2', CARDS[1][2], OFFICIAL_SITE, 'Changing lighting',
               'The illumination range requires validation.', 'P2'),
        _claim('S3', CARDS[2][2], DEMO_SOURCE, 'CLX stereo vision demonstration',
               'Not version-specific CLX1 factory performance evidence.'),
        _claim('S4', PROOF, DEMO_SOURCE, 'Company-reported exhibition demonstration',
               'Not independent production or ROI evidence.'),
        _claim('S5', "General enquiries: " + EMAIL, CONTACT_SOURCE, 'Published general contact',
               'Not specifically a sales inbox.'),
    ]

def clx1_sales_blocks(*_):
    def b(text, kind, *tags, **extra):
        return dict(text=text, kind=kind, tags=list(tags), **extra)
    return [
        b(HEADLINE,'title','hook'),
        b(SCENARIO,'lead','hook','audience','pain','impact','application'),
        b("When a new part arrives: Different shape or finish (part variation); Can the robot see it? (perception check); Can it handle the part? (application test). Illustrative evaluation flow.",'paragraph','application'),
        b(SOLUTION_TITLE,'heading','brand'),
        b(SOLUTION,'paragraph','brand','solution','feature','evidence'),
        b(FEATURE_HEAD,'heading','usp'),
        *[b(title+"\n"+body+"\n"+value,'sales_feature','feature','usp','evidence','benefit') for _,title,body,value in CARDS],
        b(VALUE_HEAD,'heading'),
        *[b(value,'sales_value','value','benefit') for value in VALUES],
        b(QUALIFICATION,'paragraph'),
        b(PROOF_HEAD,'heading'),
        b(PROOF,'paragraph','evidence'),
        b(LINKS[0][0],'official_link',url=LINKS[0][1]),
        b(CTA_TITLE,'heading','cta'),
        b(CTA_SUB,'paragraph','cta'),
        *[b(label,'official_link','cta',url=url) for label,url in LINKS[1:]],
    ]


def p(text,size=11,leading=None,bold=False,color=BODY):
    return Paragraph(escape(text).replace('\n','<br/>'),ParagraphStyle(
        'p',fontName='DMSansBold' if bold else 'DMSans',fontSize=size,
        leading=leading or size*1.32,textColor=color,splitLongWords=1))
def height(text,w,size=11,leading=None,bold=False,color=BODY):
    return p(text,size,leading,bold,color).wrap(w,H)[1]
def draw(c,text,x,y,w,size=11,leading=None,bold=False,color=BODY):
    para=p(text,size,leading,bold,color)
    _,h=para.wrap(w,H)
    para.drawOn(c,x,y-h)
    return y-h

def workflow(c,x,top,w,h):
    # An original, conceptual decision flow, without any product representation.
    c.setFillColor(PALE);c.roundRect(x,top-h,w,h,12,stroke=0,fill=1)
    draw(c,"When a new part arrives",x+13,top-12,w-26,12.7,16,True,DARK)
    items = [
        ("new","Different shape or finish","Part variation"),
        ("see","Can the robot see it?","Perception check"),
        ("test","Can it handle the part?","Application test"),
    ]
    start=top-36; bh=32; step=39
    for i,(typ,main,sub) in enumerate(items):
        yy=start-i*step; bx=x+13; bw=w-26
        c.setFillColor(WHITE);c.roundRect(bx,yy-bh,bw,bh,7,stroke=0,fill=1)
        c.setStrokeColor(GREEN);c.setLineWidth(1.4);c.setLineCap(1);c.setLineJoin(1)
        ix=bx+12; iy=yy-16
        if typ=="new":
            c.rect(ix,iy-5,10,10,stroke=1,fill=0)
            c.circle(ix+18,iy,5,stroke=1,fill=0)
        elif typ=="see":
            eye=c.beginPath();eye.moveTo(ix,iy);eye.curveTo(ix+7,iy+9,ix+17,iy+9,ix+25,iy);eye.curveTo(ix+17,iy-9,ix+7,iy-9,ix,iy);eye.close();c.drawPath(eye,stroke=1,fill=0);c.circle(ix+12.5,iy,3.5,stroke=1,fill=0)
        else:
            c.roundRect(ix+4,iy-8,17,16,2,stroke=1,fill=0)
            c.line(ix+8,iy,ix+12,iy-4);c.line(ix+12,iy-4,ix+18,iy+4)
        draw(c,main,bx+44,yy-3,bw-52,10.9,13,True,INK)
        draw(c,sub,bx+44,yy-17,bw-52,9.4,12,False,MUTE)
        if i<2:
            ax=x+w/2; ay=yy-bh
            c.line(ax,ay-1,ax,ay-6);c.line(ax-3,ay-3,ax,ay-6);c.line(ax+3,ay-3,ax,ay-6)
    draw(c,"Illustrative evaluation flow",x+13,top-h+17,w-26,9.3,11,False,MUTE)
def icon(c,typ,x,y):
    # Minimal line motifs aid interpretation, not a depiction of actual hardware.
    c.saveState(); c.translate(x,y); c.setLineWidth(1.6)
    c.setStrokeColor(GREEN); c.setFillColor(GREEN); c.setLineCap(1); c.setLineJoin(1)
    if typ=='shiny':
        q=c.beginPath(); q.moveTo(0,8); q.lineTo(8,15); q.lineTo(22,13); q.lineTo(29,5); q.lineTo(22,-1); q.lineTo(8,0); q.close()
        c.drawPath(q,stroke=1,fill=0)
        c.line(8,15,14,7); c.line(14,7,29,5); c.line(14,7,8,0)
        c.line(27,18,27,27); c.line(22.5,22.5,31.5,22.5)
    elif typ=='light':
        c.circle(15,10,7,stroke=1,fill=0)
        import math
        for i in range(8):
            a=i*math.pi/4
            c.line(15+10*math.cos(a),10+10*math.sin(a),15+14*math.cos(a),10+14*math.sin(a))
    else:
        c.circle(12,10,10,stroke=1,fill=0); c.circle(12,10,5,stroke=1,fill=0)
        c.line(26,10,36,10); c.line(32,14,36,10); c.line(32,6,36,10)
    c.restoreState()

def link(c,label,url,x,baseline,size=10.4,bold=False,color=DARK):
    font='DMSansBold' if bold else 'DMSans'
    c.setFont(font,size);c.setFillColor(color)
    width=pdfmetrics.stringWidth(label,font,size)
    c.drawString(x,baseline,label)
    c.setStrokeColor(color);c.setLineWidth(0.5)
    c.line(x,baseline-2,x+width,baseline-2)
    c.linkURL(url,(x-1,baseline-4,x+width+1,baseline+size+2),
              relative=0,thickness=0)
    return width

def render_clx1_sales_pdf(result):
    if result.get("blocks") != clx1_sales_blocks():
        raise ValueError("CLX1 approved template has changed. Review before publishing.")
    out=BytesIO()
    c=Canvas(out,pagesize=A4)
    c.setTitle('CynLr CLX1 - sales one-pager concept')
    c.setAuthor('RADAR')
    # Airy brand header, no heavy colour block
    c.setFillColor(WHITE);c.rect(0,0,W,H,stroke=0,fill=1)
    c.setFillColor(DARK);c.setFont('DMSansBold',22);c.drawString(M,H-42,'CynLr')
    c.setFillColor(MUTE);c.setFont('DMSans',11)
    c.drawRightString(W-M,H-38,'CLX1  |  Flexible factory automation')
    c.setStrokeColor(RULE);c.line(M,H-54,W-M,H-54)
    # Visual human-centric hero
    hero_top=H-72; gap=17; left=279; right=WIDTH-left-gap
    next_y=draw(c,HEADLINE,M,hero_top,left,27,32,True,INK)
    next_y=draw(c,SCENARIO,M,next_y-13,left,12.6,17.2,False,BODY)
    diagram_h=168
    workflow(c,M+left+gap,hero_top,right,diagram_h)
    y=min(next_y,hero_top-diagram_h)-16
    # Solution strip
    sol_title=SOLUTION_TITLE
    sol_body=SOLUTION
    pad=14; sh=height(sol_title,WIDTH-2*pad,16.5,20,True,DARK)+5+height(sol_body,WIDTH-2*pad,12,16)+2*pad
    c.setFillColor(SOFT);c.roundRect(M,y-sh,WIDTH,sh,10,stroke=0,fill=1)
    t=draw(c,sol_title,M+pad,y-pad,WIDTH-2*pad,16.5,20,True,DARK)
    draw(c,sol_body,M+pad,t-5,WIDTH-2*pad,12,16,False,BODY)
    y-=sh+17
    # feature-benefit pictorial cards
    y=draw(c,FEATURE_HEAD,M,y,WIDTH,17.5,22,True,INK)-10
    cards=CARDS
    g=11; cw=(WIDTH-2*g)/3; inset=12; tw=cw-2*inset
    # Align the feature headings and benefits across all three cards.
    head_h=height('Depth and motion',tw-25,12.3,15,True,DARK)
    head_h=max(20,head_h)
    body_h=max(height(b,tw,11.3,14.7) for _,h,b,v in cards)
    benefit_h=max(height(v,tw,11.2,14.5,True,GREEN) for _,h,b,v in cards)
    ch=inset+head_h+8+body_h+10+benefit_h+inset
    for i,(typ,title,body,value) in enumerate(cards):
        x=M+i*(cw+g)
        c.setFillColor([PALE,BLUE,OCHRE][i]);c.roundRect(x,y-ch,cw,ch,10,fill=1,stroke=0)
        c.saveState(); c.translate(x+inset,y-inset-15);c.scale(.64,.64)
        icon(c,typ,0,0);c.restoreState()
        draw(c,title,x+inset+26,y-inset-1,tw-26,12.3,15,True,DARK)
        body_top=y-inset-head_h-8
        draw(c,body,x+inset,body_top,tw,11.3,14.7,False,BODY)
        divider_y=body_top-body_h-5
        c.setStrokeColor(RULE);c.setLineWidth(.6);c.line(x+inset,divider_y,x+cw-inset,divider_y)
        draw(c,value,x+inset,body_top-body_h-10,tw,11.2,14.5,True,GREEN)
    y-=ch+16
    # Compact buyer outcomes, not implied product guarantees
    y=draw(c,VALUE_HEAD,M,y,WIDTH,17,21,True,INK)-8
    values=VALUES
    vg=9; vw=(WIDTH-2*vg)/3
    hs=[]
    for i,val in enumerate(values):
        x=M+i*(vw+vg)
        c.setFillColor(SOFT);c.circle(x+8,y-8,8,fill=1,stroke=0);c.setStrokeColor(GREEN);c.setLineWidth(1.5)
        c.line(x+4,y-8,x+7,y-11);c.line(x+7,y-11,x+12,y-5)
        hs.append(draw(c,val,x+22,y,vw-22,11.5,15,True,INK))
    y=min(hs)-5
    y=draw(c,QUALIFICATION,M,y,WIDTH,10.1,13.2,False,MUTE)-14
    # Real proof point, clearly attributed
    y=draw(c,PROOF_HEAD,M,y,WIDTH,14.4,18,True,DARK)-5
    y=draw(c,PROOF,M,y,WIDTH,11.2,14.8,False,BODY)
    link(c,*LINKS[0],M,y-13,10.8)
    y-=26
    # Soft CTA, no dark block
    title=CTA_TITLE
    sub=CTA_SUB
    pad=14
    x=M+pad; inner=WIDTH-2*pad
    hcta=height(title,inner,16.5,21,True,DARK)+5+height(sub,inner,11.5,15,False,BODY)+41+2*pad
    if y-hcta<34: raise ValueError(f'Page overflow: CTA bottom={y-hcta}')
    c.setFillColor(SOFT);c.roundRect(M,y-hcta,WIDTH,hcta,10,fill=1,stroke=0)
    ct=draw(c,title,x,y-pad,inner,16.5,21,True,DARK)
    ct=draw(c,sub,x,ct-5,inner,11.5,15,False,BODY)
    link(c,*LINKS[1],x,ct-15,11.8,True)
    link(c,*LINKS[2],x+219,ct-15,11.8,True)
    c.setFillColor(BODY);c.setFont('DMSans',11.1)
    prefix='General enquiries: '
    c.drawString(x,ct-34,prefix)
    link(c,EMAIL,'mailto:'+EMAIL,x+pdfmetrics.stringWidth(prefix,'DMSans',11.1),ct-34,11.1)
    c.setFont('DMSans',8.8);c.setFillColor(MUTE)
    c.drawString(M,20,'Marketing concept draft | Technical and marketing approval required')
    c.save()
    return out.getvalue()
