"""Brand and market intelligence with shared company evidence and guardrails."""
from datetime import datetime, timedelta, timezone
from services.ai_service import generate_response
from services.news_service import fetch_news
from services.guardrail_service import (
    validate_inputs,
)
from services.intelligence_quality import enriched_context, news_context, checked_intelligence
from services.research_service import collect, extend_profile, generic_draft
from services.web_research_service import enrich_web
from services.intelligence_baselines import MARKET_SECTIONS, market_fallback


def analyze_market(topic, max_age_days=30, search_query=None, company=None, market=None, geography="", web_research=False):
    fields = {"your research topic": topic}
    if company is not None or market is not None:
        fields.update({"company name": company, "product market": market})
    if search_query:
        fields["news search keywords"] = search_query
    errors = validate_inputs(fields, max_age_days)
    if errors:
        return "**Please correct the input:**\n\n" + "\n".join(f"- {error}" for error in errors)

    topic = topic.strip()
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=max_age_days)
    period = f"{start:%d %b %Y %H:%M} to {now:%d %b %Y %H:%M} UTC"

    profile = enriched_context(now, topic, search_query, company, market, geography)
    if company and market:
        research = collect(fetch_news, company, market, geography, max_age_days, now)
        articles = research["recent"]
        news_status = research["status"]
        profile = extend_profile(profile, research["background"], max_age_days)
        profile = enrich_web(profile,company,market,geography,topic,web_research)
    else:
        try:
            articles = fetch_news(search_query or topic, limit=8, max_age_days=max_age_days)
            news_status = "News retrieval completed."
        except Exception:
            articles = []
            news_status = "News retrieval unavailable."
    news = news_context(articles)
    prompt = f"""
You are a senior B2B Marketing and Market Intelligence Manager.
Research topic: {topic}
Target company: {company or "Not separately specified"}
Product market: {market or search_query or "See topic"}
Geography: {geography or "Not restricted"}
Broader search headlines are background leads, not current-period verified facts.
Reporting period: {period}
News status: {news_status}
Unique news links collected: {news['count']}
Possible overlapping headline groups: {news['overlap_groups']}

COMPANY BACKGROUND EVIDENCE:
{profile['context']}

NEWS HEADLINE EVIDENCE:
{news['context']}

Prepare a professional Markdown report with these sections:
## 1. Executive Summary
Summarize what the evidence supports, what is uncertain, and the main proposed priority.
## 2. Market Trends and Business Opportunities
Separate reported developments from their possible business implications; cite each development.
## 3. Target Customer Segments
Identify evidence-backed segments where available; label unconfirmed buyer profiles and pain points as hypotheses and explain how to validate them.
## 4. Brand Positioning and Marketing Strategy
Recommend differentiated messaging connected to the actual products and buyer problems, appropriate channels and tactics, and the evidence or assumptions behind each priority. Do not present a proposed positioning statement as an existing brand claim.
## 5. Business Risks and Challenges
Explain evidence gaps, the potential impact of each risk, and realistic mitigation actions.
## 6. 30-60-90 Day Marketing Action Plan
Provide practical actions, suggested owner roles, deliverables and validation milestones. Prioritize by need and resources, without inventing approved budgets or staffing.
## 7. Key Performance Indicators (KPIs)
Specify KPI definitions, measurement methods, illustrative targets or baseline data needed, review cadence and optimization actions. Do not invent historical performance.

Keep the report concise and actionable. Do not repeat the report title, research topic header or reporting dates. Use clear Markdown headings and tables where useful. No generated links or bibliography. The application attaches sources.
"""

    result = checked_intelligence(generate_response, prompt, news, profile, MARKET_SECTIONS, now,
                                  fallback=market_fallback(topic, profile["ids"], now, start) or (lambda: generic_draft("market", company or topic, market or search_query or "the requested market", articles, profile)),
                                  fallback_label="Controlled strategy draft; AI draft not released. Use evidence leads and proposed actions, not unverified findings.")
    header = (
        f"**Reporting period:** Last {max_age_days} days\n\n"
        f"**Date range:** {period}\n\n"
        f"**News entries collected:** {news['count']} unique links\n\n"
        f"**News status:** {news_status}\n\n"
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
