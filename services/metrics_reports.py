"""Human-readable calculation reports; no free-form model output."""
from decimal import Decimal
from services.marketing_metrics import PAID

def fmt(v,kind="number",currency="INR"):
    if v is None: return "N/A"
    if kind=="money": return f"{currency} {v:,.2f}"
    if kind=="pct2": return f"{v:,.2f}%"
    if kind=="pct": return f"{v:,.1f}%"
    if kind=="multiple": return f"{v:,.2f}x"
    if kind=="count": return f"{v:,.0f}"
    return f"{v:,.2f}"

def table(headers,rows):
    return "| "+" | ".join(headers)+" |\n| "+" | ".join(["---"]*len(headers))+" |\n"+"\n".join(
        "| "+" | ".join(str(x).replace("|","/").replace("\n"," ") for x in row)+" |" for row in rows)

def strategy_lines(p,recs):
    s=recs.get("strategy")
    if s is None:
        return ["**Recommendation method:** "+recs["mode"],*["- "+x for x in recs["items"]]]
    cur=p["currency"];f=lambda v,k="number":fmt(v,k,cur)
    out=["**Strategy context:** "+s["context"],"**Decision brief:** "+s["summary"],
         s["context_note"],
         "**Strategy method:** "+s["mode"],
         "## Channel decisions and tests",
         table(["Channel / evidence / interpretation","Proposed action","Owner / success measure"],
               [(ch+" — "+fact+". "+status,action,owner+"; "+kpi) for ch,fact,status,action,owner,kpi in s["channels"]]),
         "## Priority action register",
         table(["Issue / proposed next step","Owner / timing","Review signal"],
               [(issue+". "+action,owner+"; "+when,kpi) for issue,action,owner,when,kpi in s["actions"]])]
    if s["kind"]=="budget":
        out += ["## Scenario decision gates",
                table(["Case","Est. ROI","Proposed response","Owner"],s["scenarios"])]
        o=s["option"]
        if o:
            a,b=o["original"],o["alternative"]
            out += ["## Illustrative allocation sensitivity",
                    f"Test a {o['shift_pct']} percentage-point share shift from {o['donor']} to {o['receiver']}. "
                    f"Modeled spend released: {f(o['released'],'money')}; received: {f(o['received'],'money')}. "
                    "The total budget stays unchanged; cent rounding can affect individual allocations. Differences use unrounded numbers.",
                    table(["Measure","Current base","Alternative","Difference"],
                          [(label,f(a[k],kind),f(b[k],kind),f(b[k]-a[k],kind) if kind!="pct" else f"{b[k]-a[k]:+,.2f} pp") for label,k,kind in [
                           ("Spend","spend","money"),("Leads","leads","number"),("Customers","customers","number"),
                           ("Attributed revenue","revenue","money"),("Contribution after spend","net_contribution","money"),("Estimated marketing ROI","marketing_roi","pct")]]),
                    "This is a CPL-only sensitivity exercise, not an approved recommendation or forecast. It assumes identical conversion, margin, unit value and no capacity limits. Validate channel quality, sales-cycle lag, available inventory and commitments before any shift."]
        else:out += ["No meaningful two-channel CPL sensitivity option exists under the entered allocation."]
    return out

def build_budget_report(p,recs):
    cur=p["currency"]; f=lambda v,k="number":fmt(v,k,cur)
    base=next(s for s in p["scenarios"] if s["name"]=="Base")
    lines=[
        f"**Company:** {p['company']}  \n**Currency:** {cur} | **Period:** {p['start']} to {p['end']} ({p['duration']} days)",
        "**Status:** Illustrative planning assumptions and calculations, not actual company results, approved budget, or guaranteed forecast.",
        "## Executive budget summary",
        f"**Budget:** {f(p['budget'],'money')} | **Base projected leads:** {f(base['leads'])} | **Base projected acquired customers:** {f(base['customers'])}",
        f"**Projected attributed revenue:** {f(base['revenue'],'money')} | **Estimated marketing ROI:** {f(base['marketing_roi'],'pct')}",
        f"**Break-even customers:** {fmt(p['break_even_customers'],'count')} (whole customers needed to cover marketing spend at the assumed gross contribution per acquired customer).",
        "## Budget allocation and base scenario",
        table(["Channel","Share","Spend ("+cur+")","Assumed CPL ("+cur+")","Expected leads","Expected customers"],
              [(a["channel"],f(a["share_pct"],"pct"),f(a["spend"]),f(a["assumed_cpl"]),f(a["leads"]),f(a["customers"])) for a in base["channels"]]),
        "**Assumptions:** Base lead-to-customer rate "+f(p["lead_rate"],"pct")+", attributed revenue per acquired customer "+f(p["customer_revenue"],"money")+", gross margin "+f(p["gross_margin"],"pct")+". Channel shares total 100%; allocation is reconciled to the cent.",
        "## Scenario comparison",
    ]
    scenarios=p["scenarios"]
    metrics=[("CPL assumption multiplier","cpl_factor","multiple"),("Lead-to-customer rate","conversion","pct2"),
             ("Expected leads","leads","number"),("Expected acquired customers","customers","number"),
             ("Attributed revenue","revenue","money"),("Estimated gross profit","gross_profit","money"),
             ("Gross profit less marketing spend","net_contribution","money"),
             ("Cost per lead","cpl","money"),("Marketing-only CAC","marketing_cac","money"),
             ("Marketing ROI","marketing_roi","pct"),("Paid-only ROAS","roas","multiple")]
    lines += [table(["Measure",*[s["name"] for s in scenarios]],
                    [(label,*[f(s[k],kind) for s in scenarios]) for label,k,kind in metrics]),
              "Conservative: CPL ×1.25 and conversion ×0.8. Optimistic: CPL ×0.8 and conversion ×1.25 (conversion capped at 100%). These sensitivity multipliers are illustrative assumptions, not statistically estimated confidence intervals.",
              "## Decision and review actions",
              *strategy_lines(p,recs),
              "## Metric definitions and limitations",
              "- CPL = spend / leads. Marketing-only CAC = marketing spend / acquired customers; a fully loaded CAC also needs sales and other acquisition costs.",
              "- Marketing ROI = (attributed revenue × gross margin − marketing spend) / marketing spend × 100. It is estimated contribution, not accounting profit; overhead, sales costs, fees and taxes are not modelled.",
              "- ROAS = ad-attributed revenue / paid ad spend. Only explicitly paid-only channels (Paid search, Paid social, Display ads) are included; blended LinkedIn or other channels require separate attribution. Zero denominator = N/A.",
              "- Expected leads and customers may be fractional because they are modelling expectations; displayed rounded values may not add exactly. Break-even count is rounded upward.",
              "- Same-currency nominal amounts only; no FX, discounting, verified order value or historical conversion data. Validate inputs and assumptions before decisions."
             ]
    return "\n\n".join(lines)

