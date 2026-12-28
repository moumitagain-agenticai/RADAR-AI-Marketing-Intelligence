"""Offline regression tests: mock quota, source display and fallback; no live requests."""
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch
from services import ai_service, web_research_service
from services.research_service import headline_list, page_leads, generic_draft
from services.guardrail_service import check_report
from services.intelligence_quality import checked_intelligence, missing_sections, news_context
from services.intelligence_baselines import MARKET_SECTIONS

now=datetime(2026,12,28,tzinfo=timezone.utc)
review="Input\n\nQUALITY REVIEW — return only a compact JSON object\n\nDRAFT START\nDraft\nDRAFT END"
class QuotaError(ai_service.APIError):
    def __init__(self):
        Exception.__init__(self,"synthetic rate limit")
        self.status_code=429
        self.response=SimpleNamespace(headers={"retry-after":"3401"})
client=Mock()
client.chat.completions.create.side_effect=QuotaError()
with patch.dict("os.environ",{"GROQ_API_KEY":"synthetic-not-real"}), patch.object(ai_service,"Groq",return_value=client) as groq, patch("groq.Groq",return_value=client) as browser_groq, patch.object(ai_service,"time") as clock:
    clock.monotonic.return_value=100
    for _ in range(2):
        try:
            ai_service.generate_response(review)
        except RuntimeError:
            pass
        else:
            raise AssertionError("Unreviewed content was released")
    assert groq.call_count==1 and client.chat.completions.create.call_count==1
    assert ai_service.cloud_retry_remaining()==3402
    try:
        web_research_service.browser_links("Example","market","India","Research")
    except RuntimeError:
        pass
    else:
        raise AssertionError("Browser call should be blocked during cooldown")
    assert browser_groq.call_count==0
    clock.monotonic.return_value=3503
    assert ai_service.cloud_retry_remaining()==0
    try:
        web_research_service.browser_links("Example","market","India","Research")
    except QuotaError:
        pass
    else:
        raise AssertionError("Mock browser must return quota error")
    assert browser_groq.call_count==1 and ai_service.cloud_retry_remaining()>0
    ai_service._COOLDOWN_UNTIL=0
print("Rate limit handling, no repeat requests during cooldown, browser sharing: PASS")

def row(title,i):
    return {"title":title,"link":f"https://example.org/{i}","source":"Example Publisher","published":"Tue, 22 Dec 2026 06:00:30 GMT"}
recent=[row("Example robotics launches adaptive industrial robotics platform for manufacturers",i) for i in range(1,15)]
recent+= [row("Nimbus automation expands robotic inspection operations",15),row("Helio automation unveils robotic sorting equipment",16)]
profile={"ids":["P500"],"web_pages":[{"title":"Nimbus Recovery product page","url":"https://example.net/example","domain":"example.net","excerpts":["Nimbus Recovery describes a data backup product for enterprise recovery and business continuity."]}],"sources":"","context":""}
leads=headline_list(recent,profile)
assert leads.count("Example robotics launches")==1 and "Nimbus automation" in leads and "Helio automation" in leads
assert "Sources 2" in leads
assert "Nimbus Recovery describes" in page_leads(profile) and "Profile P500" in page_leads(profile)
safe=generic_draft("market","Example Data","enterprise data backup",recent,profile)
assert "Nimbus Recovery describes" in safe and "Retrieved public-page reading list" in safe
assert not missing_sections(safe,MARKET_SECTIONS)
assert not check_report(safe,16,profile["ids"])
# An unavailable AI review cannot release the AI draft. The source-linked fallback remains visible.
draft="\n".join("## "+h+"\nUNREVIEWED CLAIM (Profile P500)." for h in MARKET_SECTIONS)
def failed_review(prompt):
    if "QUALITY REVIEW —" in prompt: raise RuntimeError("mock unavailable")
    return draft
result=checked_intelligence(failed_review,"Example research",news_context(recent),profile,MARKET_SECTIONS,now,lambda:safe)
assert "UNREVIEWED CLAIM" not in result["report"]
assert "Nimbus Recovery describes" in result["report"]
assert "Human review required" in result["status"]
print("Duplicate coverage, attributable source excerpts and withheld unreviewed draft: PASS")
print("RADAR RATE LIMIT RESILIENCE OFFLINE TESTS PASSED.")
