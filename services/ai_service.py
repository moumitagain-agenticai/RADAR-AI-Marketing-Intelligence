"""Shared AI generation service with a bounded, cloud-only evidence-review path."""
import os
import time
import math
import threading
from contextvars import ContextVar
from contextlib import contextmanager
import requests
from dotenv import load_dotenv
from groq import Groq, APIError
from config import GROQ_MODEL, GROQ_FAST_MODEL, LOCAL_MODEL, OLLAMA_URL

load_dotenv()

_REVIEW_TOKEN_LIMIT = 1400
_AUDITED_DRAFT_TOKEN_LIMIT = 2200
_SMALL_REVIEW_TOKEN_LIMIT = 750
_REVIEW_MAX_WAIT = 45.0
_GPT_OSS_MODELS = {"openai/gpt-oss-20b", "openai/gpt-oss-120b"}
_COOLDOWN_UNTIL = 0.0
_COOLDOWN_LOCK = threading.Lock()
_MODEL_DISABLED=ContextVar("radar_model_disabled",default=False)
_AUTO_RESEARCH=ContextVar("radar_auto_research",default=False)


class EvidenceOnlyMode(RuntimeError):
    """Model analysis intentionally skipped; report must not claim AI review."""
    def __init__(self, retry_after_seconds=0):
        super().__init__("Evidence-only mode: model calls disabled")
        self.retry_after_seconds=retry_after_seconds
        self.intentional_evidence_only=True


@contextmanager
def evidence_only_mode(disabled, automatic=False):
    token=_MODEL_DISABLED.set(disabled or _MODEL_DISABLED.get())
    auto_token=_AUTO_RESEARCH.set(automatic or _AUTO_RESEARCH.get())
    try:
        yield
    finally:
        _MODEL_DISABLED.reset(token)
        _AUTO_RESEARCH.reset(auto_token)


class EvidenceReviewUnavailable(RuntimeError):
    """Expose only a safe cooldown duration to the report quality gate."""
    def __init__(self, retry_after_seconds=0, request_too_large=False):
        super().__init__("Cloud evidence review unavailable")
        self.retry_after_seconds = retry_after_seconds
        self.request_too_large = request_too_large


def cloud_retry_remaining():
    with _COOLDOWN_LOCK:
        return max(0.0, _COOLDOWN_UNTIL - time.monotonic())


def note_cloud_rate_limit(error):
    """Conservatively honor the provider's Retry-After across this app process."""
    global _COOLDOWN_UNTIL
    if getattr(error, "status_code", None) != 429:
        return None
    headers = getattr(getattr(error, "response", None), "headers", {}) or {}
    try:
        seconds = float(headers.get("retry-after", ""))
    except (TypeError, ValueError):
        seconds = 60.0
    if not math.isfinite(seconds) or seconds < 0:
        seconds = 60.0
    with _COOLDOWN_LOCK:
        _COOLDOWN_UNTIL = max(_COOLDOWN_UNTIL, time.monotonic() + seconds + 1.0)
    print("Cloud retry-after (seconds):", seconds, flush=True)
    for name in ("x-ratelimit-limit-requests", "x-ratelimit-remaining-requests",
                 "x-ratelimit-reset-requests", "x-ratelimit-limit-tokens",
                 "x-ratelimit-remaining-tokens", "x-ratelimit-reset-tokens"):
        value = headers.get(name)
        # Only log bounded numeric values and time-duration strings, never arbitrary provider text.
        if isinstance(value, str) and len(value) <= 32 and all(c in "0123456789.dhms" for c in value):
            print(name + ":", value, flush=True)
    return seconds + 1.0


def _is_evidence_review(prompt):
    return (
        "\n\nQUALITY REVIEW — return only a compact JSON object" in prompt
        and "\n\nDRAFT START\n" in prompt
        and prompt.endswith("\nDRAFT END")
    )


def _review_prompt(prompt):
    # Keep every source and the entire draft. Compact the RESPONSE, not the review.
    before, marker, draft = prompt.rpartition("\n\nDRAFT START\n")
    return (before + "\n\nReview every section and every material claim. Return compact JSON only. "
            "Keep each exact old/new correction and unresolved issue as short as possible "
            "without losing meaning. Never omit a material issue to fit the response; "
            "if exact corrections are too extensive, report the unresolved issue. "
            "Do not declare a pass unless the review is complete." + marker + draft)


def _rate_limit_wait(error):
    wait = note_cloud_rate_limit(error)
    return wait if wait is not None and wait <= _REVIEW_MAX_WAIT else None


def log_usage(response, stage, model):
    """Safe usage diagnostics; no request text, key, or response content."""
    usage = getattr(response, "usage", None)
    if usage is None:
        return
    values = []
    for attr in ("prompt_tokens", "completion_tokens", "total_tokens"):
        count = getattr(usage, attr, None)
        if type(count) is int and count >= 0:
            values.append(f"{attr}={count}")
    if values:
        print("AI usage:", stage, model, *values, flush=True)


