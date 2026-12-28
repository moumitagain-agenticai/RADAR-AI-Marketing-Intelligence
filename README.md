# RADAR

**AI Marketing & Growth Intelligence** | Industry-adaptable B2B marketing intelligence and strategic decision-support | Independent portfolio prototype

RADAR is a Python and Streamlit application developed as a marketing and agentic-AI portfolio project by **Moumita Gain**. Industrial robotics provides the initial use case: turning fragmented public market information and marketing inputs into research drafts, campaign plans, budget scenarios and performance insights.

This is an independent demonstration, not an official product of CynLr, not an employer-commissioned system, and not a representation of its internal performance or approved marketing strategy.

## Business problem

B2B marketing teams must connect market signals, competitive positioning, buying committees and technical product messaging with go-to-market execution, budgets and measurable outcomes. RADAR organizes these activities into eight purpose-specific workflows with a shared interface, reusable services and explicit evidence and data-quality checks.

## Business value and differentiator

RADAR brings research, planning and marketing performance analysis together in one configurable B2B decision-support prototype. Its differentiator is a hybrid architecture that combines **selective agentic AI**, source-linked research, deterministic budget and performance calculations, controlled fallback paths, and downloadable business reports.

- **Research:** discover market signals, potential competitors and stakeholder opportunities from public information.
- **Execution planning:** translate those signals into positioning, content drafts, GTM recommendations, campaign calendars and KPIs.
- **Measurement:** model budget allocation and ROI, then assess aggregate campaign performance against a comparable plan.
- **Reliability:** preserve source traceability and report limitations; continue with bounded evidence or validated calculations when cloud AI is unavailable.

Designed to reduce fragmented manual research and planning work, RADAR supports marketing decisions without replacing buyer research, professional judgement or approval of technical and commercial claims. No realized time savings or business outcomes are claimed.

## Eight specialized agents

| # | Agent | Purpose and outputs |
|---|---|---|
| 1 | Brand & Market Intelligence | Market trends, target segments, positioning, risks, 30-60-90-day actions and KPIs, with source references and review status. |
| 2 | Competitor Intelligence | Automatic discovery of named market-monitoring leads, potential suppliers and emerging launch or funding signals, with follow-up source searches; evidence-linked manual comparisons, SWOT and proposed actions. Candidate coverage is bounded and requires validation. |
| 3 | Stakeholder & Channel Strategy | Buyer stakeholders, messaging priorities, channels, engagement actions and measurement framework. |
| 4 | Technical Content Marketing | Six draft formats: technical blog, LinkedIn post, B2B outreach email, product brochure, sales one-pager and technical explainer. Uses a separate, source-linked claim catalogue and constrained narrative selection. |
| 5 | GTM Strategy | Ideal customer profile, positioning, routes to market, sales alignment and staged 90-day execution plan. |
| 6 | Campaign Planning | Integrated campaign strategy, audience/channel choices, account-based activities, calendar, deliverables and KPIs. |
| 7 | Budget & ROI Planning | Channel allocation, cost per lead, projected customers and revenue, contribution ROI, break-even, scenario comparisons and allocation sensitivity. |
| 8 | Performance Analytics | Validated aggregated CSV or synthetic demonstration data, channel KPIs, paid ROAS, contribution ROI, plan-versus-performance checks and prioritized optimization actions. |

## Architecture

![RADAR architecture: business inputs enter the Streamlit dashboard, which routes to four agent groups: market intelligence, technical content, strategic planning and budget analytics. Shared evidence and quality checks precede reports, dashboards and PDF exports.](radar-architecture.png)

The eight workflows share Python services:

1. **User input** — a company, product market, audience, marketing objective, budget assumptions or aggregate CSV.
2. **Research and evidence** — Agents 1–3 and 5–6 collect relevant public news and, where available, accessible public webpage excerpts. Agent 4 uses a separate reviewed technical claim catalogue.
3. **Selective agentic AI** — model-assisted discovery and constrained generation/review operate alongside explicit source checks. This includes bounded browser-assisted URL discovery, not unrestricted autonomous browsing. The application retrieves page text separately.
4. **Deterministic & fallback paths** — Agents 7–8 perform calculations in Python; optional AI may select vetted strategy actions. Rule-based discovery or controlled research drafts are available when model analysis is unavailable; unreviewed claims are not promoted to independently verified facts.
5. **Decision-support outputs** — source-linked reports, recommendations, dashboards, CSV templates and PDF exports for human review.

