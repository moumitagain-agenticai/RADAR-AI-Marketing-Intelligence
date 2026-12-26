"""Input-specific proposed plans, with narrowly scoped source-backed background."""
from datetime import date
import re
GTM_SECTIONS = (
    "Strategic Decision", "Market Opportunity and Evidence", "Segmentation and Ideal Customer Profile",
    "Buyer Journey and Positioning", "Route to Market and Commercial Model",
    "Sales Enablement and Pilot Qualification", "90-Day Execution Roadmap",
    "KPIs and Decision Gates", "Risks and Validation Priorities",
)
CAMPAIGN_SECTIONS = (
    "Campaign Objective and Audience", "Campaign Concept and Messaging",
    "Account-Based Marketing and Channel Mix", "Funnel and Content Plan",
    "Execution Calendar", "Lead Qualification and Sales Handoff",
    "KPIs and Optimization", "Risks and Approval Checklist",
)
CHANNELS = {
    "LinkedIn": ("Awareness", "2 educational posts/week; one approved demonstration clip or diagram; CTA: assess your application", "Marketing", "Target-account engagements"),
    "Email": ("Consideration", "Up to 3 relevant, permission-respecting touches over 14 days; CTA: discuss task fit", "Marketing + sales", "Positive replies / delivered emails"),
    "Website": ("Consideration", "One sector-specific landing page; evaluation checklist and enquiry form; review weekly", "Digital marketing", "Qualified enquiries / unique visitors"),
    "Webinar": ("Education", "One proposed technical session, Q&A and opt-in follow-up; CTA: book application discovery", "Product marketing", "Attendees / registrations"),
    "Events": ("Discovery", "Pre-book meetings; prepare demo checklist; opt-in follow-up after approved event", "Field marketing", "Qualified meetings held"),
    "Partner outreach": ("Account access", "Propose joint account mapping and one review per fortnight; confirm account ownership", "Partnerships", "Accepted partner referrals"),
    "Direct sales": ("Qualification", "Proposed weekly discovery slots and application screening; CTA: agree evaluation scope", "Sales", "Qualified meetings held"),
}

GTM_GUIDE = (
    "Decide priority, rationale, two alternatives, and first commercial milestone.",
    "Identify material evidence with citations, evidence limitations and how to validate demand. No invented TAM or growth estimates.",
    "Rank 2–3 candidate subsegments inside the user brief by fit, pain, accessibility, evidence and evaluation readiness; include an ICP and disqualification criteria.",
    "Map user, economic buyer, technical evaluator and blockers. Propose a positioning statement, pain, solution, evidence-backed distinctive feature or validation hypothesis; distinguish differentiation from superiority.",
    "Compare direct, integrator/partner and inbound routes; propose channel sequence, pricing model options without figures, and partner qualification.",
    "Specify buyer discovery questions, required proof/assets, pilot scoping/acceptance, sales handoff and commercial qualification.",
    "Provide Days 1–30, 31–60, 61–90; owners, deliverables, gates. No scheduled events unless sourced and within phase.",
    "Provide KPI definitions, owner, cadence, unknown baselines, decision rules and a clearly labeled illustrative workload scenario with consistent counts. No invented financial metrics.",
    "List risks, evidence gaps, mitigations, owner and go/no-go triggers.",
)
CAMPAIGN_GUIDE = (
    "State objective, account audience, stakeholders, stage and evidence limits.",
    "Provide campaign theme, buyer-centric hook, pain, solution, distinctive feature if evidenced (otherwise hypothesis), short illustrative story, channel-specific CTA, proof controls.",
    "Prioritize named selected channels only; tiers of target accounts, roles, touch sequence, channel purpose, owner and success metric; no fabricated account names.",
    "Map awareness, consideration, decision and follow-up; deliverables and CTA only through selected channels. Specify assets relevant to product and audience.",
    "Cover entire requested duration in contiguous weekly day ranges, with selected channels, deliverables, owners and review gates; include the three phase landmarks. Do not invent event dates.",
    "Specify qualification criteria, consent, handoff SLA proposal, ownership, follow-up and nurture loop.",
    "Give KPI units and denominators, owner, cadence, unknown baselines, A/B tests and optimization triggers; provide explicitly hypothetical capacity-based planning counts, not forecasts or spend.",
    "Risks, proof, consent, deliverability, capacity, brand/legal and partner/event approval; human signoff.",
)

