"""Agent 6 — Integrated campaign planning."""
from services.planning_service import generate_plan

def analyze_campaign(company, offer, market, audience, objective, max_age_days=30,
                     duration=90, channels=None, use_ai=True, web_research=False):
    return generate_plan("campaign",company,offer,market,audience,objective,max_age_days,
                         duration,channels,use_ai,web_research=web_research)
