"""Agent 4: six independent content renderers with a shared evidence gate."""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import re

from services.content_marketing_service import (
    load_angle, choose_plan, ROLES, CTA, safe_display,
)
from services.guardrail_service import validate_inputs, prepare_news_evidence
from services.news_service import fetch_news
from services.sales_one_pager import clx1_sales_blocks, sales_evidence, QUALIFICATION, OFFICIAL_SITE, CONTACT_PAGE, EMAIL, CONTACT_SOURCE

from services.editorial_content import EDITORS, evidence_for, is_vision

CONTENT_FORMATS = (
    "Technical blog", "LinkedIn post", "B2B outreach email",
    "Product brochure", "Sales one-pager", "Technical explainer",
)

# The labels record intended coverage, not independent validation or approval.
COVERAGE = {
    "hook": "Hook and narrative opening",
    "audience": "Audience relevance",
    "pain": "Customer pain point (hypothesis)",
    "impact": "Business impact / decision context",
    "solution": "Solution approach",
    "feature": "Source-backed product feature or capability",
    "benefit": "Potential customer benefit",
    "usp": "Candidate differentiation (not proven unique)",
    "value": "Value proposition",
    "application": "Application / illustrative use case",
    "brand": "Company and positioning",
    "evidence": "Factual wording mapped to sources",
    "cta": "Call to action",
}

CHANNELS = {
    "Technical blog": ("Website or knowledge centre", "Engaged article visits; application enquiry clicks"),
    "LinkedIn post": ("Company LinkedIn page", "Relevant engagement; qualified enquiry clicks"),
    "B2B outreach email": ("Personalized outreach after contact and permission checks", "Positive replies / delivered emails; meetings booked"),
    "Product brochure": ("Product page, events or sales follow-up", "Brochure downloads; qualified product enquiries"),
    "Sales one-pager": ("Sales discussion or opportunity follow-up", "Qualified technical discussions; evaluation requests"),
    "Technical explainer": ("Technical resource centre or sales engineering follow-up", "Engaged reads; technical enquiries"),
}


def block(text, kind="paragraph", *tags):
    return {"text": text, "kind": kind, "tags": list(tags)}


def claim_block(claims):
    return block(" ".join(c["copy"] for c in claims), "paragraph",
                 "solution", "feature", "usp", "brand", "evidence")


def opening(a, plan):
    return a["hook"] if plan["hook"] == "question" else a["scenario"]


def technical_blog(a, c, p, r, call):
    other = a["scenario"] if p["hook"] == "question" else a["hook"]
    return [
        block(a["headline"], "title", "hook"),
        block(opening(a, p) + " " + other, "paragraph", "hook", "application"),
        block("Why the problem matters", "heading"),
        block(a["pain"] + " " + a["impact"], "paragraph", "pain", "impact"),
        block("For teams evaluating " + r["priority"] + ", the useful starting point is the application itself: what is the current workflow, what changes between tasks, and what would constitute an acceptable result? These questions help keep the technology discussion tied to the manufacturing requirement.", "paragraph", "audience"),
        block("A different way to approach the task", "heading"),
        block(a["solution"], "paragraph", "solution"),
        claim_block(c),
        block(a["technical"], "paragraph"),
        block("From a concept to an application", "heading"),
        block(a["use_case"] + " " + a["benefit"], "paragraph", "application", "benefit", "value"),
        block("A useful evaluation should start with the present process rather than a promise of improvement. Document the task, the nature of the variation and the operating conditions. Use these as a baseline for comparing what a proposed system can do and where additional engineering may be necessary.", "paragraph"),
        block("What should a technical discussion establish?", "heading"),
        block(a["validation"], "paragraph"),
        block("For the next step, " + r["evaluation"] + ". " + call[1], "paragraph", "cta"),
    ]


