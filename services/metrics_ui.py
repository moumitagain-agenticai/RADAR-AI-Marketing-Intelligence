"""Streamlit pages for Agents 7 and 8. No modifications to existing agent modules."""
from datetime import date, timedelta
from decimal import Decimal
import pandas as pd
import streamlit as st
from services.marketing_metrics import CHANNELS,CURRENCIES,FIELDS,default_plan_rows,sample_csv
from services.metrics_strategy import strategic_review,CONTEXTS
from services.metrics_reports import fmt,build_budget_report,build_performance_report
from services.metrics_pdf import generate_metrics_pdf
from agents.budget_roi import analyze_budget_roi
from agents.performance_analytics import analyze_performance

PLAN_KEY="radar_day3_budget_result"
PERF_KEY="radar_day3_performance_result"

def display_df(rows,columns):
    data=[{label:(float(r[key]) if isinstance(r.get(key),Decimal) else r.get(key))
           for key,label in columns} for r in rows]
    st.dataframe(pd.DataFrame(data),width='stretch',hide_index=True)

def bar(rows,category,value,title,cur,key):
    df=pd.DataFrame([{"Category":r[category],"Value":float(r[value])} for r in rows if r.get(value) is not None])
    if df.empty:
        st.info(title+": no data available.")
        return
    st.markdown("**"+title+"**")
    try:
        import plotly.express as px
        fig=px.bar(df,x="Category",y="Value",color_discrete_sequence=["#24815D"],labels={"Value":cur,"Category":""})
        fig.update_layout(margin=dict(l=8,r=8,t=8,b=10),height=300)
        st.plotly_chart(fig,width='stretch',key=key)
    except ImportError:
        st.bar_chart(df.set_index("Category")["Value"])

def trend(rows,cur):
    # Show observation dates only: no invented zero rows or interpolated daily activity.
    df=pd.DataFrame([{"Date":r["date"],"Spend":float(r["spend"]),"Attributed revenue":float(r["revenue"])} for r in rows])
    st.markdown("**Spend and attributed revenue by recorded date**")
    try:
        import plotly.express as px
        long=df.melt(id_vars="Date",var_name="Metric",value_name=cur)
        fig=px.scatter(long,x="Date",y=cur,color="Metric",color_discrete_sequence=["#24815D","#3269AA"])
        fig.update_traces(marker=dict(size=9))
        fig.update_layout(margin=dict(l=8,r=8,t=8,b=10),height=310)
        st.plotly_chart(fig,width='stretch',key="radar_day3_trend")
    except ImportError:
        st.bar_chart(df.set_index("Date"))
    st.caption("Only dates present in the selected CSV are plotted; missing dates are not inferred.")

def exports(key,title,result,recs,report,rows,demo):
    st.markdown(report)
    try:
        display_title="Budget & ROI Planning" if key=="radar_budget" else "Performance Analytics"
        pdf=generate_metrics_pdf(display_title,report,rows,result["currency"],demo=demo,result=result)
        st.download_button("Download PDF Report",pdf,title.replace(" ","_")+".pdf","application/pdf",key=key+"_pdf")
    except Exception:
        st.warning("PDF could not be rendered; the calculated text report is still available.")
    st.download_button("Download Text Report",report,title.replace(" ","_")+".txt","text/plain",key=key+"_txt")

