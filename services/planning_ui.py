"""New Streamlit tabs only; existing tabs and report state stay unchanged."""
import streamlit as st
from agents.gtm_strategy import analyze_gtm
from agents.campaign_planning import analyze_campaign
from services.planning_baselines import CHANNELS
from services.planning_pdf import generate_planning_pdf
from services.web_research_service import RESEARCH_MODES,run_research_workflow

def _render(kind,research_mode=RESEARCH_MODES[0],web_cache=None):
    if web_cache is None: web_cache=st.session_state.setdefault("radar_public_web_cache",{})
    gtm=kind=="gtm"
    title="GTM Strategy" if gtm else "Campaign Planning"
    prefix="radar_day2_"+kind
    st.subheader(title+" Agent")
    st.caption("Proposed market entry and commercial strategy" if gtm else "Turn your commercial objective into an integrated, measurable campaign")
    with st.form(prefix+"_form"):
        company=st.text_input("Company name",value="CynLr",max_chars=350,key=prefix+"_company")
        offer=st.text_input("Product or offer",value="CLX1 vision stack and CyRo",max_chars=350,key=prefix+"_offer")
        market=st.text_input("Industry and geography",value="Industrial robotics in India",max_chars=350,key=prefix+"_market")
        audience=st.text_input("Target customer segment / audience",value="Automotive component and electronics manufacturers",max_chars=350,key=prefix+"_audience")
        objective=st.text_area("Commercial objective",value="Generate qualified pilot opportunities through problem-led discovery and technical evaluation",max_chars=350,key=prefix+"_objective")
        reporting=st.selectbox("News reporting period (days)",[30,60,90,180],key=prefix+"_period")
        duration=90
        channels=None
        if not gtm:
            duration=st.selectbox("Campaign duration (days)",[30,60,90],index=2,key=prefix+"_duration")
            channels=st.multiselect("Campaign channels",[c for c in CHANNELS],default=["LinkedIn","Email","Website","Direct sales"],key=prefix+"_channels")
        use_ai=st.checkbox("Use AI synthesis and evidence review",value=True,key=prefix+"_ai",
                           help="If unavailable, show a clearly labeled proposed planning draft. Uncheck to avoid model calls.")
        submitted=st.form_submit_button("Generate "+title)
    result_key=prefix+"_result"
    if submitted:
        # Clear previous result before trying the new brief.
        st.session_state.pop(result_key,None)
        with st.spinner("Collecting evidence and preparing "+title.lower()+"..."):
            try:
                if gtm:
                    result=run_research_workflow(web_cache,research_mode,analyze_gtm,company,offer,market,audience,objective,reporting,use_ai,web_research=use_ai)
                else:
                    result=run_research_workflow(web_cache,research_mode,analyze_campaign,company,offer,market,audience,objective,reporting,duration,channels,use_ai,web_research=use_ai)
                if result["errors"]:
                    for err in result["errors"]:
                        st.error(err)
                else:
                    saved=dict(result,pdf=None)
                    try:
                        saved["pdf"]=generate_planning_pdf(title+" Report",result["report"])
                    except Exception:
                        st.warning("PDF generation failed. The text report is available.")
                    st.session_state[result_key]=saved
            except Exception:
                st.error("The planning workflow could not complete. Review your inputs or retry. No previous report is shown.")
    saved=st.session_state.get(result_key)
    if saved:
        st.subheader(title+" Report")
        st.caption("Generated from the last submitted brief; submit again to update.")
        if saved["status"]=="Controlled planning draft":
            st.warning("Controlled planning draft. Independent confirmation needed before use.")
        else:
            st.info("AI-reviewed draft. Independent verification and human approval are still required.")
        st.markdown(saved["report"])
        filename="RADAR_"+("GTM_Strategy" if gtm else "Campaign_Planning")
        if saved["pdf"]:
            st.download_button("Download PDF Report",saved["pdf"],filename+".pdf",mime="application/pdf",key=prefix+"_pdf")
        st.download_button("Download Text Report",saved["report"],filename+".txt",mime="text/plain",key=prefix+"_txt")

def render_gtm_tab(research_mode=RESEARCH_MODES[0],web_cache=None):
    _render("gtm",research_mode,web_cache)

def render_campaign_tab(research_mode=RESEARCH_MODES[0],web_cache=None):
    _render("campaign",research_mode,web_cache)