def linkedin_post(a, c, p, r, call):
    # Organic social copy: no outer report heading or citation clutter.
    return [
        block(a["hook"] if p["hook"] == "question" else a["scenario"], "paragraph", "hook"),
        block(a["pain"] + " " + a["impact"], "paragraph", "pain", "impact"),
        claim_block(c),
        block(a["benefit"] + " " + a["use_case"], "paragraph", "benefit", "value", "application"),
        block("Evaluating " + r["priority"] + "? " + call[0] + " with us.", "paragraph", "audience", "cta"),
        block(" ".join("#" + t for t in a["tags"]), "paragraph"),
    ]


def outreach_email(a, c, p, r, call):
    # The question is a hypothesis, not a claim about a particular recipient.
    return [
        block("Subject: " + a["email_subject"], "subject", "hook"),
        block("Hi [First name],"),
        block(a["email_pain"] if p["hook"] == "question" else a["scenario"] + " " + a["email_pain"], "paragraph", "hook", "pain", "application"),
        claim_block(c),
        block(a["use_case"] + " " + a["benefit"] + " Your priorities may include " + r["priority"] + ".", "paragraph", "impact", "audience", "benefit", "value", "application"),
        block(call[1], "paragraph", "cta"),
        block("Best regards,\n[Your name]\n[Company]"),
    ]


def product_brochure(a, c, p, r, call):
    return [
        block(a["label"], "title", "brand"),
        block(a["hook"] if p["hook"] == "question" else a["scenario"], "lead", "hook"),
        block("The application challenge", "heading"),
        block(a["pain"] + " " + a["impact"], "paragraph", "pain", "impact"),
        block("The solution approach", "heading"),
        claim_block(c),
        block("Distinctive capabilities", "heading"),
        *[block(x["feature"], "bullet", "feature", "usp") for x in c],
        block("Potential customer value", "heading"),
        block(a["benefit"], "paragraph", "benefit", "value"),
        block("Application to explore", "heading"),
        block(a["use_case"], "paragraph", "application"),
        block(call[0], "heading", "cta"),
        block("Start with " + r["priority"] + ". " + call[1], "paragraph", "audience", "cta"),
    ]


def sales_one_pager(a, c, p, r, call):
    return [
        block(a["sales_headline"], "title", "hook"),
        block(a["hook"] if p["hook"] == "question" else a["scenario"], "lead", "hook"),
        block("Your challenge", "heading"),
        block(a["pain"] + " " + a["impact"], "paragraph", "pain", "impact"),
        block("A solution to evaluate", "heading"),
        claim_block(c),
        block("Why consider this approach?", "heading"),
        *[block(x["differentiation"], "bullet", "feature", "usp") for x in c],
        block(a["benefit"], "paragraph", "benefit", "value"),
        block("Where to start", "heading"),
        block(a["use_case"] + " Focus on " + r["priority"] + ".", "paragraph", "application", "audience"),
        block("Next step: " + call[0], "heading", "cta"),
        block(call[1], "paragraph", "cta"),
    ]


def technical_explainer(a, c, p, r, call):
    return [
        block(a["label"] + ": a technical introduction", "title", "brand"),
        block(opening(a, p), "lead", "hook"),
        block("The engineering problem", "heading"),
        block(a["pain"] + " " + a["impact"], "paragraph", "pain", "impact"),
        block("Understand the principle", "heading"),
        block(a["technical"], "paragraph"),
        block("How the offering is described", "heading"),
        claim_block(c),
        block("These descriptions identify the application approach; they are not measurements of performance or a specification of the internal algorithms.", "paragraph"),
        block("Separate the engineering questions: what must the system perceive or navigate, what physical task must it execute, and how will the combined workflow be evaluated? For each, specify the operating conditions, acceptable failures and the observations needed to make a decision. This is an evaluation framework, not a claim about proprietary implementation.", "paragraph"),
        block("Illustrative application", "heading"),
        block(a["use_case"] + " " + a["benefit"], "paragraph", "application", "benefit", "value"),
        block("What needs to be established", "heading"),
        block(a["validation"], "paragraph", "audience"),
        block("In particular, " + r["evaluation"] + ". " + call[1], "paragraph", "audience", "cta"),
    ]