def render_budget_tab():
    st.subheader("Budget & ROI Planning Agent")
    st.caption("Model marketing allocations, sensitivity scenarios and break-even using your own assumptions.")
    st.warning("All default numbers are illustrative. They are NOT CynLr's budget, prices or historical performance.")
    st.caption("Enter channel budget shares totalling 100%. Set unselected channels to 0%. Paid-only ROAS covers Paid search, Paid social and Display ads; blended channels are not treated as paid media.")
    with st.form("radar_day3_budget_form"):
        c1,c2,c3=st.columns(3)
        company=c1.text_input("Company name",value="CynLr",max_chars=100)
        currency=c2.selectbox("Currency",CURRENCIES)
        start=c3.date_input("Plan start date",value=date.today())
        c1,c2=st.columns(2)
        duration=c1.selectbox("Planning duration (days)",[30,60,90],index=2)
        budget=c2.number_input("Total marketing budget (selected currency)",min_value=1.0,max_value=100000000000.0,value=300000.0,step=10000.0)
        c1,c2,c3=st.columns(3)
        rate=c1.number_input("Assumed lead-to-customer conversion (%)",min_value=0.0,max_value=100.0,value=5.0,step=0.5)
        value=c2.number_input("Assumed attributed revenue per acquired customer",min_value=0.0,max_value=100000000000.0,value=300000.0,step=10000.0)
        margin=c3.number_input("Assumed gross margin (%)",min_value=0.0,max_value=100.0,value=40.0,step=1.0)
        st.markdown("**Budget allocation and estimated cost per lead**")
        df=pd.DataFrame(default_plan_rows()).astype({"share_pct":"float64","cpl":"float64"})
        edited=st.data_editor(df,disabled=["channel"],hide_index=True,width='stretch',num_rows="fixed",key="radar_day3_alloc",
                              column_config={"channel":"Channel","share_pct":st.column_config.NumberColumn("Budget share (%)",min_value=0.0,max_value=100.0,step=0.5),
                                             "cpl":st.column_config.NumberColumn("Estimated CPL",min_value=0.0,step=100.0)})
        context=st.selectbox("Marketing context",CONTEXTS,key="radar_budget_context")
        ai=st.checkbox("Optional: AI selects vetted strategy actions",value=False,
                       help="Only context categories, qualitative signals and approved option IDs are sent. No names, amounts or raw rows. Invalid output is rejected.")
        submitted=st.form_submit_button("Generate Budget & ROI Plan")
    if submitted:
        st.session_state.pop(PLAN_KEY,None)
        st.session_state.pop(PERF_KEY,None)  # old comparison must not outlive an edited plan.
        try:
            result=analyze_budget_roi(company,currency,start.isoformat(),duration,budget,edited.to_dict("records"),rate,value,margin)
            recs={"strategy":strategic_review(result,context,ai)}
            st.session_state[PLAN_KEY]=(result,recs,build_budget_report(result,recs))
        except ValueError as exc:
            st.error(str(exc))
    saved=st.session_state.get(PLAN_KEY)
    if saved:
        p,recs,report=saved;cur=p["currency"]
        base=next(s for s in p["scenarios"] if s["name"]=="Base")
        st.subheader("Budget model")
        st.caption("Last submitted assumptions only. Generate again after changing inputs.")
        cards=st.columns(4)
        for x,(label,k,kind) in zip(cards,[("Budget","spend","money"),("Expected leads","leads","number"),("Expected customers","customers","number"),("Est. marketing ROI","marketing_roi","pct")]):
            x.metric(label,fmt(base[k],kind,cur))
        bar(p["allocations"],"channel","spend","Channel budget allocation",cur,"radar_budget_bar")
        bar(p["scenarios"],"name","revenue","Projected attributed revenue by scenario",cur,"radar_scenario_bar")
        bar(p["scenarios"],"name","marketing_roi","Estimated marketing ROI by scenario","%", "radar_budget_roi_bar")
        st.info("Agent 8 can compare against this base plan in the current session when you confirm the same company, currency, dates, gross margin and scope.")
        exports("radar_budget","RADAR_Budget_ROI",p,recs,report,p["allocations"],True)