def table(headers, rows):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"] +
                     ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows])

def section(title, body):
    return "## " + title + "\n\n" + body

def _fit(b, ids):
    company, offer, market = b["company"].casefold(), b["offer"].casefold(), b["market"].casefold()
    if company == "cynlr" and "india" in market and ("clx1" in offer or "cyro" in offer) and "P2" in ids:
        return "robotics"
    return "general"

def evidence(b, ids):
    if _fit(b, ids) == "robotics":
        lines = []
        offer = b["offer"].casefold()
        if "clx1" in offer and "P2" in ids:
            lines.append("- CynLr describes CLX1 as supporting visual perception and object manipulation, including visually challenging objects. This is a manufacturer description, not measured performance. (Profile P2)")
        if "cyro" in offer and "P3" in ids:
            lines.append("- CynLr presents CyRo as a stationary dual-arm robot for use cases including sorting, kitting and assembly. Confirm exact application suitability. (Profile P3)")
        if "P6" in ids:
            lines.append("- The announced Tech Mahindra go-to-market partnership identifies automotive, semiconductor, aerospace and warehousing as application sectors. It does not establish customer adoption or access to particular accounts. (Profile P6)")
        if "P101" in ids:
            lines.append("- IFR World Robotics 2026 reports nearly 10,500 industrial robot installations in India in 2025, up 15% year-on-year and sixth worldwide. This is the national installation market, not CynLr's sales, revenue or addressable market. (Profile P101)")
        return "\n".join(lines)
    return "No offer-specific factual conclusion is established in this controlled draft. Treat the supplied company, offer, audience and objective as the user's brief. Review the attached source list and verify product capabilities, buyer demand and current market conditions."

def hypotheses(b, ids):
    if _fit(b, ids) == "robotics":
        audience = b["audience"].casefold()
        if "automotive" in audience and ("electronics" in audience or "semiconductor" in audience):
            return [
                ("1. Automotive component suppliers", "Variable metal/machined parts; changeovers or presentation", "Representative parts and acceptance criteria; plant sponsor", "First discovery cohort; hypothesis"),
                ("2. Electronics manufacturers", "Mixed or delicate components; appearance/orientation variation", "Handling limits, tolerances, throughput, safe integration", "Parallel smaller exploration; validate fit"),
                ("3. Complex assembly within either sector", "Part variation and assembly constraints", "Tooling, tolerances, cycle-time, quality and safety tests", "Defer until engineering feasibility"),
            ]
        return [
            ("High-mix component handling", "Variation in part appearance, orientation or mix", "Representative parts, operating conditions, integration constraints", "Prioritize only if task fits the selected offer"),
            ("Repetitive kitting or sorting", "Changeovers, manual sorting effort or task inconsistency", "Actual SKU mix, acceptable accuracy and throughput, safety review", "Compare against existing fixed automation"),
            ("Complex assembly evaluation", "Part variability and difficult manipulation", "Assembly tolerance, tooling, cycle-time requirements", "Defer until feasibility is confirmed"),
        ]
    return [
        ("Urgent operational need", "A costly recurring problem connected to the offer", "Current workflow, severity, economic impact and process owner", "First if demonstrated offer fit and decision access"),
        ("Planned modernization", "A funded change initiative with a defined business case", "Project timing, alternative suppliers, integration requirements", "Second if evaluation and procurement dates align"),
        ("Exploratory buyers", "Interest but no agreed business problem or sponsor", "Discovery outcome, buying readiness and timing", "Nurture; do not treat interest as pipeline"),
    ]

