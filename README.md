# RADAR
**AI Marketing & Growth Intelligence**

An eight-agent decision-support platform for B2B marketing teams.

Developed by **Moumita Gain** as an independent portfolio project, RADAR brings market research, commercial strategy, campaign planning and marketing analytics into one application.

**Initial case study:** Industrial robotics (CynLr). Designed to be adapted for other B2B industries.

## Why RADAR?

Marketing teams often work across separate research, planning and reporting tools. RADAR brings these tasks together so marketers can:

- Understand markets, competitors and buying committees.
- Plan positioning, go-to-market and integrated campaigns.
- Model channel budgets, projected returns and break-even.
- Analyze campaign data and identify opportunities for improvement.

## How it works

```mermaid
flowchart TD
    A["Business brief or CSV data"] --> B["RADAR dashboard"]
    B --> C["Choose one of eight agents"]
    C --> D["Analysis and quality checks"]
    D --> E["Insights, strategies, charts and PDF reports"]
    classDef input fill:#EAF4EE,stroke:#28734B,color:#173C2A
    classDef core fill:#D8F0E2,stroke:#28734B,color:#173C2A
    class A,E input
    class B,C,D core
```

The selected agent uses the appropriate shared services: public news and reviewed company evidence, AI assistance, or Python calculations. The eight agents are user-directed workflows; they do not automatically execute campaigns, spend budgets or contact customers.

## Eight agents

| Agent | What it does |
| --- | --- |
| **1. Brand & Market Intelligence** | Market trends, positioning, target segments and opportunities. |
| **2. Competitor Intelligence** | Competitor comparisons, SWOT and differentiation. |
| **3. Stakeholder & Channel Strategy** | Buyer roles, messaging, marketing channels and engagement. |
| **4. Technical Content Marketing** | Blogs, LinkedIn posts, emails, brochures, sales one-pagers and explainers using reviewed claims. |
| **5. Go-to-Market (GTM) Strategy** | Ideal customer profile, positioning, sales alignment and 90-day action plans. |
| **6. Campaign Planning** | Audience, channel mix, account-based marketing, calendar and KPIs. |
| **7. Budget & ROI Planning** | Budget allocation, acquisition costs, projected returns and break-even. |
| **8. Performance Analytics** | CSV-based performance measurement, plan comparisons and optimization actions. |

## Try the project

| Demonstration | What to try |
| --- | --- |
| **Market research** | Analyze brand positioning and opportunities in Indian industrial robotics. |
| **Budget planning** | Model a 90-day INR 300,000 marketing budget under the supplied example assumptions. |
| **Performance analytics** | Select synthetic demonstration data to explore channel performance and ROI. |

The supplied example data and forecast results are fictional, not actual CynLr results or guaranteed business outcomes. Uploaded data must be authorized, aggregated and cover historical dates.

**Live application:** Deployment and online testing are pending.

## Designed for B2B

RADAR's company, offer, industry, audience and marketing objective can be edited in the relevant agents. Its intended use cases include industrial technology, enterprise software, cybersecurity, medical technology and business financial services.

The current technical-content claim catalogue supports reviewed robotics topics only. New technical claims require a reviewed evidence catalogue. Other industries require testing and domain-specific assumptions; no universal industry validation is claimed.

## Technology

| Technology | Purpose |
| --- | --- |
| Python 3.14 | Agent workflows, validation and calculations |
| Streamlit | Interactive dashboard |
| Groq + GPT-OSS | Cloud AI generation and evidence review |
| Ollama + Qwen | Optional local fallback for ordinary generation |
| Google News RSS + curated sources | Market and company evidence |
| Pandas + Plotly | Data analysis and visualizations |
| ReportLab + Markdown PDF | Downloadable reports |

## Reliability and responsible AI

- Research reports check source references and label their review status. AI review is not independent fact verification.
- Technical product claims are restricted to reviewed evidence; drafts require human approval.
- Budget and performance figures are calculated in Python, not invented by an AI model. Optional AI strategy suggestions use approved choices rather than raw financial records.
- Do not provide confidential company information, personal information or credentials. Public research queries and relevant prompts may be sent to external services.
- No automatic campaign publishing, CRM integration or marketing expenditure is implemented.

<details>
<summary><strong>Developer setup and deployment</strong></summary>

### Run locally

Use Python 3.14 (locally tested with 3.14.5). Clone or download the repository, then run the following in its folder.

Windows CMD:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
copy .env.example .env
python -m streamlit run app.py
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -m streamlit run app.py
```

Add your own `GROQ_API_KEY` to the local `.env` for cloud AI. Never commit this file. Optional local Ollama requires the model in `config.py` (currently `qwen2.5:1.5b`).

### Cloud deployment

Target: Streamlit Community Cloud. Use branch `main`, entry file `app.py` and Python 3.14 if available. Dependencies are specified in `requirements.txt` and Linux fonts in `packages.txt`.

Store `GROQ_API_KEY` in Streamlit's app secrets, never in GitHub. Restrict demo access before using a personal key. Hosted RADAR cannot access the laptop's local Ollama server. Free-tier availability and model quotas may affect results.

### Tests

The repository includes seven offline regression scripts (`test_*.py`) covering evidence handling, content, planning, metrics, strategy and PDF exports. They use synthetic or mocked inputs; passing these tests does not establish live-provider or cloud-host reliability.

### Repository structure

```text
app.py              Streamlit application
config.py           Model configuration
agents/             Eight marketing workflows
services/           Shared AI, evidence, data and report services
test_*.py           Offline regression scripts
requirements.txt    Python dependencies
packages.txt        Linux font dependencies
.env.example        Empty credential template
.gitignore          Keeps secrets and local files out of Git
```

</details>

## Author

**Moumita Gain** — Marketing, Brand Strategy, Business Strategy & AI Application Development

[GitHub portfolio](https://github.com/moumitagain-agenticai)

RADAR is an independent educational portfolio project, not an official CynLr application or an employer-commissioned system. The bundled DM Sans and Lato fonts retain their own SIL Open Font License notices in `services/fonts/`. No additional software license is granted by this README.
