"""Approved recommendation choices. Optional AI may only reorder the choices."""
import json

def budget_actions(plan):
    b=next(s for s in plan["scenarios"] if s["name"]=="Base")
    out=[("validate_cpl","Validate assumed CPL using a small approved test; do not commit the full budget on projections."),
         ("quality","Measure qualified opportunities and acquisition lag, not just low-cost leads."),
         ("scenario","Review conservative, base and optimistic cases with sales and finance before approving allocation.")]
    if b["marketing_roi"] is not None and b["marketing_roi"]<0:
        out.insert(0,("negative_projection","Base case estimated gross-profit-based marketing ROI is negative. Recheck margin, revenue attribution and conversion assumptions before approving the plan."))
    if plan["break_even_customers"] is None:
        out.insert(0,("no_break_even","A positive per-customer gross contribution is required to calculate a finite break-even count."))
    if b["roas"] is None:
        out.append(("no_paid","No paid-only ad spend in this plan: ROAS is not applicable. For blended channels, separate paid costs and ad-attributed revenue first."))
    return out

def performance_actions(result):
    out=[("quality","Check whether marketing leads meet qualification criteria and whether accepted leads have a sales owner."),
         ("attribution","Reconcile campaign spend, attributed revenue and conversion lag with CRM and finance before major changes."),
         ("experiment","Test one meaningful targeting or messaging change at a time with comparable cohorts; avoid reacting to small samples.")]
    if any(x["spend"]>0 and x["leads"]==0 for x in result["channels"]):
        out.insert(0,("zero_leads","Investigate spend with no recorded leads; verify tracking and campaign purpose before changing allocation."))
    if any(x["spend"]>0 and x["customers"]==0 for x in result["channels"]):
        out.append(("sales_lag","Review channels with spending but no recorded customers for sales-cycle lag, tracking gaps and lead quality."))
    if result["totals"]["ad_spend"] is None:
        out.append(("roas_missing","Collect complete ad-spend and ad-attributed-revenue values before calculating aggregate ROAS."))
    if result["totals"]["marketing_roi"] is not None and result["totals"]["marketing_roi"]<0:
        out.insert(0,("negative_actual","Review negative estimated gross-profit-based marketing ROI with finance; the result uses an assumed margin, not audited profit."))
    return out

def prioritize(actions,use_ai=False,model=None):
    if not use_ai:
        return dict(mode="Deterministic recommendations (no AI call)",items=[v for k,v in actions])
    try:
        if model is None:
            from services.ai_service import generate_response as model
        # No company, uploaded rows, spend, or raw KPI values are transmitted.
        ids=[k for k,v in actions]
        prompt=("Prioritize these preapproved marketing review categories. Return only a JSON array of every ID exactly once, with no explanation. IDs: "
                +json.dumps(ids))
        raw=model(prompt)
        if not isinstance(raw,str) or len(raw)>1500: raise ValueError("Invalid model result")
        order=json.loads(raw)
        if not isinstance(order,list) or len(order)!=len(ids) or not all(isinstance(x,str) for x in order) or set(order)!=set(ids):
            raise ValueError("Unexpected or duplicate IDs")
        lookup=dict(actions)
        return dict(mode="AI prioritized preapproved recommendations; no numerical or factual text from AI accepted",
                    items=[lookup[x] for x in order])
    except Exception:
        return dict(mode="AI ranking unavailable or invalid; deterministic recommendations retained",
                    items=[v for k,v in actions])
