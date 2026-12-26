"""Reproducible offline acceptance tests (standard library + existing PDF renderer)."""
from datetime import date,timedelta
from decimal import Decimal as D
from services.marketing_metrics import *
from services.metrics_reports import *
from services.metrics_recommendations import *
from services.metrics_pdf import generate_metrics_pdf
from agents.budget_roi import analyze_budget_roi
from agents.performance_analytics import analyze_performance

def fail(fn,*args,**kwargs):
    try: fn(*args,**kwargs)
    except ValueError: return
    raise AssertionError("Invalid case accepted: "+fn.__name__)

def main():
    start="2026-01-01";end="2026-03-31"
    rows=[dict(channel="Paid search",share_pct=60,cpl=100),dict(channel="Email",share_pct=40,cpl=200)]
    p=analyze_budget_roi("Example Co","INR",start,90,10000,rows,10,1000,50)
    b=p["scenarios"][1]
    assert p["end"]==end and b["leads"]==80 and b["customers"]==8 and b["revenue"]==8000
    assert b["gross_profit"]==4000 and b["net_contribution"]==-6000 and b["marketing_roi"]==-60
    assert b["marketing_cac"]==1250 and b["cpl"]==125 and b["roas"]==1
    assert p["break_even_customers"]==20
    assert p["scenarios"][0]["customers"]<b["customers"]<p["scenarios"][2]["customers"]
    assert sum(x["spend"] for x in p["allocations"])==10000
    uneven=plan_budget("Demo","USD",start,30,D("0.03"),[
        dict(channel="Email",share_pct="33.33",cpl=1),dict(channel="Website",share_pct="33.33",cpl=1),
        dict(channel="LinkedIn",share_pct="33.34",cpl=1)],0,0,0)
    assert sum(x["spend"] for x in uneven["allocations"])==D(".03")
    assert uneven["scenarios"][1]["marketing_cac"] is None and uneven["break_even_customers"] is None
    assert uneven["scenarios"][1]["roas"] is None and uneven["scenarios"][1]["marketing_roi"]==-100
    for args in [
        ("Example","INR",start,90,-1,rows,10,1000,50),
        ("Example","INR",start,90,10000,[dict(channel="Email",share_pct=99,cpl=100)],10,1000,50),
        ("Example","INR",start,90,10000,[dict(channel="Email",share_pct=100,cpl=0)],10,1000,50),
        ("Example","INR",start,90,10000,rows,101,1000,50),
        ("Example","INR",start,90,10000,rows,float("nan"),1000,50),
        ("Example","INR",start,90,10000,rows,10,1000,101),
        ("[unsafe](https://example.com)","INR",start,90,10000,rows,10,1000,50),
        ("Example","INR","2026-02-30",90,10000,rows,10,1000,50)]:
        fail(plan_budget,*args)
    print("Agent 7: exact budget reconciliation, scenarios, CPL/CAC/ROI/paid-only ROAS and break-even: PASS")
    head=",".join(FIELDS)+"\n"
    content=head+"2026-01-01,Paid search,6000,1000,50,60,30,6,6000,6000,6000\n2026-03-31,Email,4000,2000,100,20,10,2,2000,0,0\n"
    q=analyze_performance("Example Co","INR",content,50,"demo",start,end,True,p,True)
    t=q["totals"]
    for k,v in (("spend",10000),("leads",80),("customers",8),("revenue",8000),("cpl",125),("marketing_cac",1250),("marketing_roi",-60),("roas",1),("ctr",5)):
        assert t[k]==v,(k,t[k])
    assert len(q["comparisons"])==5 and all(x["delta"]==0 for x in q["comparisons"])
    assert len(q["trends"])==2 and any("not zero-filled" in x for x in q["alerts"])
    assert parse_csv(content.encode("utf-8-sig"))==parse_csv(content)
    missing=head+"2026-01-01,Email,0,,,0,0,0,0,,\n"
    z=performance("Example","INR",missing,50,"demo",start,end)
    for k in ("roas","ctr","cpl","marketing_cac","marketing_roi"): assert z["totals"][k] is None
    for bad in ("date,channel\n2026-01-01,Email\n",content+content.splitlines()[1]+"\n",
                content.replace(",6000,1000",",-1,1000"),content.replace("2026-01-01","2026-02-30"),
                content.replace("Paid search","=CMD()"),content.replace(",6000,6000\n",",7000,6000\n"),
                content.replace(",6000,6000\n",",6000,\n"),content.replace(",1000,50,",",1000,1500,"),
                content.replace(",60,30,6,",",60.5,30,6,"),content.replace(",6000,1000",",NaN,1000")):
        fail(parse_csv,bad)
    fail(performance,"Wrong Co","INR",content,50,"demo",start,end,True,p,True)
    fail(performance,"Example Co","INR",content,40,"demo",start,end,True,p,True)
    fail(performance,"Example Co","INR",content,50,"demo",start,end,False,p,True)
    fail(performance,"Example Co","INR",content,50,"demo","2026-02-01",end,True,p,True)
    future=(date.today()+timedelta(days=10)).isoformat()
    fail(performance,"Example Co","INR",head+future+",Email,1,0,0,1,0,0,0,0,0\n",50,"uploaded",future,future)
    print("Agent 8: strict CSV, duplicates/invalid inputs, missing versus zero, ratio aggregation, same-scope plan comparison: PASS")
    actions=budget_actions(p)
    rej=prioritize(actions,True,lambda prompt:'["invent new facts"]')
    assert "invalid" in rej["mode"] and rej["items"]==[v for k,v in actions]
    def model(prompt):
        assert "Example Co" not in prompt and "10000" not in prompt
        import json
        return json.dumps([k for k,v in reversed(actions)])
    assert prioritize(actions,True,model)["items"]==[v for k,v in reversed(actions)]
    print("Approved-choice AI ranking and deterministic fallback: PASS")
    for title,result,report,rr in [("Budget",p,build_budget_report(p,prioritize(actions)),p["allocations"]),("Performance",q,build_performance_report(q,prioritize(performance_actions(q))),q["channels"])]:
        pdf=generate_metrics_pdf(title,report,rr,"INR",True)
        assert pdf.startswith(b"%PDF") and len(pdf)>5000
        assert "not actual" in report.lower() or "fictional" in report.lower()
    print("Agents 7 and 8: text and chart PDF exports, explicit synthetic and forecast labels: PASS")

if __name__=="__main__":main()
