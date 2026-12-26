"""Offline smoke tests. No API calls, no credentials, no package installation."""
import re
from unittest.mock import patch
from agents import technical_content as agent
from services import content_marketing_service as service
from services.content_pdf import generate_content_pdf, ONE_PAGE
from services.editorial_pdf import LINKS
from services.sales_one_pager import clx1_sales_blocks, render_clx1_sales_pdf


TOPICS = [
    ("CynLr", "CLX1 vision and qualified technical discussions"),
    ("CynLr", "CyRo assembly pilot"),
    ("CynLr", "Cynoid 7A multi-station pilot"),
    ("CynLr", "Mantroid retrieval pilot"),
    ("CynLr", "Tech Mahindra partnership"),
    ("Teradyne Robotics", "robotics portfolio"),
]
AUDIENCE = "Manufacturing plant heads and automation engineers"


def run():
    generated = 0
    with patch.object(agent, "fetch_news", return_value=[]), patch.object(
        service, "_cloud_plan", return_value='{"role":"operations_engineering","cta":"evaluation","hook":"question"}'
    ):
        agent._cached_news.cache_clear()
        for company, topic in TOPICS:
            for fmt in agent.CONTENT_FORMATS:
                result = agent.analyze_technical_content(company, AUDIENCE, topic, fmt)
                assert result["blocks"], (company, topic, fmt, result["status"])
                assert all(url in LINKS for url in re.findall(r"https?://[^\s)]+",result["text"]))
                assert not re.search(r"software.only|\d+\s*%", result["text"], re.I)
                assert "NOT APPROVED FOR PUBLICATION" in result["review"]
                assert "https://" in result["review"]
                assert "Claim register" not in result["text"]
                tags = {t for block in result["blocks"] for t in block["tags"]}
                assert set(agent.COVERAGE) <= tags
                if fmt == "B2B outreach email":
                    assert result["text"].startswith("Subject:")
                    assert "Hi [First name]" in result["text"]
                    assert "Best regards" in result["text"]
                if fmt == "LinkedIn post":
                    assert "#" in result["text"] and "Subject:" not in result["text"]
                if fmt == "Sales one-pager":
                    if "sales_feature" in {b["kind"] for b in result["blocks"]}:
                        assert "A new part shouldn't stop your shift." in result["text"]
                        assert "Request a demo" in result["text"]
                    else:
                        assert "Your challenge" in result["text"]
                        assert "Next step:" in result["text"]
                pdf = generate_content_pdf(result)
                assert pdf.startswith(b"%PDF")
                if company == "CynLr":
                    assert b"https://www.cynlr.com/" in pdf
                    assert b"mailto:contact@cynlr.com" in pdf
                if fmt == "Sales one-pager" and "sales_feature" in {b["kind"] for b in result["blocks"]}:
                    assert b"https://www.cynlr.com/contact-us" in pdf
                    assert b"https://www.cynlr.com/newsroom/sushitech-tokyo" in pdf
                if fmt in ONE_PAGE:
                    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
                if fmt == "Product brochure":
                    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 3
                if fmt in {"Technical blog", "Technical explainer"}:
                    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 2
                if fmt in {"Product brochure","Technical blog","Technical explainer"}:
                    assert "visual_table" in {b["kind"] for b in result["blocks"]}
                    if fmt in {"Product brochure","Technical blog"}:
                        assert "flow" in {b["kind"] for b in result["blocks"]}
                if fmt=="Sales one-pager" and any(b["kind"]=="sales_feature" for b in result["blocks"]):
                    assert result["blocks"] == clx1_sales_blocks()
                generated += 1
        print(f"Format, claim mapping, structure and editorial PDF checks: PASS ({generated} cases)")
        for audience, topic in (("CFO and investors", "CLX1 technology"),
                                (AUDIENCE, "CyRo assembly pilot")):
            result = agent.analyze_technical_content("CynLr", audience, topic, "Sales one-pager")
            assert result["blocks"] and not any(b["kind"] == "sales_feature" for b in result["blocks"])
            assert generate_content_pdf(result).startswith(b"%PDF")
        print("Frozen CLX1 scope and official contact-link checks: PASS")
        result = agent.analyze_technical_content("Unknown Example Company", AUDIENCE, "robots", "Sales one-pager")
        assert not result["blocks"] and "No marketing" not in result["text"]
        assert "Evidence gap" in result["review"]
        result = agent.analyze_technical_content("CynLr", AUDIENCE, "Quarterly financial earnings", "LinkedIn post")
        assert not result["blocks"]
        result = agent.analyze_technical_content("CynLr", AUDIENCE, "CyRo and Mantroid", "Technical blog")
        assert not result["blocks"]
        result = agent.analyze_technical_content("", AUDIENCE, "CLX1", "Technical blog")
        assert result["error"]
    print("Unsupported company, topic, ambiguous product and missing input: PASS")
    agent._cached_news.cache_clear()
    with patch.object(agent, "fetch_news", side_effect=RuntimeError("mock news failure")), patch.object(
        service, "_cloud_plan", side_effect=RuntimeError("mock rate limit")
    ):
        result = agent.analyze_technical_content("CynLr", AUDIENCE, "CLX1", "B2B outreach email")
        assert result["blocks"] and "Rule-based fallback" in result["status"]
        assert "News retrieval unavailable" in result["review"]
    with patch.object(agent, "fetch_news", return_value=[]), patch.object(
        service, "_cloud_plan", return_value='{"role":"invented","cta":"100% guarantee","hook":"question","url":"https://fake.invalid"}'
    ):
        agent._cached_news.cache_clear()
        result = agent.analyze_technical_content("CynLr", AUDIENCE, "CLX1", "LinkedIn post")
        assert result["blocks"] and "Rule-based fallback" in result["status"]
        assert "fake.invalid" not in result["text"]
    print("Rate limit, unavailable news and invalid model plan: PASS")
    print("Agent 4 editorial offline tests: PASS")


if __name__ == "__main__":
    run()
