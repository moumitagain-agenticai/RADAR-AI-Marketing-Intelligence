"""Offline tests for automatic routing, broadened search and clean citation labels."""
from datetime import datetime,timedelta,timezone
from email.utils import format_datetime
from unittest.mock import patch
from services import ai_service,web_research_service as web
from services.guardrail_service import prepare_news_evidence,generate_checked_report
from services.professional_pdf import _inline
from services.research_service import query_scope,collect
from services.intelligence_quality import checked_intelligence
from services.intelligence_baselines import MARKET_SECTIONS
NOW=datetime(2026,12,28,tzinfo=timezone.utc)
market="Industrial robotics and vision-guided robotic manipulation"
tasks=query_scope("Example Robotics",market,"India",30)
assert any(q=="Industrial robotics India" for q,d,l in tasks)
assert any(q.startswith(market) for q,d,l in tasks)
assert len(tasks)==9 and len(query_scope("Example Energy","industrial solar power","India",30))==7
def fetch(query,limit,max_age_days):
    if query.startswith("Industrial robotics India"):
        return [{"title":"New supplier launches industrial robotics equipment","link":"https://example.org/launch",
                 "source":"Synthetic publisher","published":format_datetime(NOW-timedelta(days=5))}]
    return []
research=collect(fetch,"Example Robotics",market,"India",30,NOW)
assert research["recent"] and research["recent"][0]["title"].startswith("New supplier")
print("Compound market queries retain broad and focused searches: PASS")
profile={"ids":[],"context":"No static facts.","sources":"","status":"No profile."}
with patch.object(ai_service,"cloud_retry_remaining",return_value=4406),patch.object(web,"web_research") as browser,patch.object(ai_service,"Groq") as cloud,patch.object(ai_service.requests,"post",create=True) as local:
    def fn():
        prof=web.enrich_web(profile,"Example","industrial robotics","India","Research",True)
        assert "no AI/browser request" in prof["status"]
        result=generate_checked_report(ai_service.generate_response,"Test",0,[])
        assert result["evidence_only"] and "AI analysis not performed" in result["status"] and "cooldown" in result["issues"][0]
        draft="\n".join("## "+h+"\nProposed research action." for h in MARKET_SECTIONS)
        result=checked_intelligence(ai_service.generate_response,"Test",{"count":0},prof,MARKET_SECTIONS,NOW,lambda:draft)
        assert result["report"]==draft and "AI analysis unavailable" in result["status"]
        assert not any("Required sections absent" in x for x in result["issues"])
    web.run_research_workflow({},web.RESEARCH_MODES[0],fn)
    assert not browser.called and not cloud.called and not local.called
print("Known cooldown automatically uses safe evidence-only route; no misleading review error: PASS")
news=prepare_news_evidence([{"title":"Robot market size | growth [2034]","link":"https://example.org/market","source":"Synthetic","published":format_datetime(NOW)}])
assert "[Robot market size | growth (2034)]" in news["sources"]
assert '<link href="https://example.org/market"' in _inline(news["sources"].splitlines()[0])
print("Bracketed source titles remain clickable without raw Markdown URL: PASS")
print("RADAR SIMPLE WORKFLOW OFFLINE TESTS PASSED.")
