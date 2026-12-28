"""Offline tests of compact review, source integrity, diagnostics and fail-closed release."""
from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch
from services.guardrail_service import generate_checked_report, GUARDRAIL_RULES
from services.ai_service import log_usage, note_cloud_rate_limit, EvidenceReviewUnavailable
from services import ai_service
from services.research_service import extend_profile
from services.web_research_service import extend_web_profile

profile={"ids":[],"context":"No static company facts.","sources":"","status":"No profile."}
record={"title":"Nimbus launches enterprise backup product for banks","source":"Trade Journal","published":"Tue, 22 Dec 2026 06:00:30 GMT","link":"https://example.com/news"}
page={"title":"Nimbus product page","url":"https://example.com/products","domain":"example.com","excerpts":["Nimbus describes backup and recovery for commercial banks.","A manufacturer statement is not independently verified."],"accessed":"2026-12-28"}
profile=extend_web_profile(extend_profile(profile,[record],30),[page],"Mock web retrieval")
assert all(x in profile["context"] for x in [record["title"],record["source"],record["published"],"P200","P500",page["excerpts"][0],page["excerpts"][1],page["accessed"],"publication date unknown","not verified company facts"])
assert all(url in profile["sources"] for url in [record["link"],page["url"]])
prompt="Company: Nimbus; industry: enterprise backup. Required sections: Market, Action Plan.\n"+profile["context"]
draft="## Market\nReported product launch (Profile P200).\n## Action Plan\nValidate backup fit (Profile P500)."
calls=[]
def model(text):
    calls.append(text)
    if len(calls)==1:return draft
    return '{"verdict":"pass","edits":[],"unresolved":[]}'
result=generate_checked_report(model,prompt,0,profile["ids"])
assert result["report"]==draft and "review completed" in result["status"]
assert GUARDRAIL_RULES in calls[0] and GUARDRAIL_RULES not in calls[1]
assert prompt in calls[1] and calls[1].endswith(draft+"\nDRAFT END")
assert "ALL supplied evidence" in calls[1] and "Any unresolved material issue must prevent a pass." in calls[1]
print("Compact review keeps complete research evidence, original task and full draft: PASS")
def quota_model(text):
    if "QUALITY REVIEW" in text:raise EvidenceReviewUnavailable(4406)
    return draft
failed=generate_checked_report(quota_model,prompt,0,profile["ids"])
assert "review incomplete" in failed["status"] and any("74 minutes" in item for item in failed["issues"])
print("Provider cooldown remains visible and review is not treated as complete: PASS")
out=StringIO()
with redirect_stdout(out):
    log_usage(SimpleNamespace(usage=SimpleNamespace(prompt_tokens=3000,completion_tokens=1200,total_tokens=4200)),"review","mock")
    error=SimpleNamespace(status_code=429,response=SimpleNamespace(headers={"retry-after":"4406","x-ratelimit-remaining-tokens":"0","x-ratelimit-reset-requests":"1h13m26s","x-ratelimit-limit-tokens":"SENSITIVE_TOKEN_VALUE"}))
    note_cloud_rate_limit(error)
    ai_service._COOLDOWN_UNTIL=0
assert "prompt_tokens=3000" in out.getvalue() and "remaining-tokens: 0" in out.getvalue() and "1h13m26s" in out.getvalue()
assert "SENSITIVE_TOKEN_VALUE" not in out.getvalue()
print("Token usage and sanitized rate-limit diagnostics: PASS")
print("RADAR REVIEW EFFICIENCY OFFLINE TESTS PASSED.")
