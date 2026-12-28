"""Agent 5 — Go-to-market strategy."""
from services.planning_service import generate_plan

def analyze_gtm(company, offer, market, audience, objective, max_age_days=30, use_ai=True, web_research=False):
    return generate_plan("gtm",company,offer,market,audience,objective,max_age_days,use_ai=use_ai,web_research=web_research)
