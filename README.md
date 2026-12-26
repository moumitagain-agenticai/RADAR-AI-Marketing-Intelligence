# RADAR

**AI Marketing & Growth Intelligence** | Industry-adaptable B2B marketing intelligence and strategic decision-support | Independent portfolio prototype

RADAR is a Python and Streamlit application developed as a marketing and agentic-AI portfolio project by **Moumita Gain**. Industrial robotics provides the initial use case: turning fragmented public market information and marketing inputs into research drafts, campaign plans, budget scenarios and performance insights.

This is an independent demonstration, not an official product of CynLr, not an employer-commissioned system, and not a representation of its internal performance or approved marketing strategy.

## Business problem

B2B marketing teams must connect market signals, competitive positioning, buying committees and technical product messaging with go-to-market execution, budgets and measurable outcomes. RADAR organizes these activities into eight purpose-specific workflows with a shared interface, reusable services and explicit evidence and data-quality checks.

## Eight specialized agents

| # | Agent | Purpose and outputs |
|---|---|---|
| 1 | Brand & Market Intelligence | Market trends, target segments, positioning, risks, 30-60-90-day actions and KPIs, with source references and review status. |
| 2 | Competitor Intelligence | Evidence-grounded competitive comparisons, SWOT, differentiation and proposed actions; unknown evidence remains unknown. |
| 3 | Stakeholder & Channel Strategy | Buyer stakeholders, messaging priorities, channels, engagement actions and measurement framework. |
| 4 | Technical Content Marketing | Six draft formats: technical blog, LinkedIn post, B2B outreach email, product brochure, sales one-pager and technical explainer. Uses a separate, source-linked claim catalogue and constrained narrative selection. |
| 5 | GTM Strategy | Ideal customer profile, positioning, routes to market, sales alignment and staged 90-day execution plan. |
| 6 | Campaign Planning | Integrated campaign strategy, audience/channel choices, account-based activities, calendar, deliverables and KPIs. |
| 7 | Budget & ROI Planning | Channel allocation, cost per lead, projected customers and revenue, contribution ROI, break-even, scenario comparisons and allocation sensitivity. |
| 8 | Performance Analytics | Validated aggregated CSV or synthetic demonstration data, channel KPIs, paid ROAS, contribution ROI, plan-versus-performance checks and prioritized optimization actions. |

## Architecture

```mermaid
flowchart TD
  U[Marketing brief or aggregated CSV] --> S[Streamlit application]
  S --> I[Agents 1-3: intelligence]
  S --> C[Agent 4: technical content]
  S --> P[Agents 5-6: planning]
  S --> M[Agents 7-8: budget and analytics]
  N[Public news RSS and dated company profiles] --> I
  N --> P
  E[Reviewed claim catalogue] --> C
  I --> A[Groq draft and evidence review]
  P --> A
  C --> V[Constrained narrative selection]
  M --> D[Python calculations and validation]
  D --> V
  A --> G[Evidence and quality gates]
  V --> G
  G --> R[Dashboard, draft reports and PDF exports]
  D --> R
  A -. local installation only .-> O[Ollama fallback]
```

The eight workflows share Python services. They are user-directed workflows, not autonomous agents that execute marketing spend, contact customers or automatically orchestrate one another. Agent 8 can compare with the last Agent 7 plan when comparable reporting conditions are established.

## Technology

- Python 3.14 (locally tested with 3.14.5)
- Streamlit interface; Pandas and Plotly for analytics
- Groq-hosted GPT-OSS models for generation and evidence review
- Optional local Ollama fallback using Qwen for ordinary generation on a configured laptop
- Google News RSS via Requests and Feedparser; dated, source-linked company profiles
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

Deployment and cloud smoke testing are separate from the verified local tests; do not present a hosted version as working until it has been tested.

## Try the demo — original CynLr robotics case study

1. Open **Brand & Market Intelligence** and request a 30-day research report about brand positioning and marketing opportunities in Indian industrial robotics. Check the research scope, sources, and review status before relying on claims.
2. Open **Budget & ROI Planning**, choose `B2B complex sale`, and model a 90-day plan with INR 300,000 budget, 5% lead-to-customer rate, INR 300,000 attributed revenue per customer and 40% gross margin. With the tested default channel allocation and CPLs, the illustrative base case has 64.86 expected leads, 3.24 expected customers, 29.71% estimated contribution ROI and three whole break-even customers.
3. Open **Performance Analytics** and select **Synthetic demonstration data**. The default eight-channel example records INR 123,000 spend, 131 leads, 61 qualified leads, six acquired customers and INR 760,000 attributed revenue. At 40% assumed gross margin, estimated contribution ROI is 147.15%.
4. For an uploaded CSV, use the included interface template, historical dates and permission-approved aggregate data. Future dates are intentionally rejected for historical uploads.

The numbers above are fictional demonstration or forecast inputs and outputs. They are not real CynLr metrics, achieved business outcomes or guaranteed financial results.

## Reliability, evidence and responsible use

- Source IDs and citations are checked against collected headlines and curated background. AI evidence review is not independent source verification; incomplete or risky output is replaced by a controlled draft or withheld.
- Public headlines can be incomplete or duplicated. Company statements are attributed as manufacturer descriptions rather than verified technical performance.
- Agent 4 limits factual product claims to a reviewed catalogue, generates hypothetical scenarios explicitly and requires technical/marketing approval.
- Agents 7 and 8 use deterministic Python calculations. The optional AI strategy selector receives vetted option IDs, context and qualitative signals, rather than raw CSV rows, company names or exact financial amounts.
- Missing observations and zero denominators are handled explicitly; ROAS is paid-ad-specific, and attribution must be consistent.
- Do not enter confidential business information, personal data or credentials. Research and content prompts may be transmitted to the configured cloud model provider, and search queries may be transmitted to the news service. Use only public inputs or authorized aggregated demonstration data.
- No automatic publishing, external campaign execution, CRM integration, verified revenue attribution or unrestricted AI action is implemented. Human approval is required.

## Local regression tests

The following scripts are included. They exercise calculation logic, constraints, fallback behavior, source handling and PDF exports using synthetic or mocked inputs.

```bash
python test_agent4_editorial.py
python test_agent4_quality.py
python test_day2_planning.py
python test_day3_metrics.py
python test_day4_integration.py
python test_intelligence_completion.py
python test_strategy.py
```

Offline tests do not establish that source claims, live AI providers or cloud hosting will always work. The locally tested application also underwent selected live AI and report-generation checks.

## Reuse beyond robotics

RADAR is designed for complex B2B marketing, including industrial technology, enterprise software, cybersecurity, medical technology and business financial services. CynLr is the original industrial robotics case study, not the platform identity. Different sectors have not all been independently tested.

- Agent 1: enter the research topic and news keywords for the new market.
- Agents 2–3: enter the new company, comparison company, industry, geography and marketing objective as applicable.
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

## Author

**Moumita Gain** — marketing, branding, business strategy and AI application development.

Portfolio: [moumitagain-agenticai](https://github.com/moumitagain-agenticai)

Company names are used for an educational case study. The bundled DM Sans and Lato fonts have their own SIL Open Font License notices in `services/fonts/`. No additional software license is implied by this README.