RENDERERS = dict(zip(CONTENT_FORMATS, (
    technical_blog, linkedin_post, outreach_email,
    product_brochure, sales_one_pager, technical_explainer,
)))


def as_markdown(blocks):
    lines = []
    for item in blocks:
        kind, value = item["kind"], item["text"]
        if kind == "visual_table":
            rows=[item["headers"], ["---"]*len(item["headers"]), *item["rows"]]
            value="\n".join("| "+" | ".join(cell.replace("|","/") for cell in row)+" |" for row in rows)
        elif kind == "flow":
            value="**Illustrative evaluation sequence (not internal product architecture)**\n\n"+" → ".join("**"+label+"**: "+desc for label,desc in item["items"])
        elif kind in ("title","hero","page_title"):
            value = "## " + value
        elif kind in ("heading","kicker"):
            value = "### " + value
        elif kind == "official_link":
            value = "[" + value + "](" + item["url"] + ")"
        elif kind == "sales_feature":
            label, body, benefit = value.split("\n")
            value = "**" + label + "**  \n" + body + "  \n" + benefit
        elif kind in ("bullet", "sales_value", "social_bullet"):
            value = "- " + value
        elif kind == "subject":
            value = "**" + value + "**"
        elif "\n" in value:
            value = value.replace("\n", "  \n")
        lines.append(value)
    return "\n\n".join(lines)


def as_text(blocks, include_links=False):
    return "\n\n".join(
        ("- " if b["kind"] in ("bullet", "sales_value", "social_bullet") else "") + b["text"]
        + (" (" + b["url"] + ")" if include_links and b["kind"] == "official_link" and not b["url"].startswith("mailto:") else "")
        for b in blocks)



@lru_cache(maxsize=24)
def _cached_news(company, days, bucket):
    # Headlines are background only. Never fed to the content selector.
    articles = fetch_news('"' + company.replace('"', '') + '"', limit=5, max_age_days=days)
    return prepare_news_evidence(articles)


def _review_header(company, audience, topic, fmt, days):
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    return (
        "**INTERNAL REVIEW - NOT APPROVED FOR PUBLICATION**\n\n"
        f"**Company:** {safe_display(company)}\n\n"
        f"**Audience requested:** {safe_display(audience)}\n\n"
        f"**Topic and objective requested:** {safe_display(topic)}\n\n"
        f"**Format:** {fmt}\n\n"
        f"**News context window:** {start:%d %b %Y %H:%M} to {now:%d %b %Y %H:%M} UTC\n\n"
    )


