"""Competitor intelligence with shared company evidence and guardrails."""
from datetime import datetime, timedelta, timezone
from services.ai_service import generate_response
from services.news_service import fetch_news
from services.guardrail_service import (
    validate_inputs,
)
from services.intelligence_quality import enriched_context, news_context, checked_intelligence
from services.research_service import collect, extend_profile, generic_draft, discovery_report, phrase
from services.web_research_service import enrich_web
from services.intelligence_baselines import COMPETITOR_SECTIONS, comp_fallback


def analyze_competitor(company, competitor, max_age_days=30, market=None, geography="", web_research=False):
    fields = {"your company name": company, "comparison company name": competitor}
    if market is not None: fields["product market"] = market
    errors = validate_inputs(fields, max_age_days)
    if not errors and company.strip().casefold() == competitor.strip().casefold():
        errors.append("Enter two different companies for comparison.")
    if errors:
        return "**Please correct the input:**\n\n" + "\n".join(f"- {error}" for error in errors)

    company, competitor = company.strip(), competitor.strip()
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=max_age_days)
    period = f"{start:%d %b %Y %H:%M} to {now:%d %b %Y %H:%M} UTC"

    articles = []
    statuses = []
    for name in (company, competitor):
        try:
            collected = fetch_news(f'"{name}"', limit=5, max_age_days=max_age_days)
            statuses.append(f"- {name}: {len(collected)} news entries retrieved")
            articles.extend(dict(article, search_company=name) for article in collected if not market or phrase(article["title"],name))
        except Exception:
            statuses.append(f"- {name}: News retrieval unavailable")

    profile = enriched_context(now, company, competitor, market, geography)
    if market:
        research=collect(fetch_news, company, market, geography, max_age_days, now)
        from services.research_service import distinct
        articles=distinct(articles+research["recent"])
        profile=extend_profile(profile,research["background"],max_age_days)
        profile=enrich_web(profile,company,market,geography,"Compare products and public evidence for "+company+" and "+competitor,web_research)
        statuses.append(research["status"])
    news = news_context(articles)
    status = "\n".join(statuses)
    prompt = f"""
You are a senior B2B Competitive Intelligence and Marketing Strategy Manager.
Target company: {company}
Comparison company: {competitor}
Product market: {market or "Not specified"}
Geography: {geography or "Not restricted"}
Broader search headlines are background leads only.
Reporting period: {period}
News retrieval status:
{status}
Unique news links: {news['count']}
Possible overlapping headline groups: {news['overlap_groups']}

COMPANY BACKGROUND EVIDENCE:
{profile['context']}

NEWS HEADLINE EVIDENCE:
{news['context']}

Prepare a professional Markdown report with these sections:
## 1. Executive Summary
Summarize material differences and evidence gaps; distinguish actual competitive overlap from a comparison hypothesis.
## 2. Recent Company and Competitor Developments
Consolidate repeated reporting about one event. Separate the article publication date from an explicitly sourced event date; use 'Not established' for unknown event dates.
## 3. Competitive Comparison Table
Compare products and technology, positioning, target customers, partnerships, business expansion and marketing activities. Cite each factual comparison and mark unsupported information 'Insufficient evidence'. Do not conflate a parent company and its brands, or assume both sell the same products.
## 4. SWOT Analysis
Separate documented strengths and weaknesses from inferred risks and opportunities. Do not infer a lack of patents, product detail, customers or resources merely from limited news coverage.
## 5. Competitive Threats and Opportunities
Explain potential relevance and the evidence or assumption behind each point. Distinguish observed developments from possible consequences.
## 6. Brand Differentiation Strategy
Recommend realistic differentiation connected to actual products, buyer needs, positioning and credible evidence. Identify what must be tested before public claims are used.
## 7. Recommended 30-60-90 Day Action Plan
Prioritize competitive research and marketing actions with suggested owner roles, deliverables and evidence milestones.
## 8. Marketing KPIs
Define measurement methods and review frequency. Label targets illustrative or state the baseline data needed. Avoid invented market share, channel performance or guaranteed outcomes.

Keep the report concise and actionable. Do not duplicate report title or reporting dates. Use clear Markdown headings and tables where useful. No generated links or bibliography. The application attaches sources.
"""
    result = checked_intelligence(generate_response, prompt, news, profile, COMPETITOR_SECTIONS, now,
                                  fallback=comp_fallback(company, competitor, profile["ids"], now, start) or (lambda: generic_draft("competitor", company+" vs "+competitor, market or "the requested market", articles, profile)),
                                  fallback_label="Controlled strategy draft; AI draft not released. Use evidence leads and proposed actions, not unverified findings.")
    header = (
        f"**Target company:** {company}\n\n"
        f"**Comparison company:** {competitor}\n\n"
        f"**Reporting period:** Last {max_age_days} days\n\n"
        f"**Date range:** {period}\n\n"
        f"**Total news entries:** {news['count']} unique links\n\n"
        f"**News collection status:**\n\n{status}\n\n"
        f"**Possible overlapping coverage:** {news['overlap_groups']} lexical groups; {news['known_groups']} known-announcement groups (may intersect; not event counts).\n\n"
        f"**Company background:** {profile['status']}\n\n"
        f"**Evidence review status:** {result['status']}\n\n"
        "**Evidence scope:** News headlines, dated records and accessible public webpage text where retrieved; publisher claims and report conclusions are not independently verified.\n\n"
    )
    if not news["count"]:
        header += "**Warning: No recent news available.** Company background, if available, and general analysis only.\n\n"
    if result["issues"]:
        header += "**Review notes:** " + "; ".join(result["issues"]) + "\n\n"
    return (
        header + result["report"]
        + "\n\n## News Sources\n\n" + (news["sources"] or "No recent news sources available.")
        + "\n\n## Company Background Sources\n\n" + (profile["sources"] or "No matching company profile sources available.")
    )


def analyze_discovery(company, market, geography="", max_age_days=30, web_research=False):
    errors=validate_inputs({"company name":company,"product market":market},max_age_days)
    if errors: return "**Please correct the input:**\n\n"+"\n".join("- "+e for e in errors)
    now=datetime.now(timezone.utc)
    return discovery_report(fetch_news,generate_response,company.strip(),market.strip(),geography.strip(),max_age_days,now,enriched_context(now,company,market,geography),web_research=web_research)
