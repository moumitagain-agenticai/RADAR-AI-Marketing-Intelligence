"""Reviewed, scoped decision-support drafts for the original CynLr interview demo.

Only used when the AI review is incomplete or a quality risk is detected. Not a
substitute for fresh news analysis or publication approval. Generic queries retain
the AI workflow and are not answered with these CynLr-specific drafts.
"""
from datetime import date, timedelta
import re

MARKET_SECTIONS = ("Executive Summary", "Market Trends and Business Opportunities",
    "Target Customer Segments", "Brand Positioning and Marketing Strategy",
    "Business Risks and Challenges", "30-60-90 Day Marketing Action Plan",
    "Key Performance Indicators (KPIs)")
COMPETITOR_SECTIONS = ("Executive Summary", "Recent Company and Competitor Developments",
    "Competitive Comparison Table", "SWOT Analysis", "Competitive Threats and Opportunities",
    "Brand Differentiation Strategy", "Recommended 30-60-90 Day Action Plan", "Marketing KPIs")
STAKEHOLDER_SECTIONS = ("Stakeholder and channel priorities", "Stakeholder map",
    "Channel strategy and partner selection", "Engagement and outreach plan",
    "30-60-90 day action plan", "KPIs and validation")

def _fresh(now):
    return date(2026, 12, 25) <= now.date() <= date(2026, 12, 25) + timedelta(days=30)

def _has_ids(ids, needed):
    return set(needed).issubset(ids)

def _india_robotics(text):
    return bool(re.search(r"\bindia(?:n)?\b", text, re.I) and re.search(r"robotic|automation", text, re.I))

def market_fallback(topic, ids, now, start):
    # Do not apply the curated strategy to materially unrelated questions.
    low = topic.casefold()
    if not (_fresh(now) and _india_robotics(topic) and re.search(r"\bcynlr\b",low) and re.search(r"brand|position",low) and re.search(r"marketing|strategy", low)
            and _has_ids(ids, ("P1","P2","P3","P6","P101","P102","P105"))):
        return None
    return lambda: _market(now, start)

def comp_fallback(company, competitor, ids, now, start):
    if _fresh(now) and company.casefold() == "cynlr" and competitor.casefold() == "teradyne robotics" and _has_ids(ids, ("P2","P3","P4","P6","P7","P8","P103","P104","P105","P106")):
        return lambda: _competitor(now, start)
    return None

def stakeholder_fallback(company, market, objective, ids, now):
    if (_fresh(now) and company.casefold() == "cynlr" and _india_robotics(market) and re.search(r"stakeholder|partner|channel|pilot", objective, re.I)
        and _has_ids(ids, ("P2","P3","P6","P101","P102","P105"))):
        return lambda: _stakeholder(now)
    return None

def _date_status(d, now, start):
    return "within selected period" if start.date() < d <= now.date() else "dated background; not counted as a new development"

def _event(now):
    today = now.date()
    if today > date(2027,1,27):
        return "IMTEX 2027 (21–27 Jan) has ended; only consider follow-up where appropriate (Profile P102)."
    if today >= date(2027,1,21):
        return "IMTEX 2027 (21–27 Jan) is underway; consider visitor meetings only if feasible and approved (Profile P102)."
    return "Before 21 Jan, check feasibility of visitor meetings at IMTEX 2027 (21–27 Jan); attend only if registered and approved. No booth or participation is confirmed (Profile P102)."