def _review(header, a, claims, p, plan_status, blocks, notes, news, news_status, fmt):
    tags = {tag for item in blocks for tag in item["tags"]}
    lines = [
        header,
        "## Content plan",
        f"- Editorial focus: {a['label']}.",
        f"- Audience lens: {p['role']} (inferred from the audience input, validate with marketing).",
        ("- Hook style: approved manufacturing narrative. CTA: application discussion." if p.get("fixed_sales") else "- Hook and CTA: channel-specific CLX1 copy; application discussion." if p.get("short_vision") else f"- Hook style: {p['hook']}. CTA: {CTA[p['cta']][0]}."),
        f"- Planning mode: {plan_status}",
        "- Strategy: hypothetical customer challenge, source-backed solution description, potential value and a next step.",
        "- The objective and requested topic guide the selection of a controlled angle; the free-text request is not reproduced as a factual claim.",
        "## Claim register",
        f"Catalogue review date: {a['reviewed_on']}. Manufacturer descriptions and announcements are not independently verified performance, availability or competitive superiority.",
    ]
    for claim in claims:
        lines.extend([
            f"### {claim['id']} / " + (f"Profile {claim['profile_id']}" if claim["profile_id"] else "Agent 4 supplemental source"),
            f"- Copy: {claim['copy']}",
            f"- Source: [{claim['publisher']} - {claim['type']}]({claim['source']})",
            f"- Differentiation candidate: {claim['differentiation']}.",
            "- Review action: confirm current wording, applicable product scope and permission to publish with the product owner.",
        ])
        if claim.get("limitation"):
            lines.append("- Evidence limitation: " + claim["limitation"])
    lines.extend([
        "## Strategy and evidence gaps",
        "- Pain point, scenario and potential benefit are illustrative hypotheses, not verified customer facts.",
        "- No comparative proof that these features are unique or superior. Validate competitor evidence before making a comparative USP claim.",
        "- No measured ROI, savings, performance, pricing, safety certification, customer testimonial, deployment outcome or guaranteed benefit is established by this draft.",
        f"- Application to validate: {a['validation']}",
        "- Confirm the selected topic, exact product, audience and brand voice before use.",
        *[f"- {note}" for note in notes],
        "## Content structure check",
        "Presence of these components is checked from controlled content blocks. This is not factual or editorial approval.",
        *[f"- {label}: {'Included' if tag in tags else 'Needs review'}." for tag, label in COVERAGE.items()],
        "## Distribution and measurement",
        f"- Suggested channel: {CHANNELS[fmt][0]}.",
        f"- Proposed KPIs: {CHANNELS[fmt][1]}.",
        *(["- Suggested SEO topic phrases: " + ", ".join(a["keywords"][:3]) + ". Search volume and ranking potential not verified."] if fmt == "Technical blog" else []),
        "- Baseline and target unknown. Review channel or CRM data after publication; no sending or publishing is performed by RADAR.",
        "## Recent news context - not used as product proof",
        f"- {news_status}",
        f"- {news['count']} unique source links; {news['overlap_groups']} possible overlapping coverage groups. Headlines are not independently verified full articles.",
        news["sources"] or "No recent news sources available.",
        "## Required release approval",
        "- Technical/product owner: verify every feature, source, scope, application and limitation.",
        "- Marketing owner: verify audience fit, messaging, storytelling, CTA and brand voice.",
        "- For outreach, confirm contact details, permissions and appropriate local rules. No message has been sent.",
        "**Status: draft only; human review required.**",
    ])
    return "\n\n".join(lines)