def generate_response(prompt):
    if _MODEL_DISABLED.get() or (_AUTO_RESEARCH.get() and cloud_retry_remaining()):
        raise EvidenceOnlyMode(math.ceil(cloud_retry_remaining()))
    review = _is_evidence_review(prompt)
    audited_draft = not review and "MANDATORY EVIDENCE AND STRATEGY RULES" in prompt
    request_too_large = False
    api_key = os.getenv("GROQ_API_KEY")

    if review and "\n\nDRAFT START\n[Offline backup - limited analysis]" in prompt:
        print("AI review skipped: offline draft; manual verification required.")
        raise RuntimeError("Review unavailable for offline draft")

    if api_key and not cloud_retry_remaining():
        client = Groq(api_key=api_key, timeout=25.0 if review else 20.0, max_retries=0)
        choices = [GROQ_FAST_MODEL, GROQ_MODEL] if review else [GROQ_MODEL, GROQ_FAST_MODEL]
        models = list(dict.fromkeys(model for model in choices if model))
        review_retry_used = False
        stop_review = False
        small_review = False
        for model in models:
            while True:
                if cloud_retry_remaining():
                    break
                content = _review_prompt(prompt) if review else prompt
                limit = (_SMALL_REVIEW_TOKEN_LIMIT if small_review else _REVIEW_TOKEN_LIMIT) if review else (_AUDITED_DRAFT_TOKEN_LIMIT if audited_draft else 4096)
                options = dict(model=model,
                               messages=[{"role": "user", "content": content}],
                               temperature=0.1 if review else 0.3,
                               max_completion_tokens=limit)
                if review or audited_draft:
                    print("AI request budget:", "review" if review else "audited draft", model,
                          "input_bytes=" + str(len(content.encode("utf-8"))),
                          "max_completion_tokens=" + str(limit), flush=True)
                if review and model in _GPT_OSS_MODELS:
                    # Compact reasoning; the entire task, evidence and draft still reach the reviewer.
                    options["extra_body"] = {
                        "reasoning_effort": "low",
                        "response_format": {"type": "json_object"},
                    }
                elif audited_draft and model in _GPT_OSS_MODELS:
                    options["extra_body"] = {"reasoning_effort": "low"}
                try:
                    response = client.chat.completions.create(**options)
                    log_usage(response, "review" if review else "generation", model)
                    choice = response.choices[0]
                    answer = choice.message.content
                    if (review or audited_draft) and getattr(choice, "finish_reason", None) == "length":
                        print("AI response truncated:", "review" if review else "audited draft", model, flush=True)
                        break
                    if isinstance(answer, str) and answer.strip():
                        print("AI Engine (Review):" if review else "AI Engine:", model, flush=True)
                        return answer
                    break
                except APIError as error:
                    status = getattr(error, "status_code", None)
                    # Do not log response bodies, prompts, API keys or credentials.
                    print("Cloud unavailable (review):" if review else "Cloud unavailable:",
                          type(error).__name__, "model:", model, "HTTP:", status, flush=True)
                    if status == 413 and review:
                        request_too_large = True
                        if not small_review:
                            # One smaller response reservation; never truncate source context or draft.
                            small_review = True
                            print("Review request too large; retrying once with smaller response budget.", flush=True)
                            continue
                        # Do not send the same oversized payload to another model.
                        stop_review = True
                        break
                    wait = _rate_limit_wait(error)
                    if status == 429:
                        if review and not review_retry_used and wait is not None:
                            review_retry_used = True
                            print("AI review: waiting", wait, "seconds before one retry.")
                            time.sleep(wait)
                            continue
                        # No immediate extra requests after a second or long 429.
                        stop_review = True
                    break
            if stop_review:
                break

    if cloud_retry_remaining():
        print("Cloud cooldown active (seconds remaining):", math.ceil(cloud_retry_remaining()), flush=True)

    if review:
        print("AI evidence review unavailable: local fallback disabled for review.", flush=True)
        raise EvidenceReviewUnavailable(math.ceil(cloud_retry_remaining()), request_too_large=request_too_large)

    if _AUTO_RESEARCH.get() and cloud_retry_remaining():
        raise EvidenceOnlyMode(math.ceil(cloud_retry_remaining()))
    # Keep the original ordinary generation/local fallback behavior unchanged.
    print("AI Engine:", LOCAL_MODEL)
    response = requests.post(
        f"{OLLAMA_URL}/api/generate",
        json={
            "model": LOCAL_MODEL,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "30m",
            "options": {"num_gpu": -1, "num_ctx": 4096, "num_predict": 1000},
        },
        timeout=90,
    )
    response.raise_for_status()
    return "[Offline backup - limited analysis]\n\n" + response.json()["response"]