def render_performance_tab():
    st.subheader("Performance Analytics Agent")
    st.caption("Analyze aggregated campaign observations. No raw rows are sent to a model or saved to disk by this feature.")
    mode=st.radio("Data source",["Synthetic demonstration data","Upload your CSV"],key="radar_perf_source",horizontal=True)
    is_demo=mode.startswith("Synthetic")
    saved_plan=st.session_state.get(PLAN_KEY)
    plan=saved_plan[0] if saved_plan else None
    default_start=date.fromisoformat(plan["start"]) if plan and is_demo else date.today()-timedelta(days=89)
    default_end=date.fromisoformat(plan["end"]) if plan and is_demo else date.today()
    if is_demo:
        st.warning("Synthetic demonstration only. All observations are fictional and do not represent CynLr results.")
    else:
        st.info("Use permission-approved aggregated data, without names, emails or personal/customer identifiers. Uploaded figures are not independently verified.")
    st.caption("CSV headings must match the template exactly. Use one currency and unique date/channel rows; amounts and counts are non-negative. For unknown impressions/clicks or ad values leave the field blank, not 0. Enter both ad fields or neither. Use supported channel names.")
    st.caption("Channels: "+", ".join(CHANNELS))
    st.download_button("Download empty CSV template",",".join(FIELDS)+"\n","RADAR_Performance_Template.csv","text/csv",key="radar_empty_template")
    st.download_button("Download synthetic sample CSV",sample_csv(default_start.isoformat(),(default_end-default_start).days+1),
                       "RADAR_Performance_SYNTHETIC_SAMPLE.csv","text/csv",key="radar_demo_csv")
    with st.form("radar_perf_form"):
        c1,c2=st.columns(2)
        company=c1.text_input("Company name",value=plan["company"] if plan else "CynLr",max_chars=100,key="radar_perf_company")
        currency=c2.selectbox("Currency",CURRENCIES,index=CURRENCIES.index(plan["currency"]) if plan else 0,key="radar_perf_cur")
        c1,c2,c3=st.columns(3)
        start=c1.date_input("Reporting start date",value=default_start,key="radar_perf_start")
        end=c2.date_input("Reporting end date",value=default_end,key="radar_perf_end")
        margin=c3.number_input("Assumed gross margin (%)",min_value=0.0,max_value=100.0,value=float(plan["gross_margin"]) if plan else 40.0,step=1.0,key="radar_perf_margin")
        uploaded=None if is_demo else st.file_uploader("Upload aggregated performance CSV",type=["csv"],key="radar_perf_file")
        compare=st.checkbox("Compare with last Agent 7 base plan",value=False,disabled=plan is None)
        confirmed=st.checkbox("I confirm identical reporting dates, campaign scope, attribution definitions and complete period coverage for the comparison",value=False,disabled=plan is None)
        context=st.selectbox("Marketing context",CONTEXTS,key="radar_perf_context")
        ai=st.checkbox("Optional: AI selects vetted strategy actions",value=False,
                       help="Only context categories, qualitative signals and approved option IDs are sent, never raw uploaded data. Invalid output is rejected.")
        submitted=st.form_submit_button("Generate Performance Analytics")
    if submitted:
        st.session_state.pop(PERF_KEY,None)
        try:
            if end<start or (end-start).days>365: raise ValueError("Use a reporting period of 1–366 calendar days.")
            if not is_demo and uploaded is None: raise ValueError("Upload a CSV using the supplied template.")
            content=sample_csv(start.isoformat(),(end-start).days+1) if is_demo else uploaded.getvalue()
            result=analyze_performance(company,currency,content,margin,"demo" if is_demo else "uploaded",
                                      start.isoformat(),end.isoformat(),confirmed,plan,compare)
            recs={"strategy":strategic_review(result,context,ai)}
            st.session_state[PERF_KEY]=(result,recs,build_performance_report(result,recs))
        except ValueError as exc:
            st.error(str(exc))
    saved=st.session_state.get(PERF_KEY)
    if saved:
        p,recs,report=saved
        if (p["source_mode"]=="demo")!=is_demo:
            st.info("Data mode changed. Generate a fresh report to view results.")
            return
        t=p["totals"];cur=p["currency"]
        st.subheader("Performance dashboard")
        st.caption("Last submitted dataset and assumptions. Re-generate after changes.")
        cs=st.columns(4)
        for x,(label,k,kind) in zip(cs,[("Spend","spend","money"),("Leads","leads","count"),("Attributed revenue","revenue","money"),("Est. marketing ROI","marketing_roi","pct")]):
            x.metric(label,fmt(t[k],kind,cur))
        bar(p["channels"],"channel","spend","Marketing spend by channel",cur,"radar_perf_spend")
        bar(p["channels"],"channel","leads","Recorded leads by channel","Leads","radar_perf_leads")
        bar(p["channels"],"channel","marketing_roi","Estimated contribution ROI by channel","%","radar_perf_roi")
        bar([{"stage":label,"count":t[k]} for label,k in [("Leads","leads"),("Qualified leads","qualified_leads"),("Acquired customers","customers")]],"stage","count","Recorded stage volumes","Count","radar_perf_stages")
        st.caption("Period counts are not a tracked acquisition funnel or cohort conversion.")
        trend(p["trends"],cur)
        if p["comparisons"]:
            st.markdown("**Base plan versus recorded results**")
            display_df(p["comparisons"],[("metric","Metric"),("planned","Plan"),("observed","Observed"),("delta","Variance")])
        exports("radar_performance","RADAR_Performance_Analytics",p,recs,report,p["channels"],p["source_mode"]=="demo")
