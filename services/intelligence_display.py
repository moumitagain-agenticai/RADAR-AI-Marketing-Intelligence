"""Presentation-only fix for Agents 1–3; does not change their evidence gate."""
from io import BytesIO
import re
from services.guardrail_service import normalize_citations
from services.planning_service import registry
from services.professional_pdf import A4,MARGIN,GRID,MUTED,_styles,_inline,_story,_paginate,SimpleDocTemplate,Paragraph

def report_mode(report):
    m=re.search(r"(?m)^\*\*Evidence review status:\*\*\s*([^\n]+)",report)
    status=m.group(1).casefold() if m else ""
    if "controlled strategy draft" in status: return "Controlled strategy draft | human review required"
    if "withheld" in status or "no report released" in status or "no verified analysis released" in status or "generation failed" in status:
        return "Draft withheld / unavailable | no verified analysis"
    if "ai evidence review completed" in status: return "AI-reviewed draft | independent verification required"
    return "Strategy draft | independent verification required"

def format_intelligence_display(report):
    """Link known codes using the application's own source appendix, not outside lookup."""
    body,sep,tail=report.rpartition("\n\n## News Sources\n\n")
    if not sep: return report
    news,sep,profile=tail.partition("\n\n## Company Background Sources\n\n")
    if not sep: return report
    refs=registry({"sources":profile},{"sources":news})
    # The existing source record's alias resolves; use the canonical primary press release.
    old="https://ifr.org/news/five-million-robots-now-operate-in-factories-globally/1st-"
    canonical="https://ifr.org/ifr-press-releases/news/five-million-robots-now-operate-in-factories-globally"
    refs={k:(label,canonical if url==old else url,suffix) for k,(label,url,suffix) in refs.items()}
    missing=set()
    def link(k):
        if k not in refs:
            missing.add(k)
            return "unresolved evidence reference (manual check required)"
        label,url,_=refs[k]
        # Compact inline links; the full collected title remains in the appendix.
        label=label[:86].rstrip() + ("…" if len(label)>86 else "")
        return f"[{label}]({url})"
    def replace(prefix,body):
        prefix="P" if prefix.casefold().startswith("profile") else "N"
        values=[int(x) for x in re.findall(r"\d+",body)]
        for a,b in re.findall(r"P?(\d+)\s*[-–]\s*P?(\d+)",body,re.I):
            a,b=int(a),int(b)
            if b<a or b-a>100:
                missing.add("range")
                return "(unresolved evidence range; manual check required)"
            values.extend(range(a,b+1))
        return "("+"; ".join(link(prefix+str(i)) for i in dict.fromkeys(values))+")"
    normalized=normalize_citations(body)
    # One substitution pass only: never rescan titles/URLs inserted by link().
    citation=re.compile(r"\((profiles?|(?:news\s+)?sources?)\s+((?:P?\d+)(?:\s*(?:,|;|&|[-–]|\band\b)\s*P?\d+)*)\)|\b(profiles?|(?:news\s+)?sources?)\s+((?:P?\d+)(?:\s*(?:,|;|&|[-–]|\band\b)\s*P?\d+)*)",re.I)
    def resolve(m):
        prefix,body=(m[1],m[2]) if m[1] else (m[3],m[4])
        return replace(prefix,body)
    rendered=citation.sub(resolve,normalized)
    if missing:
        rendered+="\n\n**Reference display note:** One or more references could not be resolved against the collected evidence. Do not rely on those claims without manual review."
    profile=re.sub(r"(?m)^- \(Profile P\d+\)\s*","- ",profile).replace(old,canonical)
    return rendered+"\n\n## News Sources\n\nCollected headlines and links; some Google News redirects. Full articles not independently verified.\n\n"+news+"\n\n## Company Background Sources\n\nCollected background records; not all are used as evidence in this draft.\n\n"+profile

def generate_intelligence_pdf(title,report,mode):
    buf=BytesIO();styles=_styles()
    doc=SimpleDocTemplate(buf,pagesize=A4,leftMargin=MARGIN,rightMargin=MARGIN,
                          topMargin=48,bottomMargin=46,title=title,author="RADAR")
    story=[Paragraph("RADAR",styles["brand"]),Paragraph(_inline(title),styles["title"])]
    story.extend(_story(report,styles,doc.width-12))
    def footer(canvas,document):
        w,_=A4
        canvas.saveState();canvas.setStrokeColor(GRID);canvas.line(MARGIN,31,w-MARGIN,31)
        canvas.setFillColor(MUTED);canvas.setFont("Helvetica",8)
        canvas.drawString(MARGIN,19,"RADAR | "+mode)
        canvas.drawRightString(w-MARGIN,19,f"Page {document.page}");canvas.restoreState()
    doc.build(_paginate(story,doc.width-12,doc.height-12),onFirstPage=footer,onLaterPages=footer)
    return buf.getvalue()
