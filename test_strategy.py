"""Offline strategic enhancement tests: no network, no paid API, no actual company data."""
from copy import deepcopy
from decimal import Decimal as D
from datetime import date,timedelta
import json
from services.marketing_metrics import plan_budget,performance,default_plan_rows,sample_csv,FIELDS
from services.metrics_strategy import strategic_review,allocation_option,CONTEXTS
from services.metrics_reports import build_budget_report,build_performance_report
from services.metrics_pdf import generate_metrics_pdf

def main():
    p=plan_budget("Private Demo Name","INR","2026-12-25",90,300000,default_plan_rows(),5,300000,40)
    original=deepcopy(p);s=strategic_review(p,CONTEXTS[0]);o=s["option"]
    assert p==original and o["donor"]=="Events" and o["receiver"]=="Email"
    assert o["shift_pct"]==5 and o["released"]==o["received"]==15000
    assert sum(x["spend"] for x in o["allocations"])==p["budget"]
    assert o["alternative"]["leads"]-o["original"]["leads"]==D("4.5")
    assert abs(o["alternative"]["marketing_roi"]-o["original"]["marketing_roi"]-9)<D("0.00000001")
    report=build_budget_report(p,{"strategy":s})
    assert "6.25%" in report and "CPL-only sensitivity" in report and "not an approved recommendation" in report
    for rows,margin in [([dict(channel="Email",share_pct=100,cpl=100)],40),([dict(channel="Email",share_pct=50,cpl=100),dict(channel="Website",share_pct=50,cpl=100)],0)]:
        a=plan_budget("Demo","INR","2026-12-25",30,1000,rows,5,1000,margin)
        assert allocation_option(a) is None
        if not margin: assert any(x[0]=="negative" for x in strategic_review(a,CONTEXTS[0])["issues"])
    print("Budget: unchanged base, bounded reallocation and edge cases: PASS")
    q=performance(p["company"],"INR",sample_csv("2026-12-25",90),40,"demo","2026-12-25","2027-03-24",True,p,True)
    before=deepcopy(q);r=strategic_review(q,CONTEXTS[0]);assert q==before
    assert "below the plan" in r["summary"] and "higher" in r["summary"] and "conditional" in r["summary"]
    assert "24,000.00" in r["summary"] and "no recorded acquisitions" in r["summary"]
    assert any("Partner outreach" in x[0] for x in r["actions"])
    assert len(r["channels"])==len(q["channels"])
    z=performance("Demo","INR",",".join(FIELDS)+"\n2026-01-01,Email,0,,,0,0,0,0,,\n",40,"demo","2026-01-01","2026-01-01")
    assert any(x[0]=="missing" for x in strategic_review(z,CONTEXTS[3])["issues"])
    assert "N/A" in strategic_review(z,CONTEXTS[0])["summary"]
    # Uploaded CSV route: test a historical explicitly synthetic fixture.
    start=(date.today()-timedelta(days=89)).isoformat()
    u=performance("SYNTHETIC TEST","INR",sample_csv(start,90),40,"uploaded",start,date.today().isoformat())
    assert u["totals"]==q["totals"] and u["source_mode"]=="uploaded"
    print("Performance: quantified comparison, scope/lag checks, missing values and upload route: PASS")
    def model(prompt):
        assert "Private Demo Name" not in prompt and "123000" not in prompt and "2026-12-25" not in prompt
        obj=json.loads(prompt[prompt.index("{"):])
        options=obj["options"];return json.dumps({"order":list(reversed(options)),"choices":{k:v[1] for k,v in options.items()}})
    for result in [p,q]:
        a=strategic_review(result,CONTEXTS[0],False);b=strategic_review(result,CONTEXTS[0],True,model)
        assert b["mode"].startswith("AI selected") and b["actions"]!=a["actions"] and b["summary"]==a["summary"]
        for bad in [lambda x:"Made up ROI: 900%",lambda x:'{"order":[],"choices":{}}',lambda x:'{"order":null,"choices":{}}']:
            f=strategic_review(result,CONTEXTS[0],True,bad)
            assert "unavailable or invalid" in f["mode"] and f["actions"]==a["actions"]
        c=strategic_review(result,CONTEXTS[2])
        assert c["context_note"]!=a["context_note"] and c["channels"]!=a["channels"]
    print("Context-specific tactics, AI changed actions, rejected invalid output, private values withheld: PASS")
    for result,s,fn,rows,title in [(p,s,build_budget_report,p["allocations"],"Budget & ROI Planning"),(q,r,build_performance_report,q["channels"],"Performance Analytics")]:
        txt=fn(result,{"strategy":s})
        data=generate_metrics_pdf(title,txt,rows,"INR",demo=True,result=result)
        assert data.startswith(b"%PDF") and len(data)>10000 and "Priority action register" in txt
    print("Strategic text and PDF reports: PASS")
    print("STRATEGY OFFLINE TESTS PASSED (mock AI; real provider and laptop UI not tested).")

if __name__=="__main__":main()