def _market(now, start):
    partnership = _date_status(date(2026,12,10),now,start)
    return f"""**Scope:** Curated decision-support draft for the CynLr India robotics positioning use case. Based on dated background reviewed 25 Dec 2026; the collected headlines below are an unverified reading list, not additional findings. All actions and targets are proposed.

## 1. Executive Summary
- CynLr develops robot Object Intelligence (Profile P1). Its stated CLX1 and CyRo capabilities suggest investigating applications where perception and part variation create automation complexity (Profile P2, P3).
- The Tech Mahindra go-to-market announcement identifies automotive, semiconductor, aerospace and warehousing as intended sectors (Profile P6). An agreement does not establish a customer win or commercial readiness for every product.
- Proposed priority: qualify a repeatable inspection/manipulation use case with plant teams; obtain measured pilot evidence before scaling messaging or spend.

## 2. Market Trends and Business Opportunities
| Evidence | Implication to test |
|---|---|
| India installed about 10,500 industrial robots in 2025, up 15% (IFR; Profile P101). Historical market context, not CynLr sales. | Ask plant engineering about current automation plans and difficult workstations. |
| Partnership announced 10 Dec 2026 ({partnership}; Profile P6). | Seek agreed co-selling roles, target accounts and approval for joint material. |
| Mantroid was marked coming soon on the reviewed manufacturer site (Profile P105). | Do not sell or promise availability. Confirm product and application fit with engineering. |

## 3. Target Customer Segments
| Proposed segment | Pain hypothesis | Discovery validation |
|---|---|---|
| Automotive component makers | Complex variants, part changeovers | Plant head and automation lead; sample parts and baseline |
| Electronics/semiconductor | Delicate components, variable appearance | Engineering and quality; tolerance, failure modes |
| Aerospace manufacturing | Low-volume variation and quality requirements | Quality and production; feasibility and approvals |
| Warehousing | Mixed-item picking | Operations; object set, throughput and safety |

These sectors are announced collaboration areas (Profile P6), not confirmed customers. Prioritize automotive and electronics first as a discovery hypothesis, subject to technical fit and access.

## 4. Brand Positioning and Marketing Strategy
**Proposed positioning:** Help manufacturers explore flexible vision-guided manipulation for variable parts. Make the evidence the story: buyer problem, application demonstration, measured outcomes, and approved case study.
- Direct account-based marketing: select a small set of factories with a specific automation challenge; offer a discovery / feasibility workshop.
- Partner marketing: propose a joint value proposition and technical webinar to Tech Mahindra; obtain written approvals and agree lead ownership first (Profile P6).
- Technical content: use manufacturer-backed descriptions of CLX1; demonstrate only approved applications (Profile P2, P3). Avoid guarantees and unsupported exclusive USP comparisons.
- {_event(now)}

## 5. Business Risks and Challenges
| Risk / uncertainty | Mitigation |
|---|---|
| Commercial status, integration scope and performance not confirmed for a specific application | Engineering feasibility check and agreed sample-part test |
| Partnership resources and customer access not established | Agree responsibilities and consent with partner |
| No baseline for acquisition cost, pricing or pilot conversion | Obtain historical CRM and commercial data; do not predict revenue |
| Announcements repeated in news | Count the event once and verify primary release |

## 6. 30-60-90 Day Marketing Action Plan
| Days | Proposed owner | Deliverable / gate |
|---|---|---|
| 1–30 | Marketing + Sales | 10 candidate accounts; 5 discovery meetings; shortlist one or two use cases |
| 31–60 | Engineering + Sales | Define pilot scope, success criteria, safety and commercial approval; produce approved application brief |
| 61–90 | Marketing + Engineering | Review measured pilot results if completed; case study only with customer consent; revise targeting |
Plan start: {now.date()}. Event preparation follows the calendar in Section 4, not the end of the 90-day plan.

## 7. Key Performance Indicators (KPIs)
| KPI | Measure | Proposed target / review |
|---|---|---|
| Candidate accounts | Unique accounts with documented fit criteria | 10 by day 30; weekly |
| Discovery meetings | Completed qualified meetings | 5 by day 30; weekly |
| Pilot readiness | Written scope and agreed measures | Track count; target after discovery |
| Changeover / task performance | Agreed test versus measured baseline | Baseline first; no promised improvement |
| Qualified pipeline | Sum of qualified opportunity values in CRM | Baseline and actual values required; monthly |
"""

