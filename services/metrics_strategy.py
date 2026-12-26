"""Data-linked marketing decision support. Python owns all facts and maths.
Optional AI selects a bounded focus from vetted, conditional action alternatives.
No raw rows, company, dates, or numerical KPI values leave this module.
"""
from decimal import Decimal as D
from services.marketing_metrics import plan_budget
import json

CONTEXTS=("B2B complex sale","B2B transactional","B2C / ecommerce","General / unknown")
# Channel tactics are proposals, not verified company practices.
TACTICS={
"LinkedIn":("Reach decision-makers with role-specific content","Test technical/problem-led posts against a matched audience","Qualified conversations and accepted leads"),
"Email":("Nurture approved contacts with segmented messages","Test tailored problem-led outreach and opt-in follow-up","Positive replies and accepted leads"),
"Website":("Convert existing intent through clear landing pages","Test a focused landing page and demo/request CTA","Qualified enquiries and landing-page conversion"),
"Direct sales":("Coordinate qualified opportunities with sales","Use agreed qualification and discovery questions; log next steps","Accepted opportunities and stage progression"),
"Events":("Build high-intent conversations and follow-up","Pre-book relevant meetings; log demos and follow-ups","Qualified meetings and opportunity progression"),
"Partner outreach":("Test partner fit and referral capacity","Qualify partners and agree referral criteria before spending more","Qualified referrals and accepted opportunities"),
"Webinar":("Educate and nurture relevant audiences","Test a problem-led session with tracked follow-up","Qualified attendees and accepted follow-ups"),
"Paid search":("Capture relevant search intent","Review queries and landing pages; test narrow intent groups","Ad-attributed qualified leads and revenue"),
"Paid social":("Test paid audience/creative fit","Run a controlled audience and message test","Ad-attributed qualified leads and revenue"),
"Display ads":("Test awareness or remarketing fit","Separate reach tests from conversion measurement","Ad-attributed outcomes and relevant reach"),
"Other":("Define objective and attribution","Document channel scope before testing spend","Approved objective and attributable outcome")
}
def _tactic(ch,context):
    role,action,kpi=TACTICS[ch]
    if context=="B2C / ecommerce":
        custom={
          "LinkedIn":("Validate audience fit before allocating","Test a relevant audience creative; compare verified conversion events","Cost per verified conversion and contribution"),
          "Direct sales":("Clarify assisted purchase role","Test product enquiry and purchase follow-up","Verified orders and contribution"),
          "Partner outreach":("Test referral or distribution fit","Agree attribution and track referred orders","Verified referred orders and contribution"),
          "Events":("Build customer interest","Test trackable event offers and follow-up","Verified event-attributed purchase outcomes"),
          "Email":("Nurture opt-in audiences","Test segment-specific product benefits and purchase CTA","Verified orders and incremental contribution"),
        }
        return custom.get(ch,(role,action,"Verified conversions and unit contribution"))
    if context=="B2B transactional":
        return role,action,"Accepted enquiries, quotes and attributed orders"
    if context=="General / unknown":
        return role,action,"Approved outcome definition and attributable result"
    return role,action,kpi

def base(p): return next(s for s in p["scenarios"] if s["name"]=="Base")
def _m(n,c):return "N/A" if n is None else f"{c} {n:,.2f}"
def _p(n):return "N/A" if n is None else f"{n:,.2f}%"
def _n(n):return "N/A" if n is None else f"{n:,.2f}"
def _owner(channel):
    if channel=="Direct sales":return "Sales lead"
    if channel=="Partner outreach":return "Partner lead"
    if channel=="Events":return "Events + sales"
    if channel in ("Paid search","Paid social","Display ads","Website"):return "Digital lead"
    return "Marketing lead"

def allocation_option(plan):
    """A small, hypothetical CPL sensitivity exercise; never modifies the baseline."""
    a=[x for x in plan["allocations"] if x["spend"]>0]
    if len(a)<2:return None
    low=min(a,key=lambda x:(x["assumed_cpl"],x["channel"]))
    high=max(a,key=lambda x:(x["assumed_cpl"],x["channel"]))
    if low["assumed_cpl"]==high["assumed_cpl"]:return None
    # Limit to 5 percentage points and at most half the donor allocation.
    shift=min(D(5),(high["share_pct"]/2).quantize(D(".01"),rounding="ROUND_DOWN"))
    if shift<=0:return None
    rows=[dict(channel=x["channel"],share_pct=x["share_pct"]+(shift if x==low else -shift if x==high else D(0)),cpl=x["assumed_cpl"]) for x in plan["allocations"]]
    alt=plan_budget(plan["company"],plan["currency"],plan["start"],plan["duration"],plan["budget"],rows,plan["lead_rate"],plan["customer_revenue"],plan["gross_margin"])
    prior,after=base(plan),base(alt)
    donor=next(x for x in alt["allocations"] if x["channel"]==high["channel"])
    receiver=next(x for x in alt["allocations"] if x["channel"]==low["channel"])
    return dict(donor=high["channel"],receiver=low["channel"],shift_pct=shift,
                released=high["spend"]-donor["spend"],received=receiver["spend"]-low["spend"],
                original=prior,alternative=after,allocations=alt["allocations"])

