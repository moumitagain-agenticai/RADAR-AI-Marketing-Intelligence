import streamlit as st

from agents.market_intelligence import analyze_market
from agents.competitor_intelligence import analyze_competitor, analyze_discovery
from agents.stakeholder_channel import analyze_stakeholder_channel
from agents.technical_content import analyze_technical_content, CONTENT_FORMATS
from services.pdf_service import format_report
from services.intelligence_display import format_intelligence_display, report_mode, generate_intelligence_pdf
from services.content_pdf import generate_content_pdf
from services.professional_pdf import generate_pdf
from services.web_research_service import RESEARCH_MODES, run_research_workflow


st.set_page_config(
    page_title="RADAR",
    layout="wide"
)

st.title("RADAR")
st.subheader("AI Marketing & Growth Intelligence")
st.caption("B2B marketing intelligence and strategic decision support. CynLr is the original robotics case study; edit the company and market inputs for your own business.")

web_cache=st.session_state.setdefault("radar_public_web_cache",{})
def research_run(fn,*args,**kwargs):
    return run_research_workflow(web_cache,RESEARCH_MODES[0],fn,*args,**kwargs)



def save_report(key, title, report):
    import re

    report = re.sub(
        r"[ \t]*<br[ \t]*/?>[ \t]*(?:•[ \t]*)?",
        " • ",
        report,
        flags=re.IGNORECASE
    )
    review_mode = report_mode(report)
    report = format_report(format_intelligence_display(report))
    st.session_state[key] = {
        "report": report,
        "pdf": None
    }

    try:
        pdf_report = report.replace(
            "<", "&lt;"
        ).replace("![", "!&#91;")

        st.session_state[key]["pdf"] = generate_intelligence_pdf(
            title,
            pdf_report,
            review_mode
        )

    except Exception:
        st.warning(
            "PDF generation failed. Text report is available."
        )


def display_report(key, title, filename):

    result = st.session_state.get(key)

    if result is not None:

        st.subheader(title)

        st.markdown(result["report"])

        if result["pdf"] is not None:

            st.download_button(
                label="Download PDF Report",
                data=result["pdf"],
                file_name=filename + ".pdf",
                mime="application/pdf",
                key=key + "_pdf"
            )

        st.download_button(
            label="Download Text Report",
            data=result["report"],
            file_name=filename + ".txt",
            mime="text/plain",
            key=key + "_text"
        )


market_tab, competitor_tab, stakeholder_tab, content_tab, gtm_tab, campaign_tab, budget_tab, performance_tab = st.tabs([
    "Brand & Market Intelligence",
    "Competitor Intelligence",
    "Stakeholder & Channel Strategy",
    "Technical Content Marketing",
    "GTM Strategy",
    "Campaign Planning",
    "Budget & ROI Planning",
    "Performance Analytics"
])


with market_tab:

    st.header("Brand & Market Intelligence Agent")

    market_company = st.text_input("Company name", value="CynLr", key="market_company")
    market_industry = st.text_input("Product market / industry", value="Industrial robotics", key="market_industry")
    market_geo = st.text_input("Geography (optional)", value="India", key="market_geo")
    topic = st.text_area("Research topic / marketing objective")
    st.caption("RADAR searches company and industry news, broader background and relevant public webpages. Recent same-scope webpage evidence can be reused; AI availability is reported with results.")

    market_days = st.selectbox(
        "Select reporting period (days)",
        [7, 30, 90],
        index=1,
        key="market_days"
    )
    if st.button(
        "Generate Intelligence",
        key="market_button"
    ):

        if all(v.strip() for v in (topic, market_company, market_industry)):

            st.session_state["market_result"] = None

            with st.spinner("Analyzing market intelligence..."):

                try:
                    report = research_run(analyze_market,
                        topic.strip(),
                        max_age_days=market_days,
                        company=market_company.strip(), market=market_industry.strip(), geography=market_geo.strip(), web_research=True
                    )

                    save_report(
                        "market_result",
                        "Market Intelligence Report",
                        f"**Research topic:** {topic.strip()}\n\n"
                        + report
                    )

                except Exception as error:
                    st.error(
                        f"Report generation failed: "
                        f"{type(error).__name__}"
                    )

        else:
            st.warning("Please enter the company, product market and research topic.")

    display_report(
        "market_result",
        "Market Intelligence Report",
        "RADAR_Market_Report"
    )