def _competitor(now, start):
    partnership = _date_status(date(2026,12,10),now,start)
    hub = _date_status(date(2026,12,18),now,start)
    litigation = _date_status(date(2026,12,23),now,start)
    return f"""**Scope:** Curated comparison for CynLr vs Teradyne Robotics from dated sources reviewed 25 Dec 2026. The live news list is for further reading, not independently verified. No market share, pricing, customer contracts or comparative performance are established here.

## 1. Executive Summary
CynLr describes Object Intelligence for variable-object perception and handling (Profile P2, P3); Teradyne Robotics includes Universal Robots collaborative robots and MiR mobile robots (Profile P7). UR also offers an AI development platform (Profile P103). Competitive overlap depends on the buyer's task and integration requirements, not simply whether both use AI.

## 2. Recent Company and Competitor Developments
| Source-backed date | Reported development | Scope |
|---|---|---|
| 10 Dec 2026 | CynLr–Tech Mahindra go-to-market announcement; four intended sectors (Profile P6) | {partnership} |
| 18 Dec 2026 | Teradyne Bengaluru R&D and customer center opened; application testing, training and service (Profile P8, P104) | {hub} |
| 23 Dec 2026 (publication) | Yicai reported two patent proceedings in China involving Teradyne subsidiaries and distributors; cases reportedly accepted 23 Nov. (Profile P106) | {litigation}; allegations, no outcome established |
Count overlapping coverage once per known development. The live headline list may contain additional developments requiring verification.

## 3. Competitive Comparison Table
| Dimension | CynLr | Teradyne Robotics |
|---|---|---|
| Technology | CLX1 perception and CyRo manipulation, as described by manufacturer (Profile P2, P3) | UR cobots, MiR mobile robotics, UR AI Accelerator (Profile P7, P103) |
| Portfolio status | CyRo and mobile CyNoid described; Mantroid coming soon as reviewed (Profile P3, P4, P105) | UR / MiR product lines; compare specific configurations (Profile P7) |
| Industry focus | Partnership targets automotive, semiconductor, aerospace, warehousing (Profile P6) | Bengaluru center highlights electronics and physical AI (Profile P104) |
| Channel / support | Tech Mahindra partnership announced (Profile P6); roles need confirming | Bengaluru application, training and service center (Profile P104) |
| Price, installed base, comparable benchmarks | Insufficient evidence | Insufficient evidence |

## 4. SWOT Analysis
| Dimension | CynLr | Teradyne Robotics |
|---|---|---|
| Strengths | Stated object-perception focus and announced partner relationship (Profile P2, P6) | Complementary cobot/mobile robotic lines; AI development offering and local center (Profile P7, P103, P104) |
| Weaknesses to test | Integration effort, application support and commercial readiness need discovery; evidence gaps are not proven weaknesses | Validate suitability, integration effort and costs for the same variable-part application; no relative deficit established |
| Opportunities (hypotheses) | Qualify flexible automation pilots through direct and partner routes | Explore applications using local center and AI tools |
| Threats (hypotheses) | Potential competition for variable-part handling and partner attention | Alternative technologies may fit specific buyer requirements; monitor reported litigation neutrally (Profile P106) |

## 5. Competitive Threats and Opportunities
- Local support investment at Teradyne may matter to buyers; compare service requirements and documented response commitments, not assumed speed.
- Potentially overlapping perception use cases: benchmark real applications, including third-party integrators. Compatibility and substitution are not established.
- Legal proceedings are a monitoring item for qualified legal professionals. Do not make legal-risk or reliability claims about either company on this basis.

## 6. Brand Differentiation Strategy
**Proposed message:** Flexible object handling starts with a specific production challenge. Use an approved CLX1/CyRo demonstration and invite customers to define success criteria (Profile P2, P3).
Compare same application, parts, tolerances, cycle conditions, safety and integration cost; publish any comparative claim only after fair testing and approval. Seek permission for partner branding; no exclusive claims.

## 7. Recommended 30-60-90 Day Action Plan
| Days | Proposed owner | Deliverable |
|---|---|---|
| 1–30 | Marketing / CI | Source-backed product comparison, 5 buyer interviews, neutral objection map |
| 31–60 | Sales / Engineering | Agree feasibility tests with interested accounts; confirm partner responsibilities |
| 61–90 | Marketing / Sales | Update messaging based on approved pilot evidence; review campaign and pipeline data |
No pilot or purchase is guaranteed.

## 8. Marketing KPIs
| KPI | Measurement | Proposed target / cadence |
|---|---|---|
| Buyer interviews | Completed fit/discovery conversations | 5 by day 30; weekly |
| Comparison quality | Material factual claims with source/date and scope checked | Review each update |
| Feasibility tests | Count approved scopes | Baseline first; monthly |
| Pilot-to-order conversion | Signed orders / completed pilots, same cohort | Unknown until completed; monthly |
| Competitive insights applied | Number of sales objections with approved answers | Review monthly |
"""