def budget_strategy(plan,context):
    b=base(plan);c=plan["currency"]; rows=[]
    low=min(b["channels"],key=lambda x:x["assumed_cpl"])["channel"]
    high=max(b["channels"],key=lambda x:x["assumed_cpl"])["channel"]
    for x in b["channels"]:
        ch=x["channel"]; role,tactic,kpi=_tactic(ch,context)
        status="Validate channel economics"
        if ch==low:status="Lowest assumed CPL; test lead quality"
        if ch==high and high!=low:status="Highest assumed CPL; justify with downstream value"
        if x["spend"]==0:status="No allocated spend at currency precision"
        rows.append((ch,f"{_m(x['spend'],c)}; projected leads {_n(x['leads'])}",status,role+". "+tactic+".",_owner(ch),kpi))
    option=allocation_option(plan)
    scenario_rows=[]
    for s in plan["scenarios"]:
        if s["marketing_roi"] is None or s["marketing_roi"]<=0:
            action="Hold expansion; recheck conversion, margin and CPL assumptions before approval"
        elif s["name"]=="Optimistic":
            action="Do not assume upside; expand in approved stages only after repeatable outcomes"
        else:action="Run a measured pilot, monitor cost and qualification; review before next tranche"
        scenario_rows.append((s["name"],_p(s["marketing_roi"]),action,"Marketing + finance"))
    hypotheses=[
        ("baseline","Unverified CPL and conversion assumptions","Pilot a small approved test and document source, lead definition and acquisition lag","Marketing ops + sales","First review within 2 weeks","Observed CPL and qualified-lead rate",
         "audit","Audit historical campaign/CRM definitions and costs before releasing spend"),
        ("quality","Shared conversion assumption across channels","Track quality and opportunity progression, not just low CPL","Sales + marketing","Weekly review","Accepted leads and opportunity stages",
         "cohort","Compare matched lead cohorts by channel and review discrepancies"),
        ("margin","Contribution depends on assumed unit revenue and margin","Review sensitivity and reconcile revenue definitions with finance","Finance + sales","Before budget approval","Approved unit margin and break-even",
         "gate","Set documented budget-release gates using finance-approved assumptions")
    ]
    if b["marketing_roi"]<0 or plan["break_even_customers"] is None:
        hypotheses.insert(0,("negative","Base case does not cover modeled marketing spend","Hold scale-up until finance validates margin, unit value and acquisition assumptions","Finance + marketing","Before budget release","Validated contribution and break-even","redesign","Rework assumptions and the test scope before any additional budget commitment"))
    if option:
        hypotheses.append(("allocation","CPL-only shift is a modeled sensitivity, not a recommendation","Compare existing mix and alternative in a small controlled test","Marketing + finance","After initial tracking review","Incremental qualified opportunities and contribution",
                           "capacity","Check channel capacity, audience saturation and event commitments before reallocating"))
    summary=(f"Under the entered assumptions, the base case estimates {_p(b['marketing_roi'])} contribution ROI. "
             f"Break-even is {plan['break_even_customers'] if plan['break_even_customers'] is not None else 'not finite under the inputs'} acquired customers. "
             "All channels use the same conversion and unit value, so modeled CPL differences drive lead-volume differences; they do not establish superior lead quality.")
    return dict(kind="budget",context=context,summary=summary,channels=rows,option=option,scenarios=scenario_rows,issues=hypotheses,
                signals=["forecast_only","negative_base" if b["marketing_roi"]<0 else "nonnegative_base","allocation_option" if option else "no_allocation_option"])