def positioning(b, ids):
    if _fit(b, ids) == "robotics":
        return ("For manufacturing teams challenged by variable parts, evaluate " + b["offer"] +
                " against the real parts and workflow before committing to fixed automation. The proposed value is adaptability to changing handling tasks; "
                "measure fit, changeover time and quality on the actual application. No universal compatibility or savings promise.")
    return ("For " + b["audience"] + " facing a recurring problem relevant to " + b["offer"] +
            ", begin with discovery of the workflow and an evidence-led evaluation. Define the outcome together before making a performance claim.")

def differentiator(b, ids):
    if _fit(b, ids) == "robotics":
        if "clx1" in b["offer"].casefold() and "P2" in ids:
            return "Proposed USP: CLX1's perception of difficult visual properties (Profile P2)" + (
                " combined with CyRo's multi-view vision, force-aware manipulation and dual-arm design (Profile P3)" if "cyro" in b["offer"].casefold() and "P3" in ids else ""
            ) + ". Test representative parts against the buyer's current method; uniqueness and measured advantage are not established."
        if "cyro" in b["offer"].casefold() and "P3" in ids:
            return "Proposed USP to test: CyRo's stationary dual-arm, Object Intelligence-based design as described by CynLr (Profile P3). Confirm useful differentiation with the buyer's own acceptance criteria."
    return "Proposed USP: unknown until approved offer capabilities and buyer-relevant alternatives are compared. Validate the distinctive feature before promoting it."

def _scenario(duration):
    # A worked capacity example, NOT actual targets, benchmark or predicted conversion.
    waves = duration // 30
    return (f"**Illustrative workload scenario (not a forecast):** assuming the team can research 10 distinct accounts per 30 days, "
            f"plan {10*waves} accounts, {6*waves} reached, {3*waves} engaged, {2*waves} qualified meetings and "
            f"{waves} qualified opportunities over {duration} days. Count each account once; scenario conversion from meetings to opportunities is "
            f"{waves}/{2*waves} (50%), an assumed planning example only. Confirm team capacity, actual baselines and approved targets before launch. "
            "An evaluation scope is a separate engineering-approved milestone; not a contract or revenue.")

def _partner_action(b, ids):
    if _fit(b, ids) == "robotics" and "P6" in ids:
        return ("**Announced partner route:** request internal approval to explore Tech Mahindra account mapping and systems integration support "
                "(Profile P6). Discuss target sector, opportunity ownership, demo capacity, commercial responsibilities and co-marketing permissions; "
                "no access, referral, budget or joint activity is assumed.")
    return "**Partner route:** qualify candidate integrators or distributors by technical competence, service, commercial model and account access; confirm permission before joint outreach."

def _gtm_priorities(b, ids):
    if _fit(b, ids) == "robotics":
        return ("Start in the intersection of buyer need and product feasibility, not across every manufacturing sector. "
                "Compare the current manual or fixed-automation method, application-specific vision or conventional robotic cells. "
                "Use buyer-provided cycle time, rejection rate, changeover effort, integration complexity and safety constraints. "
                "No competitor-specific superiority is claimed.")
    return "Compare alternative solutions and the existing workflow on buyer-defined acceptance criteria, commercial terms and deployment risk. Validate sector ranking before scaling."

def _event_window(b, ids, duration, now):
    if _fit(b, ids) != "robotics" or "P102" not in ids or now is None:
        return None
    today = now.date() if hasattr(now,"date") else now
    first, last = (date(2027,1,21)-today).days+1, (date(2027,1,27)-today).days+1
    return (first,last) if last>=1 and first<=duration else None