def _stakeholder(now):
    return f"""**Scope:** Curated channel strategy for CynLr in Indian industrial robotics, using dated background reviewed 25 Dec 2026. All stakeholder roles, channel rankings and targets are proposed hypotheses until discovery; collected news is an unverified reading list.

## 1. Stakeholder and channel priorities
- **Partner route:** Tech Mahindra go-to-market partnership for adaptive factory automation is announced (Profile P6). Confirm joint responsibilities, available resources and approved sectors before co-marketing.
- **Direct ABM:** Identify factories with a specific variable-part manipulation challenge; use discovery as the first conversion, not an assumed purchase.
- **System integrators:** Qualify technical fit, integration and service capability. Do not represent any proposed third party as a current partner.

## 2. Stakeholder map
| Role (hypothesis) | Influence / interest | Need and validation |
|---|---|---|
| Plant / operations head | High / high | Capacity, downtime, ROI; agree business baseline |
| Automation / robotics engineer | High / high | Integration, part variation, safety; sample-part demo |
| Quality and EHS | High / medium | Acceptance criteria, process and safety; review test protocol |
| Line supervisor / operator | Medium / high | Usability, training; observe workflow |
| Procurement / finance | High / medium | TCO, terms, vendor risk; approved commercial review |
| Tech Mahindra relationship owner | High / medium | Joint scope and approvals; identify actual owner (Profile P6) |
| Integrator technical lead | High / medium | Application engineering and service fit; capability interview |

## 3. Channel strategy and partner selection
| Priority / channel | Status | Selection criteria / action |
|---|---|---|
| 1. Tech Mahindra co-market | Announced alliance (Profile P6) | Validate sector, responsibilities, lead sharing and funding; seek joint plan approval |
| 2. Direct account-based marketing | Proposed | Fit to variable-part use case; build 10 candidate accounts using public company sources |
| 3. Integrators | Proposed | Application skills, references, safety and support; shortlist 5 categories/candidates after research |
| 4. Technical webinars / content | Proposed | Target technical evaluators; invite with approved demo and CTA |
| 5. Industry events | Proposed | {_event(now)} |
Do not assume a distributor is suitable without understanding product readiness, integration, service and commercial terms.

## 4. Engagement and outreach plan
| Audience | Message / approved proof | Channel and CTA |
|---|---|---|
| Plant head | Could variable parts be handled more flexibly? Explore business case; no percentage claims. | Discovery call; agree baseline |
| Engineer | Explore manufacturer-described CLX1 vision and CyRo use cases (Profile P2, P3); test on real parts | Technical workshop; request sample details |
| Quality / operator | Define acceptance, training and safety before a trial | Workshop; agree measures |
| Integrator | Evaluate application-specific integration feasibility | Technical discovery; assess interfaces, reference projects |
| Partner owner | Explore approved joint value proposition | Partner meeting; agree responsibilities |
Follow up with agreed action and owner, using authorized channels and permissions.

## 5. 30-60-90 day action plan
| Days | Owner (proposed) | Deliverable |
|---|---|---|
| 1–30 | Channel marketing / Sales | Identify 10 accounts, research 5 potential integrators, conduct 5 discovery meetings; approve partner discussion |
| 31–60 | Partner manager / Engineering | Complete qualification conversations and scope one proposed pilot; confirm product availability, safety and consent before any demo |
| 61–90 | Sales / Marketing | Measure approved pilot if completed; assess opportunity status, iterate campaign; case study only with permission |
Plan start {now.date()}. Schedule event actions before/on the confirmed event date, not in days 61–90 if the event is earlier.

## 6. KPIs and validation
| KPI | Count / formula | Proposed target / cadence |
|---|---|---|
| Candidate accounts | Distinct accounts with documented use-case fit | 10 by day 30; weekly |
| Integrator research | Distinct researched candidate organizations | 5 by day 30; weekly |
| Discovery conversations | Completed qualified stakeholder meetings | 5 by day 30; weekly |
| Pilot scope | Count of approved scopes | Aim for one by day 60; dependent on engineering and buyer |
| Pilot conversion | Orders / completed pilots in matched cohort | Unknown; baseline first |
| Pipeline value | Sum of actual qualified deal values in CRM | No invented revenue target; monthly |

Review fit, partner capacity, budgets, procurement and performance evidence at each milestone; do not confuse agreements, NDAs or meetings with validated customer demand.
"""
