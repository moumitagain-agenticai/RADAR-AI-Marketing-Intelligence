"""Offline regression tests. Does not send any requests or modify project files."""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from services.intelligence_quality import enriched_context, news_context, checked_intelligence, risk_flags, missing_sections
from services.intelligence_baselines import *
from agents import market_intelligence, competitor_intelligence, stakeholder_channel

NOW = datetime(2026, 12, 25, 10, 0, tzinfo=timezone.utc)
START = NOW - timedelta(days=30)
sample = [
    {"title": "CynLr and Tech Mahindra Partner to Advance AI-Powered Adaptive Manufacturing", "source": "A", "link": "https://example.org/a", "published": "Tue, 22 Dec 2026 06:00:30 GMT"},
    {"title": "CynLr and Tech Mahindra deploy quick-learning AI robots in manufacturing", "source": "B", "link": "https://example.org/b", "published": "Fri, 11 Dec 2026 08:35:16 GMT"},
    {"title": "Teradyne Robotics Launches R&D Facilities in Bengaluru", "source": "C", "link": "https://example.org/c", "published": "Mon, 21 Dec 2026 06:09:47 GMT"},
    {"title": "Teradyne Robotics Opens Bengaluru R&D Center for Robotics and AI", "source": "D", "link": "https://example.org/d", "published": "Sat, 19 Dec 2026 15:03:00 GMT"}
]
news = news_context(sample + [sample[0]])
assert news["count"] == 4 and news["known_groups"] == 2 and news["duplicate_links"] == 1
assert "P101" not in enriched_context(NOW, "Unrelated automobile company")["ids"]
assert "P103" not in enriched_context(NOW, "CynLr", "industrial robotics India")["ids"]
assert "P103" in enriched_context(NOW, "Teradyne Robotics")["ids"]
print("Evidence scope and repeated announcement handling: PASS")

topic = "Develop a B2B brand positioning and marketing strategy for CynLr in the Indian industrial robotics market."
profiles = [
    enriched_context(NOW,topic),
    enriched_context(NOW,"CynLr","Teradyne Robotics"),
    enriched_context(NOW,"CynLr","Industrial robotics in India")]
builders = [
    market_fallback(topic, profiles[0]["ids"], NOW, START),
    comp_fallback("CynLr","Teradyne Robotics",profiles[1]["ids"],NOW,START),
    stakeholder_fallback("CynLr","Industrial robotics in India","Build qualified pilot opportunities through stakeholder engagement and direct and partner channels.",profiles[2]["ids"],NOW)]
assert all(builders)
sections = (MARKET_SECTIONS, COMPETITOR_SECTIONS, STAKEHOLDER_SECTIONS)
from services.guardrail_service import check_report
for profile,builder,sec in zip(profiles,builders,sections):
    body = builder()
    assert not missing_sections(body,sec), missing_sections(body,sec)
    assert not check_report(body,news["count"],profile["ids"]), check_report(body,news["count"],profile["ids"])
    assert not risk_flags(body,sec), risk_flags(body,sec)
    def unsafe(prompt): return "## Bad report\nRisk-free solution. Cut cycle-time by 20% proven in Mahindra pilot. (Profile P2)"
    res = checked_intelligence(unsafe, "Test", news, profile, sec, NOW, builder)
    assert "Controlled strategy draft" in res["status"] and res["report"] == body
    # Unknown/generic query: do not answer with curated company-specific report.
    res = checked_intelligence(unsafe, "Test", news, profile, sec, NOW)
    assert "not released" in res["report"]
print("Critical claim, completeness, citation and controlled fallback checks: PASS")
assert not market_fallback("CynLr India robotics financial valuation",profiles[0]["ids"],NOW,START)
assert not comp_fallback("CynLr","Other company",profiles[1]["ids"],NOW,START)
assert not stakeholder_fallback("Other Company","India robotics","Channel strategy",profiles[2]["ids"],NOW)
assert not missing_sections("## 5. 30–60–90 day action plan",("30-60-90 day action plan",))
print("Generic input scope and heading normalization: PASS")

# Cloud-reviewed response can pass without a fallback if all headings and citations present.
draft = "\n".join("## "+h+"\nResearch action (Profile P2)." for h in MARKET_SECTIONS)
responses = iter([draft, '{"verdict":"pass","edits":[],"unresolved":[]}'])
res = checked_intelligence(lambda _:next(responses), "Test",news,profiles[0],MARKET_SECTIONS,NOW,builders[0])
assert "review completed" in res["status"] and res["report"] == draft
print("Reviewed AI route remains functional: PASS")

# Test all three actual public entry points, with news and AI mocked.
class FixedDatetime(datetime):
    @classmethod
    def now(cls,tz=None): return NOW
for module, fn, args in [
    (market_intelligence,market_intelligence.analyze_market,(topic,30,"Industrial robotics India")),
    (competitor_intelligence,competitor_intelligence.analyze_competitor,("CynLr","Teradyne Robotics",30)),
    (stakeholder_channel,stakeholder_channel.analyze_stakeholder_channel,("CynLr","Industrial robotics in India","Build qualified pilot opportunities through stakeholder engagement and direct and partner channels.",30)),
]:
    with patch.object(module,"datetime",FixedDatetime), patch.object(module,"fetch_news",return_value=sample), patch.object(module,"generate_response",side_effect=RuntimeError("simulated unavailable")):
        output = fn(*args)
        assert "Controlled strategy draft" in output
        assert "https://example.org/a" in output and "News Sources" in output
        # Exercise existing PDF service if available: no output written to disk.
        from services.professional_pdf import generate_pdf
        pdf = generate_pdf("Quality check",output)
        assert pdf.startswith(b"%PDF") and len(pdf)>1000
print("Agents 1–3 entry point, offline fallback and existing PDF generation: PASS")
print("Day 1 regression tests: PASS (mock AI/news; no live verification)")
