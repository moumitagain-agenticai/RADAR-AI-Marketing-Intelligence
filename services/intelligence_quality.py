"""Agents 1–3 only: evidence enrichment and bounded draft-quality gate.

No new dependencies. Reviewed background is dated and not live verification.
Scoped fallback drafts are curated strategies, not AI-generated analyses of the latest news.
"""
from datetime import date
import re
from services.company_profile_service import build_company_context
from services.guardrail_service import prepare_news_evidence, generate_checked_report, check_report

REVIEWED = date(2026, 12, 25)
EVENT_START = date(2027, 1, 21)
EVENT_END = date(2027, 1, 27)

# Supplement, rather than overwrite, the existing company knowledge base.
# Profile IDs intentionally distinct from the frozen Agent 4 and existing P1–P8.
SUPPLEMENT = {
    "P101": ("IFR – World Robotics 2026", "International Federation of Robotics",
             "https://ifr.org/news/five-million-robots-now-operate-in-factories-globally/1st-",
             "Market background: India installed about 10,500 industrial robots in 2025, up 15% year-on-year; sixth worldwide. The annual installation CAGR for 2020–2025 was 27%. These are installations, not CynLr sales or market size in money."),
    "P102": ("IMTEX 2027 – official event schedule", "IMTMA",
             "https://www.imtex.in/about-the-event.php",
             "Scheduled for 21–27 January 2027 at BIEC, Bengaluru. Not proof of CynLr participation, speaking slots or booth availability."),
    "P103": ("UR AI Accelerator", "Universal Robots",
             "https://www.universal-robots.com/products/ai-accelerator/",
             "Universal Robots describes its AI Accelerator as a hardware and software platform supporting AI applications on UR Series and e-Series cobots, including computer vision. Do not characterize Teradyne Robotics as hardware-only."),
    "P104": ("Bengaluru R&D and customer center", "Universal Robots",
             "https://www.universal-robots.com/news-and-media/news-center/teradyne-robotics-opens-bengaluru-r-d-hub-bringing-its-robotics-and-ai-technology-closer-to-customers-and-partners-in-india/",
             "Announced/opened 18 December 2026: Bengaluru center includes physical AI, perception, application testing, training and service; the announcement highlights electronics manufacturing. This is not proof of future growth, delivery speed or competitor superiority."),
    "P105": ("CynLr product status", "CynLr",
             "https://www.cynlr.com/",
             "As observed 25 December 2026, Mantroid is labelled Coming Soon. CyNoid is described as mobile; do not state its exact arm count because homepage and product-page descriptions differ. Listed features are manufacturer descriptions, not independent test results."),
    "P106": ("Reported Jaka patent proceedings", "Yicai Global",
             "https://www.yicaiglobal.com/news/chinas-jaka-robotics-sues-us-teradyne-as-patent-row-escalates",
             "Published 23 December 2026: Yicai reports two patent cases against Chinese subsidiaries of Teradyne Robotics and two distributors. It reports cases were accepted 23 November 2026 and had not gone to trial. No court outcome is established by this article. Do not infer CynLr is free of legal disputes or use litigation as marketing proof.")
}

def _india_robotics(text):
    low = text.casefold()
    return bool(re.search(r"\bindia(?:n)?\b", low) and re.search(r"\b(robot\w*|automation|manufactur\w*)\b", low))

def enriched_context(now, *queries):
    base = build_company_context(*queries)
    matches = set(base.get("matched_companies", []))
    combined = " ".join(str(q) for q in queries if q)
    ids = []
    if _india_robotics(combined):
        ids.extend(("P101", "P102"))
    if "CynLr" in matches:
        ids.append("P105")
    if "Teradyne Robotics" in matches:
        ids.extend(("P103", "P104", "P106"))
    if now.date() < REVIEWED:
        ids = []
    base["ids"] = list(base["ids"]) + ids
    for fact_id in ids:
        title, publisher, url, statement = SUPPLEMENT[fact_id]
        base["context"] += f"\n[{fact_id}] Reviewed {REVIEWED}: {statement} Publisher: {publisher}."
        base["sources"] += f"\n- (Profile {fact_id}) [{title}]({url}) - {publisher}. Reviewed {REVIEWED}."
    if ids:
        base["status"] += "; dated supplemental evidence loaded"
    return base