def performance_strategy(p,context):
    t=p["totals"];c=p["currency"];rows=[]
    for x in p["channels"]:
        ch=x["channel"];role,tactic,kpi=_tactic(ch,context)
        # All causal explanations remain hypotheses to investigate.
        if x["spend"]>0 and x["leads"]==0:
            status="Tracking/objective check";action="Check tagging and whether lead capture is the channel objective"
        elif x["spend"]>0 and x["customers"]==0:
            status="No recorded acquisition";action="Test follow-up, attribution lag and qualification; do not infer failure from zero acquisitions"
        elif x["marketing_roi"] is not None and x["marketing_roi"]<0:
            status="Negative estimated contribution";action="Reconcile attributed revenue and cost before a limited test"
        elif x["customers"]>0:
            status="Outcome observed; not proof of repeatability";action=tactic+"; compare matched cohorts before expanding"
        else:
            status="Insufficient spend/outcomes";action="Clarify campaign scope and tracking before evaluating"
        fact=f"CPL {_m(x['cpl'],c)}; ROI {_p(x['marketing_roi'])}; {int(x['customers'])} acquired"
        rows.append((ch,fact,status,action+".",_owner(ch),kpi))
    comp={x["key"]:x for x in p["comparisons"]}
    scope_issue=any("outside the plan" in a or "not zero-filled" in a for a in p["alerts"])
    zero=[x["channel"] for x in p["channels"] if x["spend"]>0 and x["customers"]==0]
    summary=f"The supplied data records {_m(t['spend'],c)} spend and {_m(t['revenue'],c)} attributed revenue. Estimated contribution ROI: {_p(t['marketing_roi'])}. "
    if comp:
        delta=comp["revenue"]["delta"];roi=comp["marketing_roi"]["delta"]
        if delta is not None and roi is not None and delta<0 and roi>0:summary+=f"Attributed revenue is {_m(-delta,c)} below the plan while estimated ROI is {roi:.2f} percentage points higher; efficiency alone does not demonstrate commercial success. "
        
        elif delta is not None:summary+="Compare revenue variance and contribution ROI separately; a spending variance is not proof of success. "
        if scope_issue:summary+="Coverage/scope warnings make the aggregate comparison conditional; reconcile before deciding. "
    eligible=[x for x in p["channels"] if x["spend"]>0 and x["marketing_roi"] is not None]
    if eligible:
        top=max(eligible,key=lambda x:x["marketing_roi"])
        summary+=f"{top['channel']} has the highest observed estimated ROI ({_p(top['marketing_roi'])}), from {int(top['customers'])} recorded acquisitions; validate repeatability before expanding. "
    if zero:
        spend=sum(x["spend"] for x in p["channels"] if x["channel"] in zero)
        summary+=f"{_m(spend,c)} of spend is in channels with no recorded acquisitions; investigate tracking and lag, not assume wasted spend. "
    summary+="Period-attributed records are not matched acquisition cohorts."
    hypotheses=[
        ("attribution","Revenue, spend and period attribution need reconciliation","Reconcile marketing and CRM/finance records, including acquisition lag","Marketing ops + finance","First review within 1 week","Deduplicated spend and attributed revenue","quality_audit","Audit qualification, source tagging and customer matching before interpreting ROI"),
        ("quality","Lead counts alone do not establish commercial value","Review accepted leads, opportunity stage and follow-up ownership","Sales + marketing","Weekly","Accepted leads and opportunity progression","cohort","Compare outcomes for equivalent lead cohorts; check sales-cycle time"),
        ("test","Observed outcomes may not repeat","Run a controlled audience or message test using comparable cohorts","Channel owner","After data reconciliation","Incremental qualified outcomes and contribution","tracking","Validate channel attribution and baseline before launching a test")
    ]
    if zero:
        hypotheses.insert(0,("zero","Spend without recorded acquired customers: "+", ".join(zero),"Investigate follow-up, delayed conversion and tracking before changing allocation","Channel owners + sales","First review within 1 week","Accepted leads, open opportunities and lag","nurture","Review nurture and handoff workflow; separate open opportunities from closed outcomes"))
    if comp:
        hypotheses.insert(0,("variance","Observed versus planned inputs are conditional on scope and coverage","Confirm unplanned channels, complete reporting dates and compare actual attributed revenue with plan","Marketing + finance","Before budget review","Reconciled scope and revenue variance","reconcile","Reconcile missing dates and channel scope, then evaluate commercial gap and capacity"))
    if t["marketing_roi"] is not None and t["marketing_roi"]<0:
        hypotheses.insert(0,("negative","Estimated contribution is below marketing spend","Reconcile margin and revenue attribution before approving increased spend","Finance + marketing","Before budget review","Reconciled contribution and attribution","review_cost","Review verified cost and margin records and propose a smaller controlled test"))
    if t["ad_spend"] is None or t["impressions"] is None or t["clicks"] is None:
        hypotheses.insert(0,("missing","Ad or engagement metrics incomplete","Collect missing attribution and engagement fields; retain N/A until known","Marketing ops","Before KPI publication","Complete numerator and denominator fields","audit_missing","Audit field mappings and missing-value flags before reporting"))
    return dict(kind="performance",context=context,summary=summary,channels=rows,issues=hypotheses,
                signals=["recorded_data","scope_warning" if scope_issue else "no_detected_scope_warning","no_acquisition_channels" if zero else "no_detected_zero_acquisition_spend","negative_roi" if t["marketing_roi"] is not None and t["marketing_roi"]<0 else "nonnegative_or_unknown_roi","revenue_below_plan" if comp and comp["revenue"]["delta"] is not None and comp["revenue"]["delta"]<0 else "no_detected_revenue_gap"])