def build_performance_report(p,recs):
    cur=p["currency"]; f=lambda v,k="number":fmt(v,k,cur); t=p["totals"]
    mode="SYNTHETIC DEMO DATA — fictional, not company performance" if p["source_mode"]=="demo" else "USER-UPLOADED DATA — calculated as supplied, not independently verified"
    lines=[
        f"**Company:** {p['company']}  \n**Currency:** {cur} | **Report period:** {p['start']} to {p['end']}",
        "**Data status:** "+mode+f". Included observations: {p['rows']} rows. Gross margin is an assumption: {f(p['gross_margin'],'pct')}.",
        "## Performance overview",
        table(["Metric","Calculated value"],[(label,f(t[k],kind)) for label,k,kind in [
            ("Marketing spend","spend","money"),("Leads","leads","count"),("Qualified leads","qualified_leads","count"),
            ("Attributed acquired customers","customers","count"),("Attributed revenue","revenue","money"),
            ("Cost per lead","cpl","money"),("Marketing-only CAC","marketing_cac","money"),
            ("Estimated marketing ROI","marketing_roi","pct"),("Paid ad ROAS","roas","multiple"),
            ("CTR (complete inputs only)","ctr","pct")]]),
        "## Channel performance",
        table(["Channel","Spend ("+cur+")","Leads","Qualified","Customers","Revenue ("+cur+")"],
              [(x["channel"],f(x["spend"]),f(x["leads"],"count"),f(x["qualified_leads"],"count"),f(x["customers"],"count"),f(x["revenue"])) for x in p["channels"]]),
        table(["Channel","CPL ("+cur+")","Marketing CAC ("+cur+")","Est. ROI","Ad ROAS"],
              [(x["channel"],f(x["cpl"]),f(x["marketing_cac"]),f(x["marketing_roi"],"pct"),f(x["roas"],"multiple")) for x in p["channels"]]),
        "**Period-attributed ratios:** Qualified leads / leads = "+f(t["qualified_to_lead_ratio"],"pct") +"; acquired customers / leads = "+f(t["customer_to_lead_ratio"],"pct")+". These are period ratios, not tracked cohort conversions; counts may include earlier-period activity.",
        "## Plan versus performance",
    ]
    if p["comparisons"]:
        rows=[]
        for x in p["comparisons"]:
            k=x["key"]; kind="money" if k in ("spend","revenue") else "number"
            if k=="marketing_roi": kind="pct"
            delta=(f"{x['delta']:+,.1f} percentage points" if x["delta"] is not None else "N/A") if k=="marketing_roi" else f(x["delta"],kind)
            rows.append((x["metric"],f(x["planned"],kind),f(x["observed"],kind),delta))
        lines += [table(["Measure","Agent 7 base plan","Reported / demo","Reported minus plan"],rows),
                  "Comparison enabled after user confirmation of reporting dates, company, currency, margin assumption and comparable scope. Lower spending does not automatically mean success; a forecast is not an approved target. Demo comparisons are simulated."]
    else: lines.append("No matched Agent 7 comparison requested. Use an explicitly comparable plan; unknown targets are not invented.")
    lines += ["## Data and performance checks",*["- "+x for x in p["alerts"]],
              "## Optimization recommendations",*strategy_lines(p,recs),
              "## Definitions and limitations",
              "- Metrics use summed numerators and denominators, not averages of per-channel percentages. Zero denominators are N/A.",
              "- Marketing-only CAC excludes non-marketing acquisition expenses. Marketing ROI uses assumed gross margin and attributed revenue; it is not audited company profit.",
              "- Paid ad ROAS requires both ad spend and ad-attributed revenue across all included observations. CTR requires clicks and impressions. An unknown field is not treated as zero.",
              "- Source rows must be deduplicated and consistently attributed across channels, with no double-counted revenue/customers. Totals are only as accurate as supplied data. No automatic currency conversion."]
    return "\n\n".join(lines)
