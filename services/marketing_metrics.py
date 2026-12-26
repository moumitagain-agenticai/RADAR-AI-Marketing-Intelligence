"""Deterministic marketing maths. No model, network, or file persistence."""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, ROUND_CEILING
from collections import defaultdict
import csv
import io
import re

CHANNELS = ("LinkedIn", "Email", "Website", "Direct sales", "Events",
            "Partner outreach", "Webinar", "Paid search", "Paid social", "Display ads", "Other")
PAID = {"Paid search", "Paid social", "Display ads"}
CURRENCIES = ("INR","USD","EUR","GBP","AED")
FIELDS = ("date","channel","spend","impressions","clicks","leads","qualified_leads",
          "customers","revenue","ad_spend","ad_revenue")
MAX_MONEY=Decimal("100000000000")
MAX_COUNT=Decimal("100000000000")
MAX_ROWS=20000
ZERO=Decimal(0)
D=Decimal

def number(v,label,maximum=MAX_MONEY,integer=False,places=None):
    if isinstance(v,bool) or v is None or str(v).strip()=="":
        raise ValueError(f"{label}: enter a non-negative number.")
    try:
        n=D(str(v).strip())
    except (InvalidOperation, ValueError):
        raise ValueError(f"{label}: enter a valid number.") from None
    if not n.is_finite() or n<0 or n>maximum:
        raise ValueError(f"{label}: value must be between 0 and {maximum:,}.")
    if integer and n!=n.to_integral_value():
        raise ValueError(f"{label}: must be a whole number.")
    if places is not None and n!=n.quantize(D(10)**-places):
        raise ValueError(f"{label}: at most {places} decimal places.")
    return n

def money(v,label):
    return number(v,label,places=2)

def ratio(a,b,scale=1):
    return a/b*D(scale) if b else None