def analyze_technical_content(company, audience, topic, content_format, max_age_days=30):
    """Return clean content, its separate review and metadata for the UI."""
    errors = validate_inputs({"company name": company, "target audience": audience,
                             "content topic and objective": topic}, max_age_days)
    if content_format not in CONTENT_FORMATS:
        errors.append("Choose a supported content format.")
    if errors:
        return {"draft": "", "text": "", "blocks": [], "review": "", "error": " ".join(errors)}
    company, audience, topic = (s.strip() for s in (company, audience, topic))
    header = _review_header(company, audience, topic, content_format, max_age_days)
    try:
        angle, claims, gap = load_angle(company, topic)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        angle, claims, gap = None, [], "The reviewed evidence catalogue could not be loaded. Check the installed files."
    if not angle:
        return {"draft": "", "text": "", "blocks": [], "error": "",
                "review": header + "## Evidence gap\n\n" + gap +
                "\n\nNo promotional draft generated. Human-reviewed product evidence is required.",
                "status": gap, "company": company, "format": content_format}
    plan, status = choose_plan(audience, topic, angle, content_format)
    frozen = (content_format == "Sales one-pager" and angle["company"] == "CynLr"
              and angle["key"] == "vision"
              and bool(re.search(r"manufactur|plant|automation|engineer|production|operations|factory|robotic", audience, re.I))
              and bool(re.search(r"\bclx1?\b|object intelligence|vision", topic, re.I)))
    if frozen:
        plan["fixed_sales"] = True
        status += " | Approved CLX1 editorial baseline (manufacturing audience; external release still requires review)."
    editorial = content_format in EDITORS
    if editorial:
        if is_vision(angle) and content_format in {"LinkedIn post","B2B outreach email"}:
            plan["short_vision"] = True
        claims = evidence_for(angle, claims, content_format)
        blocks = EDITORS[content_format](angle, claims, plan, ROLES[plan["role"]], CTA[plan["cta"]])
        status += " | Dedicated editorial format (draft; review before release)."
    else:
        blocks = clx1_sales_blocks() if frozen else RENDERERS[content_format](angle, claims, plan, ROLES[plan["role"]], CTA[plan["cta"]])
    if frozen:
        claims = sales_evidence()
    elif angle["company"] == "CynLr":
        # Allowlisted official contact details, never generated by an LLM.
        contact_links = [
            dict(text="Learn more at cynlr.com",kind="official_link",tags=["cta"],url=OFFICIAL_SITE),
            dict(text="General enquiries: "+EMAIL,kind="official_link",tags=["cta"],url="mailto:"+EMAIL),
        ]
        if editorial and content_format == "LinkedIn post":
            blocks[-1:-1] = contact_links
        else:
            blocks += contact_links
    copy = as_text(blocks)
    checked_copy = copy.replace(QUALIFICATION, "") if frozen else copy
    # Guard against catalogue mistakes and unexpected changes. Exact approved
    # descriptions must be present; no AI-written URL or claim may enter copy.
    if (not all(c["copy"] in copy for c in claims)
            or re.search(r"https?://|\bsoftware.only\b|\b(?:guaranteed|world's first|zero downtime)\b|\d+\s*%", checked_copy, re.I)):
        return {"draft": "", "text": "", "blocks": [], "error": "",
                "review": header + "Draft blocked by the factual wording check. Review the catalogue.",
                "status": "Draft blocked by the factual wording check.", "company": company, "format": content_format}
    notes = []
    if editorial:
        notes.append("Dedicated format, controlled editorial copy and illustrative workflow. No original product photos are included without approved assets.")
        if content_format == "Technical blog":
            notes.append("Suggested SEO meta description: Explore "+angle["label"]+" and the practical questions to evaluate before a manufacturing application.")
    if frozen:
        notes.append("Uses the approved CLX1 manufacturing one-pager copy and illustrative flow; review audience and application fit. No automatic personalization of the approved words.")
        notes.append("Official demo and contact links: " + CONTACT_PAGE + " | " + CONTACT_SOURCE)
    elif angle["company"] == "CynLr":
        notes.append("Published general enquiry email: [" + EMAIL + "](" + CONTACT_SOURCE + "). This is not a dedicated sales address.")
    if re.search(r"\b(?:roi|price|pricing|cost savings|certif|performance|customer|case study|specification|comparison|competitor|funding|revenue)", topic, re.I):
        notes.append("The supplied objective may request details requiring further evidence; unsupported numbers, comparisons, customer claims and specifications are intentionally omitted.")
    if re.search(r"\bcyro\b", topic, re.I) and angle["key"] == "vision":
        notes.append("CLX1 is the main focus. CyRo-specific features were not included; generate a separate CyRo draft for that product.")
    if angle["key"] == "cyro" and re.search(r"\b(?:clx1|clx)\b", topic, re.I):
        notes.append("CyRo is the main focus; CLX1-specific features are not conflated with it.")
    try:
        news = _cached_news(angle["company"], max_age_days, int(datetime.now(timezone.utc).timestamp() // 600))
        news_status = "Headline retrieval completed (cached for up to ten minutes)."
    except Exception:
        news = prepare_news_evidence([])
        news_status = "News retrieval unavailable. The sourced background draft is unaffected."
    review = _review(header, angle, claims, plan, status, blocks, notes, news, news_status, content_format)
    return {"draft": as_markdown(blocks), "text": as_text(blocks, include_links=True), "blocks": blocks,
            "review": review, "status": status, "error": "",
            "company": angle["company"], "format": content_format,
            "focus": angle["label"], "claim_ids": [c["id"] for c in claims]}
