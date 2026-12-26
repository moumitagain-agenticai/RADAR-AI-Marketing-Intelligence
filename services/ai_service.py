"""Shared AI generation service with a bounded, cloud-only evidence-review path."""
import os
import time
import math
import requests
from dotenv import load_dotenv
from groq import Groq, APIError
from config import GROQ_MODEL, GROQ_FAST_MODEL, LOCAL_MODEL, OLLAMA_URL

load_dotenv()

_REVIEW_TOKEN_LIMIT = 4096
_REVIEW_MAX_WAIT = 45.0
_GPT_OSS_MODELS = {"openai/gpt-oss-20b", "openai/gpt-oss-120b"}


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
    if getattr(error, "status_code", None) != 429:
        return None
    headers = getattr(getattr(error, "response", None), "headers", {}) or {}
    try:
        seconds = float(headers.get("retry-after", ""))
    except (TypeError, ValueError):
        return None
    if not math.isfinite(seconds) or seconds < 0:
        return None
    print("Cloud retry-after (seconds):", seconds)
    # A little padding ensures we do not retry before the provider's deadline.
    wait = seconds + 1.0
    return wait if wait <= _REVIEW_MAX_WAIT else None


def generate_response(prompt):
    review = _is_evidence_review(prompt)
    api_key = os.getenv("GROQ_API_KEY")

    if review and "\n\nDRAFT START\n[Offline backup - limited analysis]" in prompt:
        print("AI review skipped: offline draft; manual verification required.")
        raise RuntimeError("Review unavailable for offline draft")

    if api_key:
        client = Groq(api_key=api_key, timeout=25.0 if review else 20.0, max_retries=0)
        choices = [GROQ_FAST_MODEL, GROQ_MODEL] if review else [GROQ_MODEL, GROQ_FAST_MODEL]
        models = list(dict.fromkeys(model for model in choices if model))
        review_retry_used = False
        stop_review = False
        for model in models:
            while True:
                options = dict(model=model,
                               messages=[{"role": "user", "content": _review_prompt(prompt) if review else prompt}],
                               temperature=0.1 if review else 0.3,
                               max_completion_tokens=_REVIEW_TOKEN_LIMIT if review else 4096)
                if review and model in _GPT_OSS_MODELS:
                    # Lower reasoning overhead on the fast reviewer only; maintain the
                    # main model's default medium effort when used as backup reviewer.
                    # extra_body is passed by the SDK to the documented API parameters.
                    options["extra_body"] = {
                        "reasoning_effort": "low" if model == "openai/gpt-oss-20b" else "medium",
                        "response_format": {"type": "json_object"},
                    }
                try:
                    response = client.chat.completions.create(**options)
                    choice = response.choices[0]
                    answer = choice.message.content
                    if review and getattr(choice, "finish_reason", None) == "length":
                        print("AI review response truncated:", model)
                        break
                    if isinstance(answer, str) and answer.strip():
                        print("AI Engine (Review):" if review else "AI Engine:", model)
                        return answer
                    break
                except APIError as error:
                    status = getattr(error, "status_code", None)
                    # Do not log response bodies, prompts, API keys or credentials.
                    print("Cloud unavailable (review):" if review else "Cloud unavailable:",
                          type(error).__name__, "HTTP:", status)
                    wait = _rate_limit_wait(error)
                    if review and status == 429:
                        if not review_retry_used and wait is not None:
                            review_retry_used = True
                            print("AI review: waiting", wait, "seconds before one retry.")
                            time.sleep(wait)
                            continue
                        # No immediate extra requests after a second or long 429.
                        stop_review = True
                    break
            if stop_review:
                break

    if review:
        print("AI evidence review unavailable: local fallback disabled for review.")
        raise RuntimeError("Cloud evidence review unavailable")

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