def news_context(articles):
    result = prepare_news_evidence(articles)
    # Keep every valid link; don't confuse distinct publishers with distinct events.
    entries = result["context"].split("\n\n")
    known_groups = {}
    for entry in entries:
        headline = entry.split("\n")[0].casefold()
        source = re.match(r"\[(\d+)\]", headline)
        if not source:
            continue
        key = None
        if "cynlr" in headline and "tech mahindra" in headline and re.search(r"partner|deploy|bring|automation|manufactur", headline):
            key = "CynLr–Tech Mahindra partnership coverage"
        if "teradyne robotics" in headline and re.search(r"bengaluru|bangalore", headline) and re.search(r"r\s*&\s*d|research|center|centre|facilit", headline):
            key = "Teradyne Robotics Bengaluru center coverage"
        if key:
            known_groups.setdefault(key, []).append(source.group(1))
    groups = [(key, members) for key, members in known_groups.items() if len(members) > 1]
    if groups:
        result["context"] += "\n\nPossible repeated coverage of known announcements (not independent events):\n" + "\n".join(f"- {key}: sources {', '.join(members)}" for key, members in groups)
    result["known_groups"] = len(groups)
    return result

def event_instruction(now, ids):
    if "P102" not in ids:
        return "Do not provide event dates or schedule event-specific actions without explicit dated evidence."
    today = now.date()
    if today > EVENT_END:
        return "IMTEX 2027 has ended relative to the plan start. Do not recommend preparing for or attending the past event."
    offset = (EVENT_START - today).days
    if offset <= 0:
        return "IMTEX 2027 is underway; only suggest feasible visitor participation if confirmed, otherwise follow-up."
    return (f"IMTEX starts {offset} days after the plan start ({today}). "
            "Preparation must occur before 21 Jan 2027, attendance only 21–27 Jan, subject to approval and registration. "
            "If too late for a booth, consider visitor meetings only; never assume exhibition space.")

QUALITY_RULES = """
ADDITIONAL RELEASE CRITERIA:
- Do not use an absence of reported litigation, patents, contracts or an ABM program as a factual absence. Never recommend giving a legal-risk-free assurance or attacking a competitor over allegations. Use a neutral legal-monitoring note only.
- Never invent a pilot, testimonial, percentage improvement, comparative advantage, ROI guarantee, or technical compatibility. Report a proposed pilot metric as something to measure, not a result. Avoid claiming sales, support availability, product bundles, distributor financing or partner access or staffing unless evidenced.
- For SWOT use a complete four-quadrant structure for EACH company; classify limitations in available evidence as unknown, not established weaknesses.
- Named third-party organizations are not proposed or confirmed partners unless specifically supplied as user candidates; use partner categories and qualification criteria instead.
- For KPIs use explicit units and denominators; mark unknown baselines unknown. Targets are proposed and must be reconciled with plan milestones. Do not invent financial targets, pricing or allocation without inputs. If a target is a count, distinguish registrations, actual attendees, qualified meetings and orders.
- Rank recommended actions by buyer pain, proposed fit, decision role, evidence, feasibility, and validation. A plan is a proposed action, not an approved commitment. Use conditional language for partner activity, co-branding, product availability, demos, trials, and events.
- Use exact section headings. Do not infer event dates from publication dates. Treat a news headline as a report, not a verified fact. The calendar note governs 30-60-90-day execution.
"""

def _normal_heading(s):
    s = re.sub(r"^[#*\s]+", "", s).rstrip("*: ")
    s = re.sub(r"^\d+[.)]\s*", "", s)
    s = re.sub(r"[\u2010-\u2015\u2212\u00ad]", "-", s)
    # tolerate spacing, capitalization and bold wrappers
    return re.sub(r"[^a-z0-9]", "", s.casefold())