The eight workflows are user-directed, not autonomous agents that execute marketing spend, contact customers or automatically orchestrate one another. Agent 8 can compare with the last Agent 7 plan when comparable reporting conditions are established.

### Automatic research and quota-aware behavior

The main interface uses one automatic research workflow instead of asking marketers to manage research modes. Matching public webpage excerpts can be reused across research agents within a single Streamlit session for up to three hours (company, product market and geography must match; named comparisons have a separate scope). Full reports are not treated as cached evidence.

When the provider returns HTTP 429, the shared AI service honors its retry-after interval within the running process. Research can continue with collected news, matching cached evidence and clearly identified controlled drafts where applicable. The cooldown is not durable across restarts, so operators should wait for the provider interval before restarting live tests. A local Ollama model may support ordinary generation when configured, but does not substitute for the cloud evidence-review gate.

If AI candidate extraction fails or produces no eligible results, Agent 2 uses conservative rule-based extraction from explicit headline text and bounded follow-up searches. It labels results as **market-monitoring leads**, not confirmed direct competitors.

## Technology

- Python 3.14 (locally tested with 3.14.5)
- Streamlit interface; Pandas and Plotly for analytics
- Groq-hosted GPT-OSS models for generation and evidence review
- Optional local Ollama fallback using Qwen for ordinary generation on a configured laptop
- Google News RSS via Requests and Feedparser; dated, source-linked company profiles; bounded Groq browser-assisted discovery of direct public web pages for Agents 1–3 and 5–6
- ReportLab and Markdown PDF for downloadable reports
- Python test scripts and explicit JSON/CSV validation

## Local setup