with competitor_tab:

    st.header("Competitor Intelligence Agent")

    competitor_mode = st.radio("Research mode", ["Discover competitors", "Compare two companies"], key="competitor_mode")
    company = st.text_input("Company name", value="CynLr", key="competitor_company")
    competitor_market = st.text_input("Product market / industry", value="Industrial robotics", key="competitor_market")
    competitor_geo = st.text_input("Geography (optional)", value="India", key="competitor_geo")
    competitor = ""
    if competitor_mode == "Compare two companies":
        competitor = st.text_input("Comparison company name", key="comparison_company")
    else:
        st.caption("Searches news and public webpage evidence, when available, for existing suppliers and new launch/funding signals. Results are evidence-linked leads; direct competition requires validation.")
    competitor_days = st.selectbox("Recent reporting period (days)", [7, 30, 90], index=1, key="competitor_days")
    if st.button("Generate Competitor Intelligence", key="competitor_button"):
        if not company.strip() or not competitor_market.strip() or (competitor_mode == "Compare two companies" and not competitor.strip()):
            st.warning("Please enter the company, product market and comparison company if comparing.")
        elif competitor_mode == "Compare two companies" and company.strip().casefold() == competitor.strip().casefold():
            st.warning("Please enter two different companies.")
        else:
            st.session_state["competitor_result"] = None
            with st.spinner("Searching public evidence and analyzing competitors..."):
                try:
                    if competitor_mode == "Discover competitors":
                        report = research_run(analyze_discovery,company.strip(), competitor_market.strip(), competitor_geo.strip(), competitor_days, web_research=True)
                    else:
                        report = research_run(analyze_competitor,company.strip(), competitor.strip(), competitor_days, market=competitor_market.strip(), geography=competitor_geo.strip(), web_research=True)
                    save_report("competitor_result", "Competitor Intelligence Report", report)
                except Exception as error:
                    st.error(f"Report generation failed: {type(error).__name__}")

    display_report(
        "competitor_result",
        "Competitor Intelligence Report",
        "RADAR_Competitor_Report"
    )

with stakeholder_tab:

    st.header("Stakeholder & Channel Strategy Agent")

    stakeholder_company = st.text_input(
        "Enter company name",
        value="CynLr",
        key="stakeholder_company"
    )

    stakeholder_market = st.text_input(
        "Target industry and geography",
        value="Industrial robotics in India",
        key="stakeholder_market"
    )

    stakeholder_objective = st.text_area(
        "Marketing objective",
        value="Build qualified pilot opportunities through stakeholder engagement and direct and partner channels.",
        key="stakeholder_objective"
    )

    stakeholder_days = st.selectbox(
        "Select reporting period (days)",
        [7, 30, 90],
        index=1,
        key="stakeholder_days"
    )

    if st.button(
        "Generate Stakeholder & Channel Strategy",
        key="stakeholder_button"
    ):

        if not all(value.strip() for value in (
            stakeholder_company, stakeholder_market, stakeholder_objective
        )):
            st.warning("Please enter the company, target market and marketing objective.")

        else:

            st.session_state["stakeholder_result"] = None

            with st.spinner("Analyzing stakeholders and marketing channels..."):
                try:
                    report = research_run(analyze_stakeholder_channel,
                        stakeholder_company.strip(),
                        stakeholder_market.strip(),
                        stakeholder_objective.strip(),
                        max_age_days=stakeholder_days, web_research=True
                    )

                    save_report(
                        "stakeholder_result",
                        "Stakeholder & Channel Strategy Report",
                        report
                    )

                except Exception as error:
                    st.error(
                        f"Report generation failed: "
                        f"{type(error).__name__}"
                    )

    display_report(
        "stakeholder_result",
        "Stakeholder & Channel Strategy Report",
        "RADAR_Stakeholder_Channel_Report"
    )