def missing_sections(report, sections):
    headings = {_normal_heading(line) for line in report.splitlines()
                if line.lstrip().startswith(("#", "**"))}
    return [s for s in sections if _normal_heading(s) not in headings]

def risk_flags(report, sections, now=None):
    flags = []
    if missing_sections(report, sections):
        flags.append("Required sections absent or not recognizable.")
    if re.search(r"(?i)\brisk[ -]free\b|\babsence of (?:ongoing |known )?litigation\b|\bno (?:known |ongoing )?litigation (?:exists|against)\b|\bhardware[ -]only\b", report):
        flags.append("Potential unsupported legal assurance or misleading competitor characterization.")
    if re.search(r"(?i)\b(?:proven|validated|demonstrated) in (?:a |the )?(?:tech )?mahindra pilot\b|\b(?:no|nonexistent) existing ABM program\b", report):
        flags.append("Unsupported pilot or internal program claim.")
    if re.search(r"(?i)\b(?:cut|reduce|improve|increase|save|boost)\b[^.\n|]{0,65}\b\d+(?:\.\d+)?\s*%", report):
        flags.append("Potential quantified performance promise requiring evidence.")
    if re.search(r"(?i)\b(?:retrofit|compatible with)\b[^.\n|]{0,55}\b(?:all|any|every)\b[^.\n|]{0,40}\brobot", report):
        flags.append("Potential unsupported universal integration claim.")
    if now and "imtex" in report.casefold():
        # Target the observed late-planning error without trying to infer all
        # calendaring semantics from free text.
        remaining = (EVENT_START - now.date()).days
        for line in report.splitlines():
            if re.search(r"(?i)imtex", line) and re.search(r"(?i)prepar|register|booth|attend", line):
                if remaining < 0 and now.date() > EVENT_END and not re.search(r"(?i)past|ended|follow.up|do not|no longer",line):
                    flags.append("Potential past-event scheduling conflict.")
                if 0 <= remaining <= 35 and re.search(r"(?i)(?:day[s]?\s*)?61\s*[-–—]\s*90", line):
                    flags.append("Potential event scheduled too late in action plan.")
    if "SWOT Analysis" in sections:
        # require every dimension; a heading alone cannot establish completeness
        for name in ("strength", "weakness", "opportunit", "threat"):
            if not re.search(name, report, re.I):
                flags.append("SWOT dimension missing: " + name)
    return flags

def checked_intelligence(model_call, prompt, news, profile, sections, now, fallback=None, fallback_label=None):
    extra = QUALITY_RULES + "\nPlan start: " + str(now.date()) + ". " + event_instruction(now, profile["ids"])
    result = generate_checked_report(model_call, prompt + "\n\n" + extra, news["count"], profile["ids"])
    report = result["report"]
    skipped=result.get("evidence_only",False)
    flags = [] if skipped else risk_flags(report, sections, now)
    incomplete = bool(result["issues"]) or "review completed" not in result["status"]
    if flags or incomplete:
        reasons = list(dict.fromkeys(flags + result["issues"] + (["AI review not confirmed complete."] if incomplete and not skipped else [])))
        if fallback:
            safe = fallback()
            from services.research_service import page_leads
            page_evidence=page_leads(profile)
            if page_evidence and "Retrieved public-page reading list (not independently verified)" not in safe:
                safe += "\n\n"+page_evidence
            if not check_report(safe, news["count"], profile["ids"]) and not missing_sections(safe, sections):
                return {"report": safe,
                        "status": ("Controlled strategy draft; AI analysis unavailable. Showing source leads and proposed actions." if skipped else (fallback_label or "Controlled strategy draft from dated, source-backed background; live AI draft not released because its quality review was incomplete or a risk was flagged. Human approval and fresh source checks required.")) + " Human review required.",
                        "issues": reasons}
        # Keep the source list visible, but do not release potentially misleading output.
        return {"report": "**AI strategy draft not released.** The quality check could not confirm a usable report. Review the collected headlines and background below, then retry. No conclusions or marketing claims have been approved.",
                "status": "Quality gate withheld draft; no verified analysis released.", "issues": reasons}
    return result