1. Ensure Python 3.14 is installed, and clone or download this repository.
2. Create and activate a virtual environment.

   Windows CMD:

   ```cmd
   python -m venv .venv
   .venv\Scripts\activate.bat
   python -m pip install -r requirements.txt
   copy .env.example .env
   ```

   Linux/macOS:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   cp .env.example .env
   ```

3. For cloud AI features, enter your own Groq API key in the local `.env` file. Do not commit the key. For optional laptop fallback, install and run Ollama with the model specified in `config.py` (currently `qwen2.5:1.5b`).

4. Start the application:

   ```bash
   python -m streamlit run app.py
   ```

## Cloud deployment

The intended hosting target is Streamlit Community Cloud. Select branch `main`, entry file `app.py` and Python 3.14 if available. The `requirements.txt` file pins the direct dependencies from the tested local environment; `packages.txt` requests Linux Unicode fonts for PDF reports.

Add `GROQ_API_KEY` as a top-level secret in the hosting dashboard. Never commit `.env` or `.streamlit/secrets.toml`. The cloud deployment does not run Ollama on the user's laptop; if cloud AI is unavailable, existing controlled, rule-based or withheld-report paths apply. Network access, free-tier quotas and host limits can affect availability. Prefer a private or access-controlled demo when using a personal API key.

Demo: [RADAR on Streamlit Community Cloud](https://radar-ai-marketing-intelligence.streamlit.app) (access on request). Deployment and cloud smoke testing are separate from local tests. The latest research, fallback and quota-handling updates passed offline regression testing, and selected local checks are documented below. Redeployment and hosted smoke testing of this revision remain pending.

## Try the demo — original CynLr robotics case study

1. Open **Brand & Market Intelligence** and request a 30-day research report about brand positioning and marketing opportunities in Indian industrial robotics. Use company `CynLr`, market `Industrial robotics` and geography `India`. Research runs automatically. Check the research scope, sources, and review status before relying on claims.
2. Open **Budget & ROI Planning**, choose `B2B complex sale`, and model a 90-day plan with INR 300,000 budget, 5% lead-to-customer rate, INR 300,000 attributed revenue per customer and 40% gross margin. With the tested default channel allocation and CPLs, the illustrative base case has 64.86 expected leads, 3.24 expected customers, 29.71% estimated contribution ROI and three whole break-even customers.
3. Open **Performance Analytics** and select **Synthetic demonstration data**. The default eight-channel example records INR 123,000 spend, 131 leads, 61 qualified leads, six acquired customers and INR 760,000 attributed revenue. At 40% assumed gross margin, estimated contribution ROI is 147.15%.
4. In **Competitor Intelligence**, choose **Discover competitors** and use the same company, market and geography with a 30-day reporting period. Read the evidence status and verify product overlap before calling any lead a competitor. For a known competitor, choose the two-company comparison.
5. For Agent 7/8 comparison, preserve the exact company, currency, gross margin, start and end dates, campaign scope and attribution definitions. A 90-day inclusive example is 28 December 2026–27 March 2027; the end date is the start date plus 89 days. Synthetic data may illustrate a planned period; actual uploaded observations must be historical. Standalone performance reports allow a valid 1–366-day range. Use the included CSV template and authorized aggregate data.

The numbers above are fictional demonstration or forecast inputs and outputs. They are not real CynLr metrics, achieved business outcomes or guaranteed financial results.

## Reliability, evidence and responsible use

- Source IDs and citations are checked against collected headlines, dated background and readable public web text. Public web retrieval is bounded and restricted to accessible HTTPS pages; not all sites can be retrieved.
- Separate company, market and launch/funding searches provide candidate leads for the requested reporting period, with broader background up to 730 days. A candidate lead is not proof of direct competition, market entry date, or comprehensive market coverage.
- AI evidence review is not independent source verification; incomplete or risky output is replaced by a source-linked controlled draft or withheld.
- Groq HTTP 429 handling respects the provider's retry-after period within the running app process. The automatic workflow reuses matching public page excerpts, avoids unnecessary model requests during known cooldown, and uses controlled drafts or withheld results as appropriate. It does not guarantee unlimited API access.
- Public headlines can be incomplete or duplicated. Company statements are attributed as manufacturer descriptions rather than verified technical performance.
- Agent 4 limits factual product claims to a reviewed catalogue, generates hypothetical scenarios explicitly and requires technical/marketing approval.
- Agents 7 and 8 use deterministic Python calculations. The optional AI strategy selector receives vetted option IDs, context and qualitative signals, rather than raw CSV rows, company names or exact financial amounts.
- Missing observations and zero denominators are handled explicitly; ROAS is paid-ad-specific, and attribution must be consistent.
- Do not enter confidential business information, personal data or credentials. Research and content prompts may be transmitted to the configured cloud model provider, and search queries may be transmitted to the news service. Use only public inputs or authorized aggregated demonstration data.
- No automatic publishing, external campaign execution, CRM integration, verified revenue attribution or unrestricted AI action is implemented. Human approval is required.

## Local regression tests

The following 13 current regression scripts passed offline after the 28 December 2026 research, rate-limit, automatic-workflow and headline-discovery updates. They exercise calculation logic, constraints, fallback behavior, source handling and PDF exports using synthetic or mocked inputs.

```bash
python test_agent4_editorial.py
python test_day2_planning.py
python test_day3_metrics.py
python test_day4_integration.py
python test_intelligence_completion.py
python test_research_discovery.py
python test_public_web_research.py
python test_rate_limit_resilience.py
python test_research_modes.py
python test_review_efficiency.py
python test_simple_workflow.py
python test_headline_discovery_fallback.py
python test_strategy.py
```

Offline tests do not establish source truth or that live AI providers and cloud hosting will always work. The older `test_agent4_quality.py` is a legacy test for a superseded content scope and is not part of the current passing suite.

## Selected local validation — 28 December 2026

| Workflow | Observed result | Remaining validation |
|---|---|---|
| Agents 1–3: intelligence | Source-linked controlled reports and PDF generation; shared offline regression tests passed. | Complete live AI evidence review under available provider quota; independently verify claims. |
| Agent 2: automatic discovery | With model calls disabled, a live news-based test identified 6 named leads for CynLr (industrial robotics) and 4 for Commvault (enterprise data backup), with follow-up links and 8-page / 6-page PDFs respectively. | Confirm product-market fit, reduce irrelevant coverage, broaden discovery and test the live AI review path. |
| Agent 4: technical content | Selected technical blog generated with AI-assisted narrative selection and internal claim mapping; offline tests cover six draft formats and 36 editorial cases. | Further live format checks; new sectors require reviewed claim catalogues. |
| Agents 5–6: strategic planning | Controlled GTM and campaign drafts exported; selected live public page retrieval; campaign test covered six selected channels. | Live AI review and independent source validation. |
| Agents 7–8: metrics | Local UI and PDF demonstrations for budget scenarios and synthetic performance, including exact-date comparison validation. Calculated demo values are listed above. | Live optional AI strategy selection and representative authorized CSV testing. |

In the two news-only discovery checks, the same workflow and code ran for different industries. The robotics report surfaced six names and the enterprise backup report four, including Rubrik and Veeam; the latter had no matching preconfigured company profile. These are observed outputs from the test reports, **not independently confirmed competitive relationships**. Some results reflect adjacent markets or financial-news noise. Search coverage is limited, and no claim of complete competitor discovery is made.

AI provider rate limiting restricted full live evidence review. The offline tests, selected local demonstrations and two live news-based fallback tests are distinct from a comprehensive AI, security, production-load or hosted-deployment evaluation.

## Reuse beyond robotics

RADAR is designed for complex B2B marketing, including industrial technology, enterprise software, cybersecurity, medical technology and business financial services. CynLr is the original industrial robotics case study, not the platform identity. News-only discovery was demonstrated with industrial robotics and enterprise data backup, and offline research cases also include industrial solar power. This is limited cross-industry validation, not a claim that all workflows work for every industry.

- Agent 1: enter the company, product market, geography, research objective and reporting period; the application automatically selects the available research path.
- Agent 2: use supplier discovery mode for existing and emerging candidate leads, or manual comparison mode when a competitor is known. Review citations, date and product-market fit before using findings.
- Agent 3: enter the company, target market, geography and stakeholder/marketing objective as applicable.
- Agent 4: add reviewed product/company evidence before generating evidence-backed content for unsupported topics. The current catalogue is scoped to explicitly reviewed robotics topics; unverified promotional claims are not generated.
- Agents 5–6: change the product/offer, industry, geography, audience, objective and channel mix.
- Agents 7–8: enter the company, approved marketing assumptions, context and aggregated performance data; adapt channel allocation and KPI definitions to the business.

Company fields are editable within the relevant workflows. There is no centralized company-profile selector yet. For new industries, review the sourced company profiles, marketing assumptions and technical claims; validate outputs against approved evidence, domain-specific metrics and applicable compliance requirements. No B2C retail-specific model or production enterprise integration is claimed.

## Repository structure

```text
radar-ai-marketing-intelligence/
├── app.py                      # Streamlit entry point
├── config.py                   # Model configuration
├── agents/                     # Eight specialized workflows
├── services/                   # Evidence, AI, metrics, strategy, UI and PDF services
│   ├── company_profiles.json   # Source-linked background records
│   ├── content_claims.json     # Technical content claim catalogue
│   └── fonts/                  # Bundled fonts and their licenses
├── test_*.py                   # Offline regression scripts
├── requirements.txt            # Direct Python dependencies
├── packages.txt                # Linux font package
├── .env.example                # Empty credential template
└── .gitignore                  # Excludes secrets and local files
```

## Project status and scope

RADAR is a working portfolio prototype demonstrating a research-to-measurement marketing workflow, with selective agentic AI rather than fully autonomous execution. It is intended to be evaluated through the code, source-linked sample reports, documented regression tests and a controlled demo. Validate all research, assumptions and recommendations before external or business-critical use.

## Author

**Moumita Gain** — marketing, branding, business strategy and AI application development.

Portfolio: [moumitagain-agenticai](https://github.com/moumitagain-agenticai)

Company names are used for an educational case study. The bundled DM Sans and Lato fonts have their own SIL Open Font License notices in `services/fonts/`. No additional software license is implied by this README.