def iso(v,label):
    if not isinstance(v,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",v):
        raise ValueError(f"{label}: use YYYY-MM-DD.")
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise ValueError(f"{label}: invalid calendar date.") from None

def brief(company,currency,start,duration):
    company=str(company).strip()
    if not company or len(company)>100 or not re.fullmatch(r"[\w .,&'()/+-]+",company):
        raise ValueError("Company name must contain 1–100 readable characters.")
    if currency not in CURRENCIES:
        raise ValueError("Select a supported currency. No automatic FX conversion.")
    d=iso(start,"Start date")
    days=int(number(duration,"Duration",maximum=D(366),integer=True))
    if days not in (30,60,90):
        raise ValueError("Duration must be 30, 60 or 90 days.")
    try:
        end=d+timedelta(days=days-1)
    except OverflowError:
        raise ValueError("Start date is too late for this duration.") from None
    return dict(company=company,currency=currency,start=d.isoformat(),end=end.isoformat(),duration=days)

def default_plan_rows():
    weights=(15,10,10,20,20,15,10,0,0,0,0)
    cpls=(3500,2500,4000,6000,10000,5000,4000,5000,4500,5500,5000)
    return [dict(channel=c,share_pct=w,cpl=p) for c,w,p in zip(CHANNELS,weights,cpls)]

def plan_budget(company,currency,start,duration,budget,rows,lead_to_customer_pct,
                customer_revenue,gross_margin_pct):
    b=brief(company,currency,start,duration)
    budget=money(budget,"Marketing budget")
    if budget<=0: raise ValueError("Marketing budget must be greater than zero.")
    rate=number(lead_to_customer_pct,"Lead-to-customer rate",D(100))/100
    value=money(customer_revenue,"Revenue per acquired customer")
    margin=number(gross_margin_pct,"Gross margin",D(100))/100
    if not rows or len(rows)>len(CHANNELS):
        raise ValueError("Choose at least one supported channel.")
    parsed=[]
    seen=set()
    for row in rows:
        c=row.get("channel")
        if c not in CHANNELS or c in seen:
            raise ValueError("Each channel must be supported and appear only once.")
        seen.add(c)
        w=number(row.get("share_pct"),f"{c} allocation %",D(100),places=2)
        p=money(row.get("cpl"),f"{c} projected CPL")
        if w and not p:
            raise ValueError(f"{c}: projected CPL must be positive for any allocated spend.")
        parsed.append((c,w,p))
    if sum(w for c,w,p in parsed)!=100:
        raise ValueError("Channel allocation percentages must total exactly 100%.")
    # Allocate to the cent with largest-remainder apportionment.
    cents=int(budget*100)
    raw=[D(cents)*w/100 for c,w,p in parsed]
    units=[int(v.to_integral_value(rounding=ROUND_FLOOR)) for v in raw]
    for i in sorted(range(len(raw)),key=lambda k:(raw[k]-units[k],-k),reverse=True)[:cents-sum(units)]:
        units[i]+=1
    allocations=[dict(channel=c,share_pct=w,spend=D(n)/100,assumed_cpl=p,paid=c in PAID)
                 for (c,w,p),n in zip(parsed,units) if w]
    scenarios=[]
    for name,cpl_factor,rate_factor in (("Conservative",D("1.25"),D(".8")),
                                      ("Base",D(1),D(1)),
                                      ("Optimistic",D(".8"),D("1.25"))):
        conversion=min(D(1),rate*rate_factor)
        items=[]
        for a in allocations:
            l=a["spend"]/(a["assumed_cpl"]*cpl_factor)
            ac=l*conversion
            rev=ac*value
            items.append(dict(**a,leads=l,customers=ac,revenue=rev,
                              scenario_cpl=a["assumed_cpl"]*cpl_factor))
        leads=sum((a["leads"] for a in items),ZERO)
        customers=sum((a["customers"] for a in items),ZERO)
        revenue=sum((a["revenue"] for a in items),ZERO)
        ad_spend=sum((a["spend"] for a in items if a["paid"]),ZERO)
        ad_revenue=sum((a["revenue"] for a in items if a["paid"]),ZERO)
        gp=revenue*margin
        scenarios.append(dict(name=name,cpl_factor=cpl_factor,conversion=conversion*100,
                              spend=budget,leads=leads,customers=customers,revenue=revenue,
                              gross_profit=gp,net_contribution=gp-budget,
                              cpl=ratio(budget,leads),marketing_cac=ratio(budget,customers),
                              marketing_roi=ratio(gp-budget,budget,100),
                              roas=ratio(ad_revenue,ad_spend),ad_spend=ad_spend,
                              ad_revenue=ad_revenue,channels=items))
    contribution=value*margin
    break_even=int((budget/contribution).to_integral_value(rounding=ROUND_CEILING)) if contribution else None
    return dict(**b,mode="Illustrative planning assumptions — not actual results",
                budget=budget,lead_rate=rate*100,customer_revenue=value,
                gross_margin=margin*100,break_even_customers=break_even,scenarios=scenarios,
                allocations=allocations)

def sample_csv(start=None,days=90):
    """Fictional, deliberately sparse observation dates; not actual CynLr data."""
    s=iso(start,"Start date") if start else date.today()
    buf=io.StringIO(newline="")
    wr=csv.writer(buf);wr.writerow(FIELDS)
    sample=[("LinkedIn",12000,10000,240,20,8,1,125000,0,0),
            ("Email",8000,2400,120,12,6,1,110000,0,0),
            ("Website",14000,5000,300,24,9,1,115000,0,0),
            ("Direct sales",22000,0,0,15,9,1,140000,0,0),
            ("Events",26000,0,0,18,10,1,150000,0,0),
            ("Partner outreach",15000,0,0,10,5,0,0,0,0),
            ("Webinar",9000,0,0,14,7,0,0,0,0),
            ("Paid search",17000,15000,450,18,7,1,120000,17000,120000)]
    # Spread channel activity over the declared demo period; all rows fictional.
    for i,record in enumerate(sample):
        d=s+timedelta(days=((days-1)*i)//(len(sample)-1))
        wr.writerow([d.isoformat(),*record])
    return buf.getvalue()

def parse_csv(content):
    if isinstance(content,bytes):
        if len(content)>4_000_000: raise ValueError("CSV must be under 4 MB.")
        try: content=content.decode("utf-8-sig")
        except UnicodeDecodeError: raise ValueError("Save the CSV as UTF-8.") from None
    if not isinstance(content,str) or len(content)>4_000_000:
        raise ValueError("CSV must be under 4 MB.")
    try:
        reader=csv.DictReader(io.StringIO(content,newline=""),strict=True)
        if reader.fieldnames is None or tuple(reader.fieldnames)!=FIELDS:
            raise ValueError("CSV headings must match the supplied template exactly.")
        out=[]; keys=set()
        for i,r in enumerate(reader,2):
            if len(out)>=MAX_ROWS: raise ValueError(f"Maximum {MAX_ROWS:,} rows.")
            if None in r or any(v is None for v in r.values()):
                raise ValueError(f"Row {i}: wrong number of columns.")
            day=iso(r["date"],f"Row {i} date")
            c=r["channel"].strip()
            if c not in CHANNELS:
                raise ValueError(f"Row {i}: use a supported channel from the template.")
            if (day,c) in keys: raise ValueError(f"Row {i}: duplicate date/channel. Aggregate first.")
            keys.add((day,c))
            row=dict(date=day.isoformat(),channel=c)
            for k in ("spend","revenue"):
                row[k]=money(r[k],f"Row {i} {k}")
            for k in ("leads","qualified_leads","customers"):
                row[k]=number(r[k],f"Row {i} {k}",MAX_COUNT,integer=True)
            # Rows are period-attributed volume, not a matched conversion cohort.
            # Historical purchases can exceed current-period leads; do not impose a false funnel.
            for k in ("impressions","clicks"):
                row[k]=None if not r[k].strip() else number(r[k],f"Row {i} {k}",MAX_COUNT,integer=True)
            if row["impressions"] is not None and row["clicks"] is not None and row["clicks"]>row["impressions"]:
                raise ValueError(f"Row {i}: clicks exceed impressions; check tracking units.")
            for k in ("ad_spend","ad_revenue"):
                row[k]=None if not r[k].strip() else money(r[k],f"Row {i} {k}")
            if (row["ad_spend"] is None)!=(row["ad_revenue"] is None):
                raise ValueError(f"Row {i}: enter both ad fields or leave both blank.")
            if row["ad_spend"] is not None and row["ad_spend"]>row["spend"]:
                raise ValueError(f"Row {i}: ad spend exceeds total spend.")
            if row["ad_revenue"] is not None and row["ad_revenue"]>row["revenue"]:
                raise ValueError(f"Row {i}: ad revenue exceeds total attributed revenue.")
            out.append(row)
    except csv.Error as e:
        raise ValueError(f"Malformed CSV: {e}") from None
    if not out: raise ValueError("CSV contains no data rows.")
    return sorted(out,key=lambda r:(r["date"],r["channel"]))

def total_metrics(rows,margin):
    result={}
    for k in ("spend","leads","qualified_leads","customers","revenue"):
        result[k]=sum((r[k] for r in rows),ZERO)
    for k in ("impressions","clicks","ad_spend","ad_revenue"):
        result[k]=sum((r[k] for r in rows),ZERO) if all(r[k] is not None for r in rows) else None
    s,l,q,c,r=(result[k] for k in ("spend","leads","qualified_leads","customers","revenue"))
    gp=r*margin
    result.update(gross_profit=gp,net_contribution=gp-s,cpl=ratio(s,l),
                  marketing_cac=ratio(s,c),marketing_roi=ratio(gp-s,s,100),
                  qualified_to_lead_ratio=ratio(q,l,100),customer_to_lead_ratio=ratio(c,l,100),
                  ctr=ratio(result["clicks"],result["impressions"],100) if result["clicks"] is not None and result["impressions"] is not None else None,
                  roas=ratio(result["ad_revenue"],result["ad_spend"]) if result["ad_revenue"] is not None and result["ad_spend"] is not None else None)
    return result

def performance(company,currency,content,gross_margin_pct,source_mode,start,end,complete_scope=False,
                plan=None,compare=False):
    company=str(company).strip()
    if not company or len(company)>100 or not re.fullmatch(r"[\w .,&'()/+-]+",company):
        raise ValueError("Enter a readable company name (1–100 characters).")
    if currency not in CURRENCIES: raise ValueError("Choose a supported currency.")
    a,b=iso(start,"Start date"),iso(end,"End date")
    if b<a or (b-a).days>365: raise ValueError("Use a reporting period of 1–366 calendar days.")
    if source_mode not in ("demo","uploaded"):
        raise ValueError("Choose demonstration or uploaded data.")
    if source_mode=="uploaded" and b>date.today():
        raise ValueError("Uploaded historical report end date cannot be in the future.")
    margin=number(gross_margin_pct,"Gross margin",D(100))/100
    all_rows=parse_csv(content)
    rows=[r for r in all_rows if a.isoformat()<=r["date"]<=b.isoformat()]
    if not rows: raise ValueError("No CSV rows fall inside the selected period.")
    if source_mode=="uploaded" and any(r["date"]>date.today().isoformat() for r in all_rows):
        raise ValueError("Uploaded CSV contains future-dated observations.")
    by_channel=defaultdict(list); by_date=defaultdict(list)
    for r in rows:
        by_channel[r["channel"]].append(r);by_date[r["date"]].append(r)
    t=total_metrics(rows,margin)
    channels=[dict(channel=c,**total_metrics(rr,margin)) for c,rr in by_channel.items()]
    trends=[dict(date=d,**total_metrics(rr,margin)) for d,rr in sorted(by_date.items())]
    alerts=[]
    if len(rows)!=len(all_rows): alerts.append(f"{len(all_rows)-len(rows)} rows fall outside the reporting window and were excluded.")
    if len(by_date)<(b-a).days+1:
        alerts.append("Some dates have no CSV rows. Missing dates are not zero-filled; confirm completeness before comparing against a plan.")
    if t["ad_spend"] is None: alerts.append("Ad spend/revenue missing in some rows: aggregate ROAS is unavailable.")
    if t["impressions"] is None or t["clicks"] is None: alerts.append("Impressions/clicks incomplete: aggregate CTR is unavailable.")
    alerts.append("Period-attributed counts are not tracked lead cohorts; ratios are not verified conversion probabilities.")
    for x in channels:
        c=x["channel"]
        if x["spend"]>0 and x["leads"]==0:
            alerts.append(f"{c}: spend with zero recorded leads; check tracking, audience and campaign objective.")
        elif x["spend"]>0 and x["customers"]==0:
            alerts.append(f"{c}: spend with no recorded customers; review sales-cycle lag and qualification before changing spend.")
        if x["qualified_leads"]>x["leads"] or x["customers"]>x["qualified_leads"]:
            alerts.append(f"{c}: downstream counts exceed earlier-stage counts; review prior-period attribution.")
    if t["marketing_roi"] is not None and t["marketing_roi"]<0: alerts.append("Estimated gross-profit-based marketing ROI is negative; validate revenue attribution and margin before acting.")
    comparisons=[]
    if compare:
        if not isinstance(plan,dict): raise ValueError("Generate an Agent 7 plan in this session first.")
        if not complete_scope: raise ValueError("Confirm reporting-window and attribution comparability before comparing.")
        if (company.casefold(),currency,start,end)!=(plan["company"].casefold(),plan["currency"],plan["start"],plan["end"]):
            raise ValueError("Plan and performance must match company, currency and exact reporting dates.")
        if margin*100!=plan["gross_margin"]:
            raise ValueError("Use the same gross-margin assumption as Agent 7 when comparing.")
        base=next(x for x in plan["scenarios"] if x["name"]=="Base")
        planned_channels={x["channel"] for x in base["channels"]}
        extra={x["channel"] for x in channels}-planned_channels
        if extra:
            alerts.append("Observed channels outside the plan: "+", ".join(sorted(extra))+". Aggregate variance includes them; confirm scope.")
        for k,label in (("spend","Marketing spend"),("leads","Leads"),("customers","Customers"),
                        ("revenue","Attributed revenue"),("marketing_roi","Est. marketing ROI (%)")):
            comparisons.append(dict(metric=label,key=k,planned=base[k],observed=t[k],
                               delta=t[k]-base[k] if t[k] is not None and base[k] is not None else None))
    return dict(company=company,currency=currency,start=start,end=end,source_mode=source_mode,
                gross_margin=margin*100,rows=len(rows),totals=t,channels=channels,trends=trends,
                alerts=alerts,comparisons=comparisons,complete_scope=bool(complete_scope))