def _event_note(b, ids, channels, duration, now):
    if "Events" not in channels:
        return ""
    window = _event_window(b, ids, duration, now)
    if window:
        first,last=window
        prep = ("Before day " + str(first) + ", confirm registration, capacity, consent and appointment list. "
                if first > 1 else "The event is in progress; confirm remaining dates and feasible access before arranging meetings. ")
        return (f"**Conditional event window:** IMTEX, Tooltech and Digital Manufacturing 2027, Bengaluru, 21–27 January 2027 (Profile P102); "
                f"campaign days {max(1,first)}–{min(duration,last)} overlap. " + prep +
                "Attend only if approved; arrange qualified meetings, capture consent, and follow up within two working days if capacity permits. "
                "No CynLr attendance, exhibition or sponsorship is confirmed.")
    return "**Events:** choose an independently confirmed event within the plan; obtain approval, pre-book relevant buyer meetings and follow up with consent. No attendance is assumed."

def _weekly_calendar(channels, duration, event_window=None):
    """Exact contiguous weekly ranges. Highlights focus actions; approved cadence continues."""
    action = {
      "LinkedIn": ["Publish approved pain-led posts; reply to relevant accounts", "Test alternate hook; publish approved posts and respond"],
      "Email": ["Begin permission-respecting 3-touch sequence; record replies", "Follow up only where permitted; stop opt-outs"],
      "Website": ["Launch approved landing page; test tracked form", "Review visitors, form friction and qualified enquiries"],
      "Direct sales": ["Hold discovery; record problem, sponsor and next step", "Review discovery outcomes; qualify feasible evaluations"],
      "Events": ["Shortlist applicable event; verify dates and approvals", "Review event decision; schedule only if verified"],
      "Partner outreach": ["Propose mutual account mapping; confirm ownership", "Review accepted/refused referrals and handoff status"],
      "Webinar": ["Approve topic, speaker, invite and registration process", "Run one session only if approved; capture Q&A and opt-ins", "Review attendees/questions; follow up with consent"],
    }
    rows = []
    seen = dict.fromkeys(channels,0)
    for lo in range(1,duration+1,7):
        hi = min(duration,lo+6)
        idx=(lo-1)//7
        if idx==0:
            active=channels[:]
            actions="Approve account list, roles, proof, consent and first assets"
        elif hi==duration:
            active=channels[:]
            actions="Retrospective by channel; sales acceptance and pipeline review"
        else:
            middle=max(1,(duration+6)//7-2)
            batch=max(1,min(len(channels),max(2,(len(channels)+middle-1)//middle)))
            start=((idx-1)*batch)%len(channels)
            active=[channels[(start+j)%len(channels)] for j in range(batch)]
            parts=[]
            for c in active:
                actions_for_channel=action[c]
                if c == "Events" and event_window:
                    first, last = event_window
                    if hi < first:
                        parts.append("Verify event suitability and approval")
                    elif lo > last:
                        parts.append("Review event outcomes and approved follow-up")
                    else:
                        parts.append("Confirm approved appointments and consent")
                else:
                    parts.append(actions_for_channel[min(seen[c],len(actions_for_channel)-1)])
                seen[c]+=1
            actions="; ".join(parts)
        if "Events" in channels and event_window:
            first,last=event_window
            event_action = None
            if lo<=last and hi>=first:
                event_action=f"Conditional event days {max(lo,first)}–{min(hi,last)} only; log consent and follow up."
            elif hi<first and first-hi<=14:
                event_action="Prepare event registration, approvals and buyer appointments."
            elif lo>last and lo-last<=7:
                event_action="Follow up on approved event meetings and accepted referrals."
            if event_action:
                if "Events" not in active:
                    active.append("Events")
                actions += "; "+event_action
        owners=list(dict.fromkeys(CHANNELS[c][2] for c in active))
        owner=("Marketing + channel owners" if len(owners)>2 else " / ".join(owners))
        rows.append((f"Days {lo}–{hi}",", ".join(active),actions,owner))
    return table(["Execution week","Channel focus","Deliverable / action","Owner"],rows)

def gtm_draft(b, ids):
    robotics = _fit(b, ids) == "robotics"
    buyer = "Plant/operations head; automation or controls engineer; quality, safety and procurement" if robotics else "Operational sponsor; technical evaluator; finance/procurement; daily user"
    proof = "Representative part samples, task conditions, cycle-time and quality acceptance criteria, integration and safety assessment" if robotics else "Approved capabilities, representative workflow, baseline, acceptance criteria and deployment constraints"
    body = [
        "Proposed decision: start with a narrow set of " + b["audience"] + " in " + b["market"] +
        " where a real problem matches " + b["offer"] + ". Validate direct discovery before committing to scale. "
        "A qualified opportunity requires an identified problem, accountable sponsor and an agreed next step; it is not an order.",
        evidence(b, ids) + "\n\nDemand and market-size estimates remain unknown. Interview target accounts, confirm segment counts from credible industry directories, and compare existing solutions. "
        "Build a bottom-up opportunity model only after confirming eligible accounts, sites per account, relevant use cases and commercial terms. " + _gtm_priorities(b, ids),
        "All rankings below are proposed hypotheses within the brief, not evidence of existing customers.\n\n" +
        table(["Priority / candidate need", "Pain to validate", "Qualification evidence", "Decision"], hypotheses(b, ids)) +
        "\n\nICP: " + b["audience"] + " with a measurable need, an owner, technical fit and permission to evaluate. "
        "Disqualify incompatible tasks, unavailable evaluation access or absent sponsor; nurture if procurement timing is unclear.",
        "Proposed buying group: " + buyer + ".\n\n" +
        table(["Role", "Concern", "Proof / message"], [
          ("Economic buyer", "Business case and disruption", "Agree baseline and evaluation decision"),
          ("Technical evaluator", "Feasibility and integration", proof),
          ("Daily user / quality", "Workflow usability and consistency", "Map current process and acceptance conditions"),
          ("Procurement / governance", "Terms, safety, compliance and vendor risk", "Approved specification and risk review"),
        ]) + "\n\n**Positioning hypothesis:** " + positioning(b, ids) +
        "\n\n**Differentiation / USP:** " + differentiator(b, ids),
        table(["Route", "Why / when", "First action"], [
          ("Direct discovery", "Best initial learning; requires sales capacity", "Qualify a small account cohort with problem-led outreach"),
          ("Integrator or partner", "Potential access and deployment capability; verify fit", "Check technical competence, account ownership, service, commercial incentives and consent"),
          ("Inbound education", "Build understanding; not immediate order volume", "Publish a relevant explainer and capture intent only with consent"),
        ]) + "\n\nCommercial model options: scope-based evaluation, project proposal, recurring support where available. "
        "Confirm approved pricing, margin, support obligations and contract model internally; do not quote amounts or promise a trial.\n\n" + _partner_action(b, ids),
        "**Discovery:** What problem occurs? How often? What happens when it fails? What alternatives are used? "
        "Who owns the outcome, safety and purchase decision?\n\n**Required proof:** " + proof +
        ". Establish baseline, evaluation method and mutually agreed acceptance; write scope and exclusion criteria. "
        "Proceed only after technical feasibility, customer authorization and commercial approval. "
        "Prepare an approved product brief, discovery checklist, comparison matrix and pilot scope template.",
        table(["Phase", "Actions and owner roles", "Deliverable / gate"], [
          ("Days 1–30", "Marketing: research first cohort; sales: interview buyers; product: approve proof and ICP", "Document fit and objections; approve next wave only if useful"),
          ("Days 31–60", "Sales + engineering: qualify priority cohort; request partner route approval; assess parts and current method", "Accept or reject application scope against mutually agreed criteria"),
          ("Days 61–90", "Sales: review qualified pipeline; product: review feasible evaluations; marketing: refine messaging; finance: approve terms", "At least one scoped evaluation is a proposed milestone, subject to technical and customer approval"),
        ]),
        table(["KPI", "Definition", "Owner / review", "Decision rule"], [
          ("Qualified accounts", "Count meeting ICP, sponsor and challenge criteria", "Sales / weekly", "If few qualify, revisit segment fit"),
          ("Discovery-to-qualified rate", "Qualified opportunities / completed discoveries", "Sales / weekly", "Use actual denominator; if poor, revise qualification"),
          ("Evaluation progression", "Scoped evaluations / qualified opportunities", "Product + sales / fortnightly", "If blocked, address feasibility and decision access"),
          ("Pipeline outcome", "Count by verified stage; value only if approved in CRM", "Sales / monthly", "Do not treat proposals as revenue"),
        ]) + "\n\nBaselines and actual targets: unknown. Rates are N/A when denominator is zero.\n\n" + _scenario(90),
        table(["Risk / unknown", "Mitigation and decision owner"], [
          ("Demand / pain not demonstrated", "Marketing + sales: validate by discovery; revise priority if no repeatable pain"),
          ("Unsupported technical fit", "Product / engineering: approve evidence and use-case feasibility before public claims"),
          ("Partner or capacity assumption", "Sales leadership: validate availability, roles and written agreement before commitments"),
          ("Commercial viability", "Finance / sales: approve economics and terms; defer expensive rollout without proof"),
          ("Stale source or limited market news", "Marketing: refresh official records, check actual articles and publication dates"),
        ]),
    ]
    return "\n\n".join(section(h, v) for h, v in zip(GTM_SECTIONS, body))

def campaign_draft(b, ids, channels, duration, now=None):
    selected = [CHANNELS[c] for c in channels]
    primary = channels[0]
    follow = next((c for c in channels if c in ("Email", "Direct sales", "Partner outreach")), primary)
    robotics = _fit(b, ids) == "robotics"
    pain = "Your line is ready. But what happens when the next part looks, feels or sits differently?" if robotics else "What would change if the recurring workflow problem were assessed before committing to a solution?"
    story = ("Illustrative scenario (not a customer story): a plant engineer prepares for a product changeover, but a new batch of parts arrives with unfamiliar surface or orientation. Instead of accepting a performance promise, the team evaluates real samples, agrees the success criteria and decides whether the approach earns a pilot."
             if robotics else "Illustrative scenario (not a customer story): a buyer struggles with a recurring workflow issue. The team quantifies the problem, evaluates the offer against real constraints, then decides whether to proceed.")
    # Three phases derived from requested duration; no overlapping dates or assumed event dates.
    x, y = duration // 3, 2 * duration // 3
    calendar = [
        (f"Days 1–{x}", "Marketing + product", "Qualify account list and interview buyers; approve hook, proof and CTA. Begin approved assets; follow dated event window when applicable", "Release only approved claims/assets"),
        (f"Days {x+1}–{y}", "Marketing + sales", "Expand approved channel activity; test hook variant, review weekly, follow up with consent and log touches", "Review engagement and qualification; pause weak variants"),
        (f"Days {y+1}–{duration}", "Sales + marketing", "Use " + follow + " for follow-up; hold discovery; review weekly; record stage or nurture status; final-week retrospective", "Review funnel, capacity and next-cycle decisions"),
    ]
    # Channels are the marketing channels; buyer meetings are qualification, not an added advertising channel.
    body = [
        "Proposed success event: a decision-maker agrees to a qualified discovery or next step. "
        "Success metrics are not historical results.\n\n" + evidence(b, ids) +
        "\n\nFocus on accounts with a relevant operating problem and an identifiable evaluation owner; validate actual demand through discovery.",
        ("**Theme:** Different parts. One application challenge." if robotics else "**Theme:** From recurring problem to evidence-led decision.") + "\n\n**Hook:** " + pain +
        "\n\n**Pain hypothesis:** " + hypotheses(b, ids)[0][1] + ". Confirm with the audience.\n\n**Solution and value proposition hypothesis:** " +
        positioning(b, ids) + "\n\n**Unique feature / USP:** " + differentiator(b, ids) + "\n\n**Story:** " + story +
        "\n\n**CTA:** Request a discovery conversation to assess fit. **Proof:** Use approved product information and evidence, not invented testimonials, guarantees or comparisons. "
        "Any differentiator must be traced to an approved source or treated as a testable hypothesis.",
        table(["Channel", "Funnel role", "Activity", "Owner", "Measure"], [(c, *v) for c,v in zip(channels, selected)]) +
        "\n\n**ABM tiers (proposed):** Tier A: highest fit and active problem; tailored account research and messaging. "
        "Tier B: plausible fit; role-specific education. Tier C: unconfirmed fit; permission-based nurture only. "
        "Confirm accounts and buyer roles; do not invent contact details. Start with " + primary + " then use " + follow + " for appropriate, consented follow-up. " + ("Map plant heads to changeover and business case, automation engineers to representative part tests, and procurement to approved evaluation terms." if robotics else "Map sponsor, technical evaluator and procurement to their distinct proof needs.") + ("\n\n" + _partner_action(b, ids) if "Partner outreach" in channels else ""),
        table(["Stage", "Buyer question", "Deliverable and CTA"], [
          ("Awareness", "Is this a relevant problem?", "Pain-led educational asset via " + primary + "; learn more / request information"),
          ("Consideration", "Does the offer fit our workflow?", "Approved explanation and evaluation checklist via " + primary + "; request discovery"),
          ("Decision", "What proof is required?", "Approved evaluation scope and business criteria during qualified discovery; agree next step"),
          ("Nurture", "Is the timing right?", "Relevant follow-up using " + follow + "; opt-out or pause if not appropriate"),
        ]),
        table(["Window", "Proposed owner", "Activity / output", "Gate"], calendar) +
        "\n\n**Weekly activation calendar (proposed focus; approved recurring cadence continues):**\n\n" + _weekly_calendar(channels, duration, _event_window(b, ids, duration, now)) + ("\n\n" + _event_note(b, ids, channels, duration, now) if "Events" in channels else "") + "\n\nNo event participation or partner commitment is assumed. Move unapproved actions to a later feasible window.",
        "**Proposed qualification:** fit with ICP, clear problem, owner, timing, consent and agreed next action. "
        "Record source channel, account, engagement and consent in the existing CRM or a manual tracker. "
        "Marketing sends qualified records to sales; propose acknowledgement within one working day, subject to capacity. "
        "Sales records accepted, rejected with reason, or nurture; do not count every click or reply as a lead. "
        "Use agreed follow-up and opt-out rules; no unsolicited bulk outreach.",
        table(["KPI", "Definition", "Review / decision"], [
          ("Target account engagement", "Distinct engaged accounts / distinct reached target accounts", "Marketing weekly; improve targeting if low"),
          ("Qualified meetings", "Count completed meetings meeting qualification criteria", "Sales weekly; improve CTA if engagement does not convert"),
          ("Sales acceptance", "Sales-accepted qualified records / qualified records handed over", "Marketing + sales weekly; refine criteria if low"),
          ("Opportunity progression", "Qualified opportunities / completed qualified meetings", "Sales fortnightly; check fit and next step"),
        ] + [(c, v[3], "Channel owner weekly; review after sufficient sample") for c,v in zip(channels,selected)]) +
        "\n\nBaselines and targets unknown. Establish from the first cohort; use N/A for zero denominators. "
        "A/B test pain-led vs evaluation-led hook on comparable account cohorts using the same channel, CTA, time window and denominator. "
        "Keep the better variant only if results and lead quality support it. No invented spend, CAC or ROI.\n\n" + _scenario(duration),
        table(["Risk", "Approval / mitigation"], [
          ("Incorrect or stale claim", "Product marketing: cross-check official material and recent sources"),
          ("Generic copy or wrong audience", "Marketing + sales: validate pain with interviews and tailor hook by role"),
          ("Privacy and deliverability", "Marketing: approved contacts, consent and opt-out process"),
          ("Unavailable demo, event or partner", "Responsible owner: confirm written approval and capacity before promotion"),
          ("Low quality or insufficient sample", "Sales + marketing: review cohort and revise; avoid claiming success prematurely"),
        ]),
    ]
    return "\n\n".join(section(h, v) for h, v in zip(CAMPAIGN_SECTIONS, body))
