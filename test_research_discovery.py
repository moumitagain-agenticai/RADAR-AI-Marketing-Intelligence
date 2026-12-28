"""Offline tests with synthetic headlines; no credentials, API calls or claims about real companies."""
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from unittest.mock import patch
from services.research_service import collect, discover, discovery_report
from services.intelligence_quality import enriched_context
from services.intelligence_display import format_intelligence_display, generate_intelligence_pdf, report_mode
from agents import market_intelligence, competitor_intelligence, stakeholder_channel

NOW=datetime(2026,12,28,10,0,tzinfo=timezone.utc)
class FixedDatetime(datetime):
    @classmethod
    def now(cls,tz=None): return NOW

def article(title,n,age=3):
    return {"title":title,"link":f"https://example.org/{n}","published":format_datetime(NOW-timedelta(days=age)),"source":"Synthetic publisher"}

# Each example is fictional. The unrelated BNSF title reproduces a failure pattern, not a real report.
for company,market,old,new in [
    ("Example Robotics","industrial robotics","Atlas Mechatronics","Nova Automation"),
    ("Example Data","enterprise data backup","Pioneer Storage","Nimbus Recovery"),
    ("Example Energy","industrial solar power","Horizon Systems","HelioWorks"),
]:
    old_article=article(f"{old} supplies {market} solutions",1,240)
    new_article=article(f"{new} launches {market} offering",2,5)
    target=article(f"{company} discusses {market}",3,4)
    noise=article("BNSF railway announces unrelated track improvement",4)
    partner=article(f"{company} appoints Test Investor as advisor",5)
    rows=[old_article,new_article,target,noise,partner]
    def fetch(q,limit,max_age_days):
        return rows
    research=collect(fetch,company,market,"India",30,NOW)
    assert research["recent"]
    assert old_article["link"] not in {a["link"] for a in research["recent"]}
    assert old_article["link"] in {a["link"] for a in research["background"]}
    assert all("BNSF" not in a["title"] for a in research["recent"]+research["background"])
    corpus=research["recent"]+research["background"]
    names=[old,new,"Invented Rival","Test Investor"]
    import json
    response=json.dumps({"candidates":[{"name":name,"evidence":[i for i,a in enumerate(corpus,1) if name in a["title"]] or [1]} for name in names]})
    candidates,extra,status=discover(lambda _:response,fetch,company,market,"India",30,NOW,research)
    assert {c["name"] for c in candidates}=={old,new}, candidates
    assert next(c for c in candidates if c["name"]==new)["signal"]
    assert not next(c for c in candidates if c["name"]==old)["signal"]
    report=discovery_report(fetch,lambda _:response,company,market,"India",30,NOW,enriched_context(NOW,company,market))
    assert old in report and new in report and "Invented Rival" not in report and "BNSF" not in report
    assert "not confirmed direct competitors" in report
    rendered=format_intelligence_display(report)
    assert "unresolved evidence reference" not in rendered
    assert generate_intelligence_pdf("Discovery test",rendered,report_mode(report)).startswith(b"%PDF")
    for module,fn,args,kwargs in [
        (market_intelligence,market_intelligence.analyze_market,("Develop a B2B marketing strategy",30),{"company":company,"market":market,"geography":"India"}),
        (stakeholder_channel,stakeholder_channel.analyze_stakeholder_channel,(company,market,"Build qualified pipeline",30),{}),
        (competitor_intelligence,competitor_intelligence.analyze_competitor,(company,old,30),{"market":market,"geography":"India"}),
    ]:
        with patch.object(module,"datetime",FixedDatetime),patch.object(module,"fetch_news",side_effect=fetch),patch.object(module,"generate_response",side_effect=RuntimeError("simulated quota")):
            report=fn(*args,**kwargs)
            assert "Controlled strategy draft" in report, report[:400]
            assert "BNSF" not in report
            assert "News Sources" in report
    print(f"Cross-industry evidence, discovery, generic fallback and PDF: PASS ({market})")
# Fail safely with unavailable feeds or malformed model output.
def offline(*a,**k): raise RuntimeError("simulated network failure")
report=discovery_report(offline,lambda _:"invalid JSON","Example","enterprise data backup","",30,NOW,enriched_context(NOW,"Example"))
assert "No candidate passed" in report and "not evidence that competitors do not exist" in report
print("Unavailable source handling: PASS")
print("RADAR CROSS-INDUSTRY OFFLINE TESTS PASSED.")