def _context_metric(context):
    if context=="B2B complex sale":return "For complex B2B sales, track technical/qualification conversations, accepted opportunities and stage progression; do not claim pilot conversion without CRM evidence."
    if context=="B2B transactional":return "For transactional B2B, track accepted enquiries, quote progression and approved order attribution."
    if context=="B2C / ecommerce":return "For B2C/ecommerce, track verified conversion events, order attribution and unit contribution."
    return "Define commercial conversion and accepted-lead criteria with your team before comparing channels."

def _unique_strategy_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def strategic_review(result,context,use_ai=False,model=None):
    if context not in CONTEXTS: raise ValueError("Choose a supported strategy context.")
    s=budget_strategy(result,context) if "scenarios" in result else performance_strategy(result,context)
    # Every action comes from the fixed catalogue; the model selects only validated IDs.
    issues=s["issues"]; ids=[x[0] for x in issues]
    choices={i:"default" for i in ids};order=ids
    mode="Data-linked strategy rules; no AI call"
    if use_ai:
        stage="model call"
        try:
            if model is None:
                from services.ai_service import generate_response as model
            allowed={i:["default",x[6]] for i,x in zip(ids,issues)}
            # Qualitative signals are natural-language context, NEVER response IDs.
            # No company names, dates, amounts or raw rows leave this feature.
            payload={"allowed_issue_ids":ids,"options":allowed,
                     "valid_response_example":{"order":ids,"choices":{i:"default" for i in ids}},
                     "marketing_context":context,
                     "qualitative_background":"; ".join(signal.replace("_"," ") for signal in s["signals"])}
            prompt=("You are a constrained marketing action selector. Return ONLY the JSON response object. "
                    "Use exactly two top-level keys: order and choices. "
                    "Copy the IDs ONLY from allowed_issue_ids. order must contain each allowed_issue_id exactly once, in priority order. "
                    "choices must have those SAME exact IDs as keys; each value must be one of the two strings in options for that specific ID. "
                    "qualitative_background and marketing_context are background only; NEVER turn them into IDs or keys. "
                    "valid_response_example is a fully valid template: you may reorder its order list or change a choice to its listed alternative, but never rename the IDs. "
                    "If uncertain, use the example unchanged. Do not return explanations or invent choices. Input follows: "
                    +json.dumps(payload))
            raw=model(prompt)
            stage="invalid response type or size"
            if not isinstance(raw,str) or len(raw)>3000:raise ValueError("Invalid response")
            stage="invalid JSON syntax or duplicate keys"
            obj=json.loads(raw,object_pairs_hook=_unique_strategy_keys)
            stage="invalid top-level schema"
            if not isinstance(obj,dict) or set(obj)!={"order","choices"}:raise ValueError("Unexpected object")
            o,v=obj["order"],obj["choices"]
            stage="invalid issue IDs (only allowed_issue_ids permitted)"
            if not isinstance(o,list) or not all(isinstance(i,str) for i in o) or len(o)!=len(ids) or set(o)!=set(ids) or not isinstance(v,dict) or set(v)!=set(ids):raise ValueError("Invalid issue IDs")
            stage="invalid action option"
            if any(not isinstance(v[i],str) or v[i] not in allowed[i] for i in ids):raise ValueError("Invalid action")
            order,choices=o,v
            mode="AI selected vetted action alternatives and priorities from qualitative signals; all facts and calculations remain Python-controlled"
        except Exception as error:
            # Only fixed stage labels and exception type, never response text or credentials.
            print("AI strategy rejected:",stage,"|",type(error).__name__)
            mode="AI strategy unavailable or invalid; complete data-linked rule-based strategy retained"
    lookup={x[0]:x for x in issues}; actions=[]
    for i in order:
        x=lookup[i]
        actions.append((x[1],x[2] if choices[i]=="default" else x[7],x[3],x[4],x[5]))
    s["actions"]=actions;s["mode"]=mode;s["context_note"]=_context_metric(context)
    return s
