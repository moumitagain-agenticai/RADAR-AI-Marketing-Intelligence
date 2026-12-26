"""Offline regression checks. No real AI calls, news fetches, or credentials required."""
from datetime import datetime, timezone
from unittest.mock import patch
from pathlib import Path
import io
import json
import re
from services import planning_service as service
from services.planning_baselines import GTM_SECTIONS, CAMPAIGN_SECTIONS, gtm_draft
from services.planning_pdf import generate_planning_pdf
from agents.gtm_strategy import analyze_gtm
from agents.campaign_planning import analyze_campaign

BRIEF=("CynLr","CLX1 vision stack and CyRo","Industrial robotics in India",
       "Automotive component and electronics manufacturers","Generate qualified pilot opportunities")
NOW=datetime(2026,12,25,12,0,tzinfo=timezone.utc)
NEWS=[{"title":"CynLr announcement reported by Example News","source":"Example News",
       "published":"Fri, 25 Dec 2026 09:00:00 GMT","link":"https://example.com/test-only"}]

def assert_valid(result,sections):
    assert not result["errors"],result["errors"]
    text=result["report"]
    assert all("## "+h in text for h in sections)
    assert "Independent" in text or "independent" in text
    assert "## Recent News Sources" in text and "## Company and Market Background Sources" in text
    assert not re.search(r"\(Profile P\d+|\(Sources? \d+",text)
    return text

