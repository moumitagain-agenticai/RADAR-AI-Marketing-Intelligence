"""Offline regression: no AI or network, across unrelated B2B markets."""
from datetime import datetime,timedelta,timezone
from email.utils import format_datetime
from unittest.mock import patch
import json
from services.research_service import discover,discovery_report
from services.intelligence_quality import enriched_context
from services.intelligence_display import format_intelligence_display,generate_intelligence_pdf,report_mode
from services.content_marketing_service import _cloud_plan

now=datetime(2026,12,28,10,0,tzinfo=timezone.utc)
def article(title,n,age=3):
    return {"title":title,"link":f"https://example.org/{n}","published":format_datetime(now-timedelta(days=age)),"source":"Synthetic publisher"}
def unavailable(_):
    raise RuntimeError("simulated provider cooldown")
for company,market,old,new,new2 in [
    ("Example Robotics","industrial robotics","Atlas Mechatronics","Nova Automation","Vertex Robotics"),
    ("Example Data","enterprise data backup","Pioneer Storage","Nimbus Recovery","Cloud Backup"),
    ("Example Energy","industrial solar power","Horizon Systems","HelioWorks","Aurora Solar"),
]:
    # Distinct companies, not factual statements; include sources outside recent period.
    rows=[article(f"{old} supplies {market} solutions",1,260),
          article(f"{new} launches {market} offering",2),
          article(f"{new2} raises funding to build {market} technology",3),
          article(f"Example Investor invests in a {market} startup Newline Labs to expand production",4),
          article(f"{company} partners with Fake Ally to launch {market}",5),
          article(f"False Investor invests in {market} opportunities",6),
          article(f"Market Report announces {market} forecast",7),
          article("Railway Person opens a station",8),
          article(f"Example Advisor appoints {market} advisor",9)]
    def fake_fetch(*args,**kwargs): return rows
    research={"recent":rows[1:],"background":rows[:1]}
    candidates,extra,status=discover(unavailable,fake_fetch,company,market,"India",30,now,research)
    names={c["name"] for c in candidates}
    assert names=={old,new,new2,"Newline Labs"}, (market,names)
    assert all(c["method"]=="headline_rule" and c["evidence"] for c in candidates)
    assert next(c for c in candidates if c["name"]==old)["historical"]
    assert next(c for c in candidates if c["name"]==new)["signal"]
    assert next(c for c in candidates if c["name"]==new2)["signal"]
    assert "rule-based headline extraction" in status and "not verified" in status
    report=discovery_report(fake_fetch,unavailable,company,market,"India",30,now,enriched_context(now,company,market))
    assert "Rule-based headline lead" in report and "not confirmed direct competitors" in report
    rendered=format_intelligence_display(report)
    assert "unresolved evidence reference" not in rendered
    assert generate_intelligence_pdf("Fallback test",rendered,report_mode(report)).startswith(b"%PDF")
    # Preserve valid AI candidate route; do not force fallback or label as reviewed facts.
    ai=lambda _:json.dumps({"candidates":[{"name":new,"evidence":[1]}]})
    candidates,_,_=discover(ai,fake_fetch,company,market,"India",30,now,research)
    assert [c["name"] for c in candidates]==[new] and candidates[0]["method"]=="ai"
    print("No-AI discovery, source mapping and AI route preserved: PASS",market)

# Market term appears only in the name: explicitly weak, not product overlap.
rows=[article("Vertex Robotics opens a new research centre",1),
      article("A journalist opens a new robotics blog",2),
      article("Singapore’s Foreign Robotics raises $5M to develop industrial robotics",3)]
candidates,_,_=discover(unavailable,lambda *a,**k:[],"Example Robotics","industrial robotics","India",30,now,{"recent":rows,"background":[]})
assert len(candidates)==1 and candidates[0]["name"]=="Vertex Robotics" and not candidates[0]["product_context"]
# Compact funding amounts are recognized without assuming new corporate entry.
rows=[article("Meridian Vision raises $14 mn to expand industrial robotics",1)]
candidates,_,_=discover(unavailable,lambda *a,**k:[],"Example Robotics","industrial robotics","India",30,now,{"recent":rows,"background":[]})
assert len(candidates)==1 and candidates[0]["signal"]
# No usable evidence: never invent a company.
candidates,_,_=discover(unavailable,lambda *a,**k:[],"Example Robotics","industrial robotics","India",30,now,{"recent":[],"background":[]})
assert not candidates
print("Weak market signal explicitly labeled and absent sources fail closed: PASS")

# Agent 4 must honor the same active cooldown, before constructing any client.
with patch("services.ai_service.cloud_retry_remaining",return_value=120),patch("groq.Groq") as client:
    try: _cloud_plan("synthetic prompt"); raise AssertionError("Planner accessed cloud")
    except RuntimeError as exc: assert "cooldown" in str(exc)
    client.assert_not_called()
class MockLimit(Exception):
    status_code=429
with patch("services.ai_service.cloud_retry_remaining",return_value=0),patch("services.ai_service.note_cloud_rate_limit") as note,patch.dict("os.environ",{"GROQ_API_KEY":"synthetic"}),patch("groq.Groq") as client:
    failure=MockLimit("synthetic throttle")
    client.return_value.chat.completions.create.side_effect=failure
    try: _cloud_plan("synthetic prompt"); raise AssertionError("Expected 429")
    except MockLimit: pass
    note.assert_called_once_with(failure)
print("Agent 4 shared provider cooldown: PASS")
print("RADAR HEADLINE DISCOVERY FALLBACK OFFLINE TESTS PASSED.")
