"""RetireQuant V3 | Interactive educational research dashboard."""
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st
from dashboard_data import (
    ROOT,RESULTS,NAMES,SHORT_NAMES,COLORS,STRATEGIES,SCENARIOS,
    load_saved,metrics_table,depletion_frame,bands_frame,fixed_scenario,sensitivity_frame,experiment,
)

st.set_page_config(page_title="RetireQuant | Research dashboard", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
[data-testid="stAppViewContainer"] .block-container{padding-top:2rem;padding-bottom:2rem;max-width:1320px}
[data-testid="stSidebar"]{border-right:1px solid #dbe5ea}
[data-testid="stMetric"]{background:#fff;border:1px solid #dbe5eb;border-radius:10px;padding:14px 15px}
[data-testid="stMetricLabel"]{font-weight:600}
[data-testid="stMetricValue"]{font-size:1.85rem}
.rq-eyebrow{font-size:.75rem;font-weight:700;letter-spacing:.15em;color:#0d766e;text-transform:uppercase}
.rq-header{background:linear-gradient(115deg,#133849,#23515c);padding:22px 26px;border-radius:12px;color:#fff;margin:0 0 20px}
.rq-header h1{color:white;margin:0;padding:0;letter-spacing:-.045em;font-size:2.25rem}
.rq-header p{color:#d9edf0;margin:8px 0 0;max-width:800px}
.rq-header .rq-eyebrow{color:#99e0d5}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def saved():
    return load_saved()

B,S,F,A,V2=saved()

@st.cache_data(show_spinner=False,max_entries=8)
def run_exp(**kwargs):
    return experiment(**kwargs)

def color_encoding(strategies=STRATEGIES):
    labels=[SHORT_NAMES[k] for k in strategies]
    return alt.Color('Strategy:N',sort=labels,scale=alt.Scale(domain=labels,range=[COLORS[k] for k in strategies]),
        legend=alt.Legend(orient='bottom',title=None,labelLimit=230))

def line(data, y, title=None, strategies=STRATEGIES, ytitle=None, percent=False):
    return alt.Chart(data).mark_line(strokeWidth=2.8,point=False).encode(
        x=alt.X('Year:Q',title='Year',axis=alt.Axis(tickMinStep=1,format='d')),
        y=alt.Y(f'{y}:Q',title=ytitle or y,scale=alt.Scale(domain=[0,100]) if percent else alt.Scale(zero=True)),
        color=color_encoding(strategies),
        tooltip=['Strategy:N',alt.Tooltip('Year:Q',format='d'),alt.Tooltip(f'{y}:Q',format=',.2f')]
    ).properties(height=300,**({'title':title} if title else {})).interactive()

def bar(data, metric, strategies=STRATEGIES, axis=None):
    return alt.Chart(data).mark_bar(cornerRadiusEnd=4).encode(
        y=alt.Y('Strategy:N',title=None,sort=[SHORT_NAMES[k] for k in strategies]),
        x=alt.X(f'{metric}:Q',title=axis or metric,scale=alt.Scale(domain=[0,100]) if '%' in metric else alt.Scale(zero=True)),
        color=alt.Color('Strategy:N',scale=alt.Scale(domain=[SHORT_NAMES[k] for k in strategies],range=[COLORS[k] for k in strategies]),legend=None),
        tooltip=['Strategy:N',alt.Tooltip(f'{metric}:Q',format=',.2f')]
    ).properties(height=190)

def range_chart(data):
    band=alt.Chart(data).mark_area(opacity=.22,color="#0D8179").encode(
        x=alt.X('Year:Q',title='Year',axis=alt.Axis(tickMinStep=1,format='d')),
        y=alt.Y('P5:Q',title='Real balance (₹ lakh)',scale=alt.Scale(zero=True)),y2='P95:Q',
        tooltip=['Strategy:N','Year:Q',alt.Tooltip('P5:Q',format=',.2f'),alt.Tooltip('P95:Q',format=',.2f')])
    median=alt.Chart(data).mark_line(strokeWidth=3,color="#0D8179").encode(
        x='Year:Q',y='Median:Q',tooltip=['Strategy:N','Year:Q',alt.Tooltip('Median:Q',format=',.2f')])
    return (band+median).properties(height=300).interactive()

def fmt_table(df, percentages=(), money=()):
    formatters={**{c:'{:.2f}%' for c in percentages},**{c:'{:,.2f}' for c in money}}
    return df.style.format(formatters,na_rep='—')

def download_csv(label,frame,name,key):
    st.download_button(label,frame.to_csv(index=False).encode('utf-8'),file_name=name,mime='text/csv',key=key)

def file_download(label,path,mime,key):
    st.download_button(label,path.read_bytes(),file_name=path.name,mime=mime,key=key)

st.sidebar.markdown("### RetireQuant")
st.sidebar.caption("V3 · Quantitative research")
page=st.sidebar.radio("Explore",["Overview","Fixed scenarios","Monte Carlo","Sensitivity","Research laboratory","Methodology & files"],label_visibility="collapsed")
st.sidebar.divider()
st.sidebar.markdown("**Published study settings**")
st.sidebar.markdown("₹2 crore initial corpus  \n₹10 lakh starting annual expense  \n10,000 synthetic paths  \n30-year baseline")
st.sidebar.caption("Educational use only • No personal financial data")
st.markdown('<div class="rq-header"><div class="rq-eyebrow">Retirement simulation • V3</div><h1>RetireQuant</h1><p>Explore hypothetical withdrawal strategies and the uncertainty behind their simulated outcomes.</p></div>',unsafe_allow_html=True)
st.caption("Research model, not a financial plan or a prediction. All modelled currency values are in Indian rupees.")

if page=="Overview":
    with st.expander("Watch the RetireQuant Dashboard Walkthrough"):
        st.video("RetireQuant_Explainer.mp4")
        st.caption("A beginner-friendly explanation of the dashboard, financial terms and research findings.")
    with open("Project Showcase.pdf", "rb") as pdf:
        st.download_button(
            label="Download Project Showcase (PDF)",
            data=pdf.read(),
            file_name="RetireQuant_Project_Showcase.pdf",
            mime="application/pdf"
        )
    st.header("Baseline findings")
    st.caption("Saved, verified 10,000-path study · ₹200 lakh corpus · ₹10 lakh initial annual expense · seed 42")
    horizon=st.select_slider("Study horizon (years)",options=[25,30,35,40],value=30,key='overview_horizon')
    data=metrics_table(B,horizon)
    cols=st.columns(4)
    for col,(_,r) in zip(cols,data.iterrows()):
        col.metric(r.Strategy,f"{r['Funding success (%)']:.2f}%",help="Cumulative funding success under this model; not actual odds.")
        col.caption(f"Median real balance: ₹{r['Median real balance (₹ L)']:,.2f} L")
    l,r=st.columns([1,1])
    with l:
        st.subheader("Funding success")
        st.altair_chart(bar(data,'Funding success (%)'),width='stretch')
        st.caption("No annual cash-need shortfall of ₹500 or more by the selected horizon.")
    with r:
        st.subheader("Median remaining purchasing power")
        st.altair_chart(bar(data,'Median real balance (₹ L)'),width='stretch')
        st.caption("Inflation-adjusted, net of accrued model tax; all paths included.")
    st.subheader("Initial portfolio allocations")
    alloc=pd.DataFrame([{'Portfolio':'Strategy 1','Asset':a,'₹ lakh':v} for a,v in [('Equity',100),('Debt',100)]]+
       [{'Portfolio':'Strategy 2','Asset':a,'₹ lakh':v} for a,v in [('Equity',130),('Liquid',30),('Hybrid',40)]])
    st.altair_chart(alt.Chart(alloc).mark_bar(size=35).encode(
        y=alt.Y('Portfolio:N',title=None),x=alt.X('₹ lakh:Q',title='Initial portfolio (₹ lakh)',stack='zero'),
        color=alt.Color('Asset:N',scale=alt.Scale(domain=['Equity','Debt','Liquid','Hybrid'],range=['#326AB0','#A9BBD0','#E4BB74','#0D8179']),legend=alt.Legend(orient='bottom',title=None)),
        tooltip=['Portfolio:N','Asset:N','₹ lakh:Q']).properties(height=105),width='stretch')
    st.info(f"V3 matches S2's average equity exposure including the hybrid component ({B['matched_weight']:.2%}), rather than its direct-only equity allocation ({B['matched_direct_weight']:.2%}). Similar funding rates do not establish a causal advantage of either strategy.")
    st.subheader("Detailed baseline table")
    st.dataframe(fmt_table(data.drop(columns='key'),percentages=[c for c in data if '(%)' in c],money=[c for c in data if '(₹ L)' in c]),hide_index=True,width='stretch')
    download_csv("Download baseline table",data.drop(columns='key'),"baseline_comparison.csv","overview_csv")

elif page=="Fixed scenarios":
    st.header("Sequence-of-returns scenarios")
    a,b=st.columns([1,2])
    with a:
        scen=st.selectbox("Market scenario",list(SCENARIOS),format_func=SCENARIOS.get,index=1,key='scenario')
    with b:
        strategies=st.multiselect("Strategies",['S1','S2','CTRL'],default=['S1','S2','CTRL'],format_func=SHORT_NAMES.get,key='scenario_strategies')
    if not strategies:st.warning("Select at least one strategy.");st.stop()
    data=fixed_scenario(A,scen,strategies)
    cols=st.columns(len(strategies))
    for c,k in zip(cols,strategies):
        x=data[data.strategy==k].sort_values('year')
        c.metric(SHORT_NAMES[k],f"{int((x.shortfall<.005).sum())}/30 years",help="Count of fully funded model years.")
        c.caption(f"Final real balance: ₹{x.iloc[-1].real:,.2f} L")
    st.subheader("Value over time")
    display=data.rename(columns={'year':'Year','real':'Real portfolio (₹ L)','corpus':'Nominal portfolio (₹ L)'})
    series=st.radio("Value units",["Real portfolio (₹ L)","Nominal portfolio (₹ L)"],horizontal=True)
    st.altair_chart(line(display,series,strategies=strategies),width='stretch')
    st.subheader("Cash-flow ledger")
    k=st.selectbox("Inspect strategy",strategies,format_func=SHORT_NAMES.get,key='ledger')
    d=data[data.strategy==k].sort_values('year')
    cash=d[['year','expense','expense_paid','shortfall','tax_paid','tax','corpus','real']].rename(columns={'year':'Year','expense':'Target expense (₹ L)','expense_paid':'Paid expense (₹ L)','shortfall':'Combined shortfall (₹ L)','tax_paid':'Tax paid (₹ L)','tax':'Model tax accrued (₹ L)','corpus':'Nominal corpus (₹ L)','real':'Real corpus (₹ L)'})
    st.dataframe(fmt_table(cash,money=list(cash.columns)[1:]),hide_index=True,width='stretch')
    download_csv("Download full scenario ledger",data,"scenario_ledger.csv","fixed_csv")
    st.caption("Six fixed synthetic scenarios use the same assumptions for each strategy. Early and late crash paths reverse the ordering of the same equity returns.")

elif page=="Monte Carlo":
    st.header("Outcome distributions")
    strategies=st.multiselect("Strategies",list(STRATEGIES),default=list(STRATEGIES),format_func=SHORT_NAMES.get,key='mc_strat')
    if not strategies:st.warning("Select at least one strategy.");st.stop()
    st.subheader("Cumulative cash-need shortfall")
    st.altair_chart(line(depletion_frame(B,40,strategies),'Cash-need shortfall (%)',strategies=strategies,percent=True),width='stretch')
    st.caption("At each year, the proportion of paths that have had at least one combined cash-need shortfall.")
    st.subheader("30-year wealth distribution")
    k=st.selectbox("Inspect uncertainty range",strategies,format_func=SHORT_NAMES.get,key='range')
    bands=bands_frame(B,[k])
    st.altair_chart(range_chart(bands),width='stretch')
    st.caption("Solid line = median; shaded band = 5th to 95th percentile across all paths, not a confidence interval for future wealth.")
    data=metrics_table(B,30,strategies)
    st.dataframe(fmt_table(data.drop(columns='key'),percentages=[c for c in data if '(%)' in c],money=[c for c in data if '(₹ L)' in c]),hide_index=True,width='stretch')
    st.subheader("Risk and withdrawal activity")
    risk=pd.DataFrame([{'Strategy':SHORT_NAMES[k],'Median annual volatility (%)':100*F['behaviour'][k]['volatility'],
       'Median worst annual return (%)':100*F['behaviour'][k]['worst_year'],'Paths with >20% annual loss (%)':100*F['behaviour'][k]['p_loss_over_20'],
       'Median real tax (₹ L)':F['behaviour'][k]['tax_real_med']} for k in strategies if k in F['behaviour']])
    if len(risk):st.dataframe(fmt_table(risk,percentages=[c for c in risk if '(%)' in c],money=['Median real tax (₹ L)']),hide_index=True,width='stretch')
    st.caption("Risk statistics use a 2,000-path subset and funded years before first failure; matched comparator not included in this subset.")

elif page=="Sensitivity":
    st.header("Assumption sensitivity")
    st.caption("54 strategy–case rows, calculated in the original 10,000-path V3 rerun.")
    a,b=st.columns(2)
    with a:group=st.selectbox("Assumption to vary",list(S.group.unique()),key='sens_group')
    with b:metric_label=st.selectbox("Outcome measure",["Funding success (%)","Median real balance (₹ L)","Cash-need shortfall (%)","Real balance below ₹100 L (%)"])
    metric={"Funding success (%)":"success","Median real balance (₹ L)":"real_med","Cash-need shortfall (%)":"depleted","Real balance below ₹100 L (%)":"erosion_end"}[metric_label]
    actual=list(S[S.group==group].strategy.unique())
    s=sensitivity_frame(S,group,actual,metric)
    chart=alt.Chart(s).mark_bar(cornerRadiusTopLeft=3,cornerRadiusTopRight=3).encode(
        x=alt.X('case:N',title=None,sort=list(s.case.unique()),axis=alt.Axis(labelAngle=0,labelLimit=200)),
        xOffset='Strategy:N',y=alt.Y('Metric:Q',title=metric_label,scale=alt.Scale(domain=[0,100]) if '%' in metric_label else alt.Scale(zero=True)),
        color=color_encoding(actual),tooltip=['case:N','Strategy:N',alt.Tooltip('Metric:Q',title=metric_label,format=',.2f')]
    ).properties(height=290)
    st.altair_chart(chart,width='stretch')
    st.dataframe(s[['case','Strategy','Metric']].rename(columns={'case':'Case','Metric':metric_label}).style.format({metric_label:'{:,.2f}'}),hide_index=True,width='stretch')
    download_csv("Download sensitivity dataset",S,"sensitivity.csv","sensitivity_csv")
    st.subheader("Annual versus monthly withdrawal timing")
    timing=pd.DataFrame([{'Strategy':SHORT_NAMES[k],'Annual funding (%)':100*B['metrics'][k]['success'],'Monthly funding (%)':100*F['swp'][k]} for k in ('S1','S2')])
    st.dataframe(fmt_table(timing,percentages=list(timing.columns)[1:]),hide_index=True,width='stretch')
    st.caption("Monthly payments use evenly compounded annual returns. No separate monthly volatility model.")
    st.subheader("Guardrail experiment")
    g=pd.DataFrame([{'Strategy':name,'Funding reduced schedule (%)':100*val['10']['success'],'Average actual spending share (%)':100*val['10']['avg_actual_spend_share']} for name,val in F['guard'].items()])
    st.dataframe(fmt_table(g,percentages=list(g.columns)[1:]),hide_index=True,width='stretch')
    st.warning("Guardrails can reduce scheduled expenses. Funding the reduced schedule is not equivalent to funding the original spending target.")

elif page=="Research laboratory":
    st.header("Research laboratory")
    st.info("Change hypothetical assumptions and run a smaller simulation. This experiment is separate from the published study. It is not a personal retirement calculator; use invented example inputs only.")
    with st.form("experiment_form"):
        a,b,c=st.columns(3)
        with a:
            corpus=st.slider("Hypothetical starting corpus (₹ lakh)",50,500,200,25,key='exp_corpus')
            expense=st.slider("Hypothetical first-year expense (₹ lakh)",2.0,20.0,10.0,.5,key='exp_spending')
            years=st.slider("Model horizon (years)",15,40,30,key='exp_years')
        with b:
            equity=st.slider("Equity geometric-return parameter (%)",6.0,14.0,11.0,.5,key='exp_equity')
            inflation=st.slider("Mean inflation parameter (%)",2.0,10.0,6.0,.5,key='exp_inflation')
            volatility=st.slider("Equity log-volatility parameter (%)",20.0,30.0,20.0,1.0,key='exp_volatility')
        with c:
            paths=st.selectbox("Number of simulated paths",[100,250,500,1000],index=1,key='exp_paths')
            seed=st.selectbox("Random seed",[42,7,123],key='exp_seed')
            timing=st.radio("Withdrawal timing",["Annual","Monthly"],key='exp_timing')
        submitted=st.form_submit_button("Run research experiment",type='primary')
    if submitted:
        params=dict(corpus=float(corpus),expense=float(expense),years=years,equity=equity/100,inflation=inflation/100,volatility=volatility/100,paths=paths,seed=seed,timing=timing.lower())
        try:
            with st.spinner("Running common synthetic paths…"):
                result=run_exp(**params)
            st.session_state['experiment_result']=(params,result)
        except ValueError as e:st.error(str(e))
    if 'experiment_result' in st.session_state:
        params,(summary,curve,bands)=st.session_state['experiment_result']
        st.success(f"Experiment complete · {params['paths']} paths · {params['years']} years · seed {params['seed']} · {params['timing']} withdrawals")
        st.caption(f"Run inputs: ₹{params['corpus']:g} L corpus; ₹{params['expense']:g} L first-year spending; {params['equity']:.1%} return; {params['inflation']:.1%} inflation; {params['volatility']:.1%} volatility. Changes to the form do not affect these outputs until rerun.")
        st.dataframe(fmt_table(summary,percentages=['Funding success (%)'],money=[c for c in summary if '(₹ L)' in c]),hide_index=True,width='stretch')
        st.altair_chart(line(curve,'Cash-need shortfall (%)',strategies=('S1','S2','CTRL'),percent=True),width='stretch')
        k=st.selectbox("Experiment wealth band",list(SHORT_NAMES[k] for k in ('S1','S2','CTRL')),key='exp_band')
        st.altair_chart(range_chart(bands[bands.Strategy==k]),width='stretch')
        download_csv("Download experiment summary",summary,"experiment_summary.csv","exp_csv")
        st.caption("Smaller sample, first N generated paths. Matched control omitted because it would require recalibration. The market generator starts inflation at the selected mean, unlike the saved baseline's 6.17% starting rate.")
    else:
        st.caption("Select research parameters and run the experiment to display outcomes.")

else:
    st.header("Methodology & files")
    st.markdown("""#### Model design
The model is a Python cash-flow ledger: each year applies withdrawals, common market returns, tax accrual, and strategy-specific review rules. Tax lots retain acquisition-month history; losses and cash-need shortfalls are recorded separately. A 5-percentage-point rebalance band is retained for the base control mixes.

#### Quality checks
11 focused V3 unit tests passed, including 1,260 fund-year accounting identities. The saved research run used Python 3.12 and 10,000 paths per case. The sensitivity grid has 54 strategy–case rows.

#### Limitations
- Market paths are synthetic; historical data source discrepancies remain from V2.
- Tax rules, threshold indexing, hybrid exposure, costs and market correlations are simplified.
- The matched comparator averages equity exposure across portfolio-years; it is not a perfect risk match.
- Model results are conditional outcomes, not demonstrated real-world probabilities.
- Monthly withdrawals spread annual returns evenly, rather than simulating genuine monthly markets.

#### Attribution
The project owner formulated the hypothetical scenario and research objectives and ran initial simulations. Claude assisted the initial research and code; ChatGPT assisted project organisation, audit, V3 corrections, reruns and dashboard development. No external peer review or investment recommendation is claimed.
""")
    st.subheader("Download research evidence")
    col1,col2=st.columns(2)
    with col1:
        file_download("V3 research report (PDF)",ROOT/'report'/'RetireQuant_V3_Report.pdf','application/pdf','report')
        file_download("Fixed scenario workbook",RESULTS/'retirement_phase3.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','xlsx3')
        file_download("Monte Carlo workbook",RESULTS/'retirement_phase4.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','xlsx4')
    with col2:
        file_download("Google Colab notebook",ROOT/'notebooks'/'RetireQuant_V3.ipynb','application/json','notebook')
        file_download("Alternative-rules workbook",RESULTS/'retirement_phase5_complete.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','xlsx5')
        file_download("Baseline JSON",RESULTS/'phase4_base.json','application/json','json')
    with st.expander("V2 versus V3 results"):
        rows=pd.DataFrame([{'Strategy':SHORT_NAMES[k],'V2 funding (%)':100*V2['metrics'][k]['success'],'V3 funding (%)':100*B['metrics'][k]['success']} for k in STRATEGIES])
        st.dataframe(fmt_table(rows,percentages=list(rows.columns)[1:]),hide_index=True,width='stretch')
        st.caption("The matched comparator's definition changed; compare with that qualification.")
st.divider()
st.caption("RetireQuant V3 • Educational, hypothetical, AI-assisted research • No live investment data")