def main():
    with patch.object(service,"fetch_news",return_value=NEWS),patch.object(service,"generate_response",side_effect=RuntimeError("mock quota")):
        g=service.generate_plan("gtm",*BRIEF,now=NOW)
        t=assert_valid(g,GTM_SECTIONS)
        assert g["status"]=="Controlled planning draft"
        assert "CynLr CLX1 product description](https://www.cynlr.com/" in t
        assert "CynLr CyRo product description" in t and "Example News" in t
        assert all(p in t for p in ("Days 1–30","Days 31–60","Days 61–90"))
        assert "qualified opportunity" in t.lower() and "Baselines" in t
        for duration in (30,60,90):
            for channels in (["Email"],["LinkedIn","Email","Website","Direct sales"],["Events","Partner outreach","Webinar"]):
                c=service.generate_plan("campaign",*BRIEF,duration=duration,channels=channels,now=NOW)
                t=assert_valid(c,CAMPAIGN_SECTIONS)
                assert c["status"]=="Controlled planning draft"
                for phase in (f"Days 1–{duration//3}",f"Days {duration//3+1}–{2*duration//3}",f"Days {2*duration//3+1}–{duration}"):
                    assert phase in t
                assert all(ch in t for ch in channels)
                assert "A/B test" in t and "Sales acceptance" in t and "CTA" in t
                assert "No invented spend" in t
        print("CynLr planning, citation display, duration/channel combinations: PASS")
    with patch.object(service,"fetch_news",side_effect=RuntimeError("offline")),patch.object(service,"generate_response",side_effect=AssertionError("must not call AI")) as model:
        generic=("Example Industrial Co","Sealing equipment","Food processing in India","Regional processing plants","Qualified enquiries")
        for kind,opts,sec in (("gtm",{},GTM_SECTIONS),("campaign",{"duration":30,"channels":["Email"]},CAMPAIGN_SECTIONS)):
            t=assert_valid(service.generate_plan(kind,*generic,use_ai=False,now=NOW,**opts),sec)
            assert "No matching background records" in t and "No recent news sources" in t
            assert "CynLr" not in t and "CLX1" not in t
            assert all(v in t for v in generic)
        assert model.call_count==0
        assert analyze_gtm("",*BRIEF[1:])["errors"]
        assert analyze_campaign(*BRIEF,channels=[])["errors"]
        assert analyze_campaign(*BRIEF,channels=["Unknown"])["errors"]
        assert not model.called
        print("Generic brief, missing evidence, no-model mode and validation: PASS")
    # Simulate a good AI generation and structured review using the actual shared guardrail.
    draft=gtm_draft(dict(zip(("company","offer","market","audience","objective"),BRIEF)),{"P2","P3","P6"})
    draft=draft.replace("–","-")
    calls=[]
    def reviewed(prompt):
        calls.append(prompt)
        return '{"verdict":"pass","edits":[],"unresolved":[]}' if "QUALITY REVIEW" in prompt else draft
    with patch.object(service,"fetch_news",return_value=NEWS),patch.object(service,"generate_response",side_effect=reviewed):
        result=service.generate_plan("gtm",*BRIEF,now=NOW)
        assert result["status"]=="AI-reviewed strategy draft",result["report"][:400]
        assert len(calls)==2
        assert_valid(result,GTM_SECTIONS)
    # Unknown source, truncated draft, unsupported performance assurance, review failure.
    for bad in (draft.replace("(Profile P2)","(Profile P999)"),draft.split("## Risks")[0],
                draft.replace("Demand and market-size estimates remain unknown.","Risk-free pilot guaranteed.")):
        with patch.object(service,"fetch_news",return_value=NEWS),patch.object(service,"generate_response",side_effect=[bad,'{"verdict":"pass","edits":[],"unresolved":[]}']):
            res=service.generate_plan("gtm",*BRIEF,now=NOW)
            assert res["status"]=="Controlled planning draft"
            assert "P999" not in res["report"] and "Risk-free pilot guaranteed" not in res["report"]
    with patch.object(service,"fetch_news",return_value=NEWS),patch.object(service,"generate_response",side_effect=[draft,RuntimeError("rate limit")]):
        assert service.generate_plan("gtm",*BRIEF,now=NOW)["status"]=="Controlled planning draft"
    refs={"P2":("CLX1","https://example.com/official",""),"P3":("CyRo","https://example.com/cyro",""),"N1":("Headline","https://example.com/news","")}
    assert "CLX1" in service.readable_citations("Description (Profile P2, P3). (Source 1)",refs)
    for bad in ("(Profile P99)","(Profile P2-P4)","(Sources 1-3)","(P2, P3, P99)","[fabricated](https://example.com)"):
        try:
            service.readable_citations(bad,refs)
        except ValueError:
            pass
        else:
            raise AssertionError("Bad citation accepted: "+bad)
    print("Reviewed AI route and unsafe/incomplete draft rejection: PASS")
    # Regression for observed live-report issues: one announcement, market evidence,
    # sector-specific plans, calendar coverage, event date scope and all channels.
    all_channels=list(service.CHANNELS)
    repeated=[{"title": "CynLr and Tech Mahindra partnership for manufacturing - Fixture "+str(i),
               "source":"Fixture "+str(i),"published":"Fri, 11 Dec 2026 08:00:00 GMT",
               "link":"https://example.com/fixture/"+str(i)} for i in range(6)]
    with patch.object(service,"fetch_news",return_value=repeated):
        g=service.generate_plan("gtm",*BRIEF,now=NOW,use_ai=False)["report"]
        assert "10,500" in g and "IFR World Robotics 2026" in g
        assert "Automotive component suppliers" in g and "Electronics manufacturers" in g
        assert "6 links, likely reporting the same announcement" in g
        assert "Illustrative workload scenario (not a forecast)" in g
        assert "CynLr Mantroid product listing" not in g
        for duration in (30,60,90):
            for selected in (all_channels,["Email"],["Events","Partner outreach","Webinar"]):
                report=service.generate_plan("campaign",*BRIEF,now=NOW,duration=duration,channels=selected,use_ai=False)["report"]
                weekly=report.split("Weekly activation calendar")[1].split("## Lead Qualification")[0]
                ranges=[(int(a),int(b)) for a,b in re.findall(r"^\| Days (\d+)–(\d+) \|",weekly,re.M)]
                assert ranges==[(lo,min(lo+6,duration)) for lo in range(1,duration+1,7)],ranges
                assert all(ch in weekly for ch in selected)
                if "Events" in selected:
                    assert f"campaign days 28–{min(duration,34)} overlap" in weekly
                else:
                    assert "IMTEX official schedule" not in report and "Conditional event window" not in report
                assert f"{duration//30*10} accounts" in report
        after=datetime(2027,2,1,12,0,tzinfo=timezone.utc)
        late=service.generate_plan("campaign",*BRIEF,now=after,duration=90,channels=["Events"],use_ai=False)["report"]
        assert "Conditional event window" not in late and "IMTEX official schedule" not in late
    print("Live-report regressions: market indicator, sector targeting, duplicate-source grouping, weekly ranges, selected channels and event timing: PASS")

    # Both public entry points and PDF generation.
    with patch.object(service,"fetch_news",return_value=[]):
        for result,title,sections in (
            (analyze_gtm(*BRIEF,use_ai=False),"GTM Strategy Report",GTM_SECTIONS),
            (analyze_campaign(*BRIEF,duration=60,channels=["LinkedIn","Email","Website"],use_ai=False),"Campaign Planning Report",CAMPAIGN_SECTIONS)):
            report=assert_valid(result,sections)
            pdf=generate_planning_pdf(title,report)
            assert pdf.startswith(b"%PDF") and len(pdf)>5000
    print("Agent 5 and 6 entry points and PDF export: PASS")
    print("DAY 2 OFFLINE TESTS PASSED (mock AI/news; not live source verification).")

if __name__=="__main__":
    main()