with content_tab:

    st.header("Technical Content Marketing Agent")
    st.caption("Evidence-backed content requires reviewed company and product information. The current catalogue covers selected robotics topics; additional topics need a reviewed claim catalogue.")

    content_company = st.text_input(
        "Enter company name",
        value="CynLr",
        key="content_company"
    )

    content_audience = st.text_input(
        "Target audience",
        value="Manufacturing plant heads and automation engineers",
        key="content_audience"
    )

    content_topic = st.text_area(
        "Enter content topic and objective",
        value="Explain CynLr's Object Intelligence and CLX1 vision stack in the context of flexible factory automation. Encourage qualified technical discussions without unverified performance claims.",
        key="content_topic"
    )

    content_format = st.selectbox(
        "Select content format",
        CONTENT_FORMATS,
        index=0,
        key="content_format"
    )

    content_days = st.selectbox(
        "Select news reporting period (days)",
        [7, 30, 90],
        index=1,
        key="content_days"
    )

    selection = (
        content_company.strip(), content_audience.strip(), content_topic.strip(),
        content_format, content_days
    )
    content_filename = "RADAR_" + content_format.replace(" ", "_").replace("-", "_")

    if st.button(
        f"Generate {content_format}",
        key="content_button"
    ):
        st.session_state["content_quality_result"] = None
        st.session_state.pop("content_quality_selection", None)
        if not all(value.strip() for value in (
            content_company, content_audience, content_topic
        )):
            st.warning("Please enter the company, audience and content topic.")
        else:
            with st.spinner("Selecting a content strategy and preparing the draft..."):
                try:
                    result = analyze_technical_content(
                        content_company.strip(), content_audience.strip(),
                        content_topic.strip(), content_format,
                        max_age_days=content_days
                    )
                    if result["error"]:
                        st.warning(result["error"])
                    else:
                        result["draft_pdf"] = None
                        result["review_pdf"] = None
                        if result["blocks"]:
                            try:
                                result["draft_pdf"] = generate_content_pdf(result)
                            except Exception:
                                st.warning("Draft PDF could not be generated. Clean text is available.")
                        try:
                            result["review_pdf"] = generate_pdf(
                                f"{content_format} - Internal Verification",
                                result["review"].replace("<", "&lt;").replace("![", "!&#91;")
                            )
                        except Exception:
                            st.warning("Review PDF could not be generated. Review text is available.")
                        st.session_state["content_quality_result"] = result
                        st.session_state["content_quality_selection"] = selection
                except Exception as error:
                    st.error(f"Content generation failed: {type(error).__name__}")

    result = st.session_state.get("content_quality_result")
    if result and st.session_state.get("content_quality_selection") == selection:
        st.info(result["status"])
        if result["blocks"]:
            st.subheader(content_format + " - Marketing Draft")
            st.caption("Internal draft: marketing and technical approval required before use.")
            st.caption("Editorial focus: " + result["focus"])
            st.markdown(result["draft"])
            if result["draft_pdf"] is not None:
                st.download_button(
                    label="Download Marketing Draft (PDF)",
                    data=result["draft_pdf"],
                    file_name=content_filename + "_DRAFT.pdf",
                    mime="application/pdf",
                    key="content_quality_draft_pdf"
                )
            st.download_button(
                label="Download Clean Marketing Copy (TXT)",
                data=result["text"],
                file_name=content_filename + "_DRAFT.txt",
                mime="text/plain",
                key="content_quality_draft_text"
            )
        else:
            st.warning("No marketing draft was created because the evidence or topic needs review.")
        with st.expander("Internal Verification Report - evidence, quality checks and approval"):
            st.markdown(result["review"])
            if result["review_pdf"] is not None:
                st.download_button(
                    label="Download Verification Report (PDF)",
                    data=result["review_pdf"],
                    file_name=content_filename + "_Verification.pdf",
                    mime="application/pdf",
                    key="content_quality_review_pdf"
                )
            st.download_button(
                label="Download Verification Report (TXT)",
                data=result["review"],
                file_name=content_filename + "_Verification.txt",
                mime="text/plain",
                key="content_quality_review_text"
            )
    else:
        st.info(f"Selected format: {content_format}. Generate a new draft for these inputs.")

# RADAR Day 2 - existing Agents 1-4 remain unchanged.
from services.planning_ui import render_gtm_tab, render_campaign_tab

with gtm_tab:
    render_gtm_tab(RESEARCH_MODES[0],web_cache)

with campaign_tab:
    render_campaign_tab(RESEARCH_MODES[0],web_cache)

# RADAR Day 3 - deterministic marketing metrics
from services.metrics_ui import render_budget_tab, render_performance_tab

with budget_tab:
    render_budget_tab()

with performance_tab:
    render_performance_tab()
