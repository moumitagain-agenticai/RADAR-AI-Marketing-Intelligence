"""Offline request-budget regression tests. All provider calls are mocked."""
from types import SimpleNamespace
from unittest.mock import Mock, patch
from services import ai_service
from services.guardrail_service import generate_checked_report, GUARDRAIL_RULES

class LargeRequest(ai_service.APIError):
    def __init__(self):
        Exception.__init__(self, "synthetic size error")
        self.status_code=413

def result(text, finish="stop"):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text),finish_reason=finish)])

draft="## Market\nReported launch (Source 1)."
verdict='{"verdict":"pass","edits":[],"unresolved":[]}'
task="Original scope and all evidence [1]: reported launch."
client=Mock()
client.chat.completions.create.side_effect=[result(draft), LargeRequest(), result(verdict)]
with patch.dict("os.environ", {"GROQ_API_KEY":"synthetic-not-real"}), patch.object(ai_service,"Groq",return_value=client):
    completed=generate_checked_report(ai_service.generate_response,task,1,[])
calls=[c.kwargs for c in client.chat.completions.create.call_args_list]
assert len(calls)==3
assert calls[0]["max_completion_tokens"]==2200 and calls[0]["extra_body"]["reasoning_effort"]=="low"
assert [c["max_completion_tokens"] for c in calls[1:]]==[1400,750]
assert calls[1]["messages"]==calls[2]["messages"]
assert task in calls[1]["messages"][0]["content"] and draft in calls[1]["messages"][0]["content"]
assert GUARDRAIL_RULES in calls[0]["messages"][0]["content"]
assert completed["report"]==draft and "review completed" in completed["status"] and not completed["issues"]
print("Bounded draft and review, smaller 413 retry, entire evidence/draft retained: PASS")

client=Mock()
client.chat.completions.create.side_effect=[result(draft), LargeRequest(), LargeRequest()]
with patch.dict("os.environ", {"GROQ_API_KEY":"synthetic-not-real"}), patch.object(ai_service,"Groq",return_value=client):
    failed=generate_checked_report(ai_service.generate_response,task,1,[])
assert client.chat.completions.create.call_count==3
assert "review incomplete" in failed["status"] and any("HTTP 413" in s for s in failed["issues"])
print("Repeated oversized request stops; incomplete review stays visible: PASS")

client=Mock()
client.chat.completions.create.side_effect=[result(draft), result(verdict,"length"), result(verdict,"length")]
with patch.dict("os.environ", {"GROQ_API_KEY":"synthetic-not-real"}), patch.object(ai_service,"Groq",return_value=client):
    truncated=generate_checked_report(ai_service.generate_response,task,1,[])
assert "review incomplete" in truncated["status"]
print("Truncated review cannot pass: PASS")

client=Mock()
client.chat.completions.create.return_value=result("ordinary response")
with patch.dict("os.environ", {"GROQ_API_KEY":"synthetic-not-real"}), patch.object(ai_service,"Groq",return_value=client):
    assert ai_service.generate_response("ordinary task")=="ordinary response"
assert client.chat.completions.create.call_args.kwargs["max_completion_tokens"]==4096
print("Ordinary generation unchanged: PASS")
print("RADAR REQUEST SIZE OFFLINE TESTS PASSED.")
