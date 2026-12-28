"""Offline cache isolation, scope, TTL, and zero-model mode tests."""
from unittest.mock import patch
from services import ai_service,web_research_service as web
from services.guardrail_service import check_report
from services.web_research_service import RESEARCH_MODES,run_research_workflow,enrich_web

page={"title":"Nimbus product page","url":"https://example.org/products","domain":"example.org",
      "excerpts":["Nimbus describes industrial backup for manufacturers."],"accessed":"2026-12-28"}
base={"ids":[],"context":"No stored facts.","sources":"","status":"No profile."}
cache={}
def run(c,mode,co="Nimbus",market="Enterprise backup",geo="India",objective="Market growth",enabled=True):
    return run_research_workflow(c,mode,enrich_web,base,co,market,geo,objective,enabled)
with patch.object(web,"web_research",return_value=([page],"Mock public page")) as search, patch.object(web.time,"monotonic",return_value=100) as clock:
    first=run(cache,RESEARCH_MODES[0])
    second=run(cache,RESEARCH_MODES[0],co=" nimbus ",objective="Campaign strategy")
    assert search.call_count==1 and "Reused public page" in second["status"]
    assert "P500" in second["ids"] and page["excerpts"][0] in second["context"] and "2026-12-28" in second["context"]
    assert not check_report("Claim (Profile P500).",0,second["ids"])
    # A new session must not share a previous session's results.
    run({},RESEARCH_MODES[0])
    assert search.call_count==2
    for kwargs in (dict(co="Other company"),dict(market="Industrial solar"),dict(geo="Europe"),dict(objective="Compare products and public evidence for Nimbus and Other")):
        run(cache,RESEARCH_MODES[0],**kwargs)
    assert search.call_count==6
    run(cache,RESEARCH_MODES[1])
    assert search.call_count==7
    assert not run(cache,RESEARCH_MODES[2])["ids"] and search.call_count==7
    assert "Reused public page" in run(cache,RESEARCH_MODES[3])["status"]
    assert not run(cache,RESEARCH_MODES[3],co="Unknown")["ids"] and search.call_count==7
    clock.return_value=100+web._WEB_TTL_SECONDS+1
    run(cache,RESEARCH_MODES[0])
    assert search.call_count==8
    # Expired records and failed/empty retrieval must never be called fresh evidence.
    search.return_value=([],"Unavailable")
    assert not run(cache,RESEARCH_MODES[0],co="Unknown")["ids"]
    assert not run(cache,RESEARCH_MODES[0],co="Unknown")["ids"]
    assert search.call_count==10
assert not base["ids"] and base["context"]=="No stored facts."
print("Same-scope cache, age, explicit refresh, comparison/geography/session isolation: PASS")
with patch.object(ai_service,"Groq") as cloud,patch.object(ai_service.requests,"post",create=True) as local:
    try:
        run_research_workflow({},RESEARCH_MODES[3],ai_service.generate_response,"Evidence-only demo")
    except RuntimeError as e:
        assert "model calls disabled" in str(e)
    else:
        raise AssertionError("Evidence-only called the model")
    assert not cloud.called and not local.called and not ai_service._MODEL_DISABLED.get()
print("Evidence-only mode blocks both cloud and local generation without leaking policy: PASS")
print("RADAR RESEARCH MODES OFFLINE TESTS PASSED.")
