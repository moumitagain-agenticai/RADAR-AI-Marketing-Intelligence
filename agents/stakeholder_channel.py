"""Stakeholder and channel strategy with RADAR's shared evidence safeguards."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import re

from services.ai_service import generate_response
from services.news_service import fetch_news
from services.guardrail_service import (
    validate_inputs,
)
from services.intelligence_quality import enriched_context, news_context, checked_intelligence
from services.intelligence_baselines import STAKEHOLDER_SECTIONS, stakeholder_fallback


SECTIONS = STAKEHOLDER_SECTIONS


def _collect(query, label, limit, days):
    try:
        articles = fetch_news(query, limit=limit, max_age_days=days)
        return articles, f"- {label}: {len(articles)} news entries retrieved"
    except Exception:
        return [], f"- {label}: News retrieval unavailable"


def analyze_stakeholder_channel(company, target_market, objective, max_age_days=30):
    fields = {
        "company name": company,
        "target industry and geography": target_market,
        "marketing objective": objective,
    }
    errors = validate_inputs(fields, max_age_days)
    if errors:
        return "**Please correct the input:**\n\n" + "\n".join(f"- {error}" for error in errors)

    company, target_market, objective = (
        company.strip(), target_market.strip(), objective.strip()
    )
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=max_age_days)
    period = f"{start:%d %b %Y %H:%M} to {now:%d %b %Y %H:%M} UTC"

    # Two bounded, independent news searches; keep total evidence compact.
    # They run concurrently so one slow search need not delay starting the other.
    company_query = '"' + company.replace('"', '') + '"'
    with ThreadPoolExecutor(max_workers=2) as executor:
        company_future = executor.submit(
            _collect, company_query, "Company search", 5, max_age_days)
        market_future = executor.submit(
            _collect, target_market, "Industry/market search", 3, max_age_days)
        company_news, company_status = company_future.result()
        market_news, market_status = market_future.result()
    news = news_context(
        [dict(article, search_company=company) for article in company_news] + market_news
    )
    profile = enriched_context(now, company, target_market)
    news_status = company_status + "\n" + market_status
    section_spec = "\n".join(f"## {i}. {name}" for i, name in enumerate(SECTIONS, 1))
    news_ids = ", ".join(f"Source {i}" for i in range(1, news["count"] + 1)) or "None"
    profile_ids = ", ".join("Profile " + value for value in profile["ids"]) or "None"

    prompt = f"""
You are a senior B2B Stakeholder, Channel and Partner Marketing Manager.
Company: {company}
Target industry and geography: {target_market}
Marketing objective: {objective}
Reporting period: {period}
News search status:
{news_status}
Allowed news citation IDs: {news_ids}
Allowed background citation IDs: {profile_ids}

COMPANY BACKGROUND EVIDENCE:
{profile['context']}

NEWS HEADLINE EVIDENCE:
{news['context']}

Write a usable, concise Markdown strategy (about 650-850 words; include all six
sections before adding optional detail). Use these exact headings:
{section_spec}

Section 1: Identify the top two or three priorities, rationale, known partners
and uncertain assumptions. Explain why the priorities serve the user objective.
Section 2: Stakeholder map covering the buying committee AND relevant external
ecosystem. Use a compact table: stakeholder role/group | influence and interest
(high/medium/low, illustrative judgment) | needs or decision role | engagement
and validation. Include economic buyer, technical evaluator, end user, procurement
and relevant partners where appropriate. Treat roles as hypotheses, not confirmed
company employees. Prioritize primary versus secondary stakeholders.
Section 3: Channel and partner strategy, ranked for this objective. Compare
direct account outreach/ABM, relevant partner or integrator routes, and relevant
marketing channels. Distinguish confirmed relationships supported by evidence
from proposed partner categories. For each priority state why, proposed role,
selection criteria, validation step and next action. Do not claim an agreement,
exclusive access, partner capacity, software integration or existing pipeline
without evidence. No invented named prospects, people, contact information,
partner commitments or company capabilities. Propose categories when no verified
candidate is supplied. Consolidate multiple headlines about one announcement.
Section 4: Engagement sequence: audience, tailored message or proof asset,
channel, call to action and follow-up. Suggested commercial actions only; no
messages are actually sent. Do not include promises of unverified performance.
Section 5: 30-60-90 day plan with suggested owner roles, feasible deliverables and
measurable validation milestones. Prioritize stakeholder discovery, partner
qualification, and approved pilots or co-marketing before scale. Do not assume
access to a partner's customer contacts, resources or confidential data.
Section 6: Define a small set of KPIs with formulas or counting rules,
measurement method, cadence and illustrative targets or baseline needed. Keep
targets consistent with the plan; avoid unsupported numerical predictions.
Specify how to validate assumptions and obtain consent/approval before outreach.

Use only the allowed IDs for factual citations. Apply strict separation of facts,
assumptions, recommendations and evidence gaps. Recommendations may be useful
even without news: clearly label the strategy as a hypothesis in that case.
No generated links, bibliography, or assertion that the report is verified.
Use clear short bullet lists or compact Markdown tables, no decorative symbols.
Do not repeat the title, company header, objective or dates.
"""
    result = checked_intelligence(generate_response, prompt, news, profile, STAKEHOLDER_SECTIONS, now,
                                  fallback=stakeholder_fallback(company, target_market, objective, profile["ids"], now))
    report = result["report"]
    issues = list(result["issues"])
    status = result["status"]

    header = (
        f"**Target company:** {company}\n\n"
        f"**Target industry and geography:** {target_market}\n\n"
        f"**Marketing objective:** {objective}\n\n"
        f"**Reporting period:** Last {max_age_days} days\n\n"
        f"**Date range:** {period}\n\n"
        f"**News entries collected:** {news['count']} unique links\n\n"
        f"**News collection status:**\n\n{news_status}\n\n"
        f"**Possible overlapping coverage:** {news['overlap_groups']} lexical groups; {news['known_groups']} known-announcement groups (may intersect; not event counts).\n\n"
        f"**Company background:** {profile['status']}\n\n"
        f"**Evidence review status:** {status}\n\n"
        "**Evidence scope:** News headlines and sourced company background; full articles have not been independently verified. Stakeholder roles and proposed channels require validation before use.\n\n"
    )
    if not news["count"]:
        header += "**Warning: No recent news available.** Strategy is based on available company background and clearly labelled hypotheses.\n\n"
    if not profile["ids"]:
        header += "**Warning: No matching company profile evidence.** Confirm company facts before outreach.\n\n"
    if issues:
        header += "**Review notes:** " + "; ".join(issues) + "\n\n"
    return (
        header + report
        + "\n\n## News Sources\n\n" + (news["sources"] or "No recent news sources available.")
        + "\n\n## Company Background Sources\n\n" + (profile["sources"] or "No matching company profile sources available.")
    )
