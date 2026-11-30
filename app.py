"""
Nigeria Health System Performance, 2018 to 2024
Streamlit dashboard for the Healthcare Capacity, Supplies and Waste challenge (Track 1: Health).
Prepared by: Akolo Bulus. Policy lens: SDG 12, with SDG 3 links.

SYNTHETIC DATA: performance, workforce and spending figures are simulated for a training scenario.
Do not use these numbers as real-world evidence.

Run:  streamlit run app.py
Put the five CSV files in a folder called data/ next to this file
(or set the HEALTH_DATA_DIR environment variable to that folder).
"""
import os
import re

import numpy as np
import pandas as pd
import streamlit as st

SYNTH = "SYNTHETIC DATA - training scenario, not real-world evidence"
NG = "Nigeria"
DATA_DIR = os.environ.get("HEALTH_DATA_DIR", "data")

st.set_page_config(page_title="Nigeria Health System Performance", layout="wide")


@st.cache_data
def load_data(folder):
    def read(name):
        return pd.read_csv(os.path.join(folder, name), encoding="utf-8-sig")

    country = read("country.csv")
    date = read("date.csv")
    perf = read("fact_health_performance.csv")
    workforce = read("workforce.csv")

    m = (perf.merge(date[["date_id", "year", "year_quarter", "pandemic_phase"]], on="date_id")
             .merge(country[["country_id", "country_name", "who_region", "income_group",
                             "is_eu_member"]], on="country_id"))
    wf = workforce.merge(country[["country_id", "country_name", "income_group", "is_eu_member"]],
                         on="country_id")
    return country, m, wf


@st.cache_data
def build_scores(_m):
    m = _m

    def yr(col, y):
        return m[m.year == y].groupby("country_name")[col].mean()

    s = pd.DataFrame(index=m.country_name.unique())
    s["wait_2019"] = yr("elective_wait_weeks", 2019)
    s["wait_2024"] = yr("elective_wait_weeks", 2024)
    s["wait_change_19_24"] = s.wait_2024 - s.wait_2019
    s["ed_change_19_24"] = yr("ed_4hr_pct", 2024) - yr("ed_4hr_pct", 2019)
    s["icu_surge_2020"] = yr("icu_occupancy_pct", 2020) - yr("icu_occupancy_pct", 2019)
    s["readmission_change_19_24"] = yr("readmission_30d_pct", 2024) - yr("readmission_30d_pct", 2019)
    s["spend_growth_pct"] = (yr("health_spend_per_capita_usd", 2024)
                             / yr("health_spend_per_capita_usd", 2019) - 1) * 100

    def z(x):
        return (x - x.mean()) / x.std()

    s["strain_index"] = (z(s.wait_change_19_24) + z(-s.ed_change_19_24) + z(s.icu_surge_2020)) / 3
    return s.sort_values("strain_index")


# ---------- load ----------
if not os.path.isdir(DATA_DIR):
    st.error(f"Data folder '{DATA_DIR}' not found. Put the five CSV files in a data/ folder next to app.py.")
    st.stop()

try:
    country, m, wf = load_data(DATA_DIR)
except FileNotFoundError as e:
    st.error(f"Missing file: {e.filename}. Expected country.csv, date.csv, fact_health_performance.csv, workforce.csv.")
    st.stop()

scores = build_scores(m)
N = len(scores)
rank_ng = list(scores.index).index(NG) + 1
lmi = country.loc[country.income_group == "Lower middle income", "country_name"].tolist()
peers = [c for c in lmi if c != NG]
eu = country.loc[country.is_eu_member, "country_name"]

# ---------- sidebar ----------
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", [
    "Overview", "Nigeria vs peers", "Who recovered and who struggled",
    "Pandemic and acute care", "Workforce", "Disease trends", "Ask the data", "Policy summary", "Method and limits",
])
st.sidebar.caption("Prepared by Akolo Bulus")
st.sidebar.warning(SYNTH)

# ---------- pages ----------
if page == "Overview":
    st.title("Nigeria health system performance, 2018 to 2024")
    st.caption("Healthcare Capacity, Supplies and Waste (Track 1: Health). Policy lens: SDG 12, with SDG 3 links.")
    st.warning(SYNTH + ". Use this to learn the method. Do not cite these figures in a policy decision.")

    ng = scores.loc[NG]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Nigeria strain rank", f"{rank_ng} of {N}", help="1 is best recovered")
    c2.metric("Elective wait change 2019-2024", f"{ng.wait_change_19_24:+.1f} wks")
    c3.metric("ED 4-hour change 2019-2024", f"{ng.ed_change_19_24:+.1f} pts")
    c4.metric("Readmission change 2019-2024", f"{ng.readmission_change_19_24:+.1f} pts",
              help="Negative is an improvement")

    st.subheader("Headline recommendation")
    st.write("Protect Nigeria's readmission gain and emergency access. Do not commit procurement or capacity "
             "budgets until a supply and waste baseline exists. The dataset has no supply, waste or procurement "
             "columns, so the brief's questions on those topics cannot be answered from it.")

elif page == "Nigeria vs peers":
    st.title("Nigeria against its income-group peers")
    st.write(f"Peers: Lower middle income countries other than Nigeria ({len(peers)} countries).")
    cols = ["wait_change_19_24", "ed_change_19_24", "icu_surge_2020", "readmission_change_19_24", "spend_growth_pct"]
    cmp = pd.DataFrame({"Nigeria": scores.loc[NG, cols], "Peer average": scores.loc[peers, cols].mean()})
    cmp.index = ["Elective wait change (wks)", "ED 4-hour change (pts)", "ICU surge 2020 (pts)",
                 "Readmission change (pts)", "Spending growth 2019-2024 (%)"]
    st.dataframe(cmp.round(2))
    st.caption("Readmissions: negative is an improvement. ICU surge: higher means a bigger rise in 2020.")

    st.subheader("Elective waits, weeks, by year")
    ng_wait = m[m.country_name == NG].groupby("year").elective_wait_weeks.mean()
    peer_wait = m[m.country_name.isin(peers)].groupby("year").elective_wait_weeks.mean()
    st.line_chart(pd.DataFrame({"Nigeria": ng_wait, "Peer average": peer_wait}))

    st.subheader("30-day readmissions (%), by year")
    ng_r = m[m.country_name == NG].groupby("year").readmission_30d_pct.mean()
    peer_r = m[m.country_name.isin(peers)].groupby("year").readmission_30d_pct.mean()
    st.line_chart(pd.DataFrame({"Nigeria": ng_r, "Peer average": peer_r}))
    st.caption(SYNTH)

elif page == "Who recovered and who struggled":
    st.title("Who recovered and who was strained")
    st.write("The strain index averages three standardised measures: the change in elective waits from 2019 to 2024, "
             "the change in ED 4-hour performance (inverted), and the ICU surge in 2020. Higher means more strained. "
             "It describes relative strain. It does not show which policies caused the differences.")
    st.subheader("Strain index by country")
    st.bar_chart(scores[["strain_index"]].sort_values("strain_index"))
    st.subheader("Best recovered")
    st.dataframe(scores.head(5).round(2))
    st.subheader("Most strained")
    st.dataframe(scores.tail(5).iloc[::-1].round(2))

    st.subheader("Elective waits: UK vs EU average")
    uk = m[m.country_name == "United Kingdom"].groupby("year").elective_wait_weeks.mean()
    eu_avg = m[m.country_name.isin(eu)].groupby("year").elective_wait_weeks.mean()
    st.line_chart(pd.DataFrame({"UK": uk, "EU average": eu_avg}))

    st.subheader("Health spending per person: UK vs EU average (USD)")
    uk_s = m[m.country_name == "United Kingdom"].groupby("year").health_spend_per_capita_usd.mean()
    eu_s = m[m.country_name.isin(eu)].groupby("year").health_spend_per_capita_usd.mean()
    st.line_chart(pd.DataFrame({"UK": uk_s, "EU average": eu_s}))

elif page == "Pandemic and acute care":
    st.title("The pandemic shock in acute care")
    phase_order = ["Pre-Pandemic", "Acute Pandemic", "Recovery", "Post-Pandemic"]

    icu = m.groupby(["country_name", "pandemic_phase"]).icu_occupancy_pct.mean().unstack()[phase_order]
    icu_change = (icu["Acute Pandemic"] - icu["Pre-Pandemic"]).sort_values(ascending=False)
    st.subheader("ICU occupancy change, acute vs pre-pandemic (points)")
    st.bar_chart(icu_change)
    st.write(f"Nigeria: {icu_change[NG]:+.1f} points, rank {list(icu_change.index).index(NG)+1} of {len(icu_change)}.")

    st.subheader("ED 4-hour rate by quarter (all countries)")
    ed_q = m.groupby("year_quarter").ed_4hr_pct.mean()
    st.line_chart(ed_q)
    st.write(f"Lowest quarter: {ed_q.idxmin()} at {ed_q.min():.1f}%.")

    st.subheader("Respiratory illness by quarter (all countries, %)")
    st.line_chart(m.groupby("year_quarter").respiratory_illness_pct.mean())
    st.caption(SYNTH)

elif page == "Workforce":
    st.title("Workforce under strain")
    burn = wf.groupby("survey_year").burnout_index.mean()
    vac = wf.groupby("survey_year").vacancy_rate_pct.mean()
    st.subheader("Burnout index and vacancy rate, all regions")
    st.line_chart(pd.DataFrame({"Burnout index": burn, "Vacancy rate (%)": vac}))
    r = wf[["vacancy_rate_pct", "burnout_index"]].corr().iloc[0, 1]
    st.write(f"Burnout peaked in {burn.idxmax()} at {burn.max():.1f}. Correlation between vacancies and burnout across "
             f"region-years: r = {r:.2f}. This is an association, not proof of cause.")

    st.subheader("Nigeria workforce by survey year")
    ng_w = wf[wf.country_name == NG].groupby("survey_year")[
        ["doctors_per_1000", "nurses_per_1000", "vacancy_rate_pct", "burnout_index"]].mean()
    st.dataframe(ng_w.round(2))

elif page == "Disease trends":
    st.title("Long-running disease trends")
    dis = m.groupby(["who_region", "year"])[["cardiovascular_prevalence_pct", "diabetes_prevalence_pct"]].mean()
    st.subheader("Cardiovascular prevalence by WHO region (crude all-age, %)")
    st.line_chart(dis.cardiovascular_prevalence_pct.unstack().T)
    st.subheader("Diabetes prevalence by WHO region (age-adjusted, %)")
    st.line_chart(dis.diabetes_prevalence_pct.unstack().T)
    st.subheader("Recorded cancer incidence by income group (per 100,000)")
    canc = m.groupby(["income_group", "year"]).cancer_incidence_per_100k.mean().unstack().T
    st.line_chart(canc[["High income", "Low income"]])
    st.caption("Cardiovascular and cancer rates are crude all-age rates. Recorded cancer incidence depends on "
               "screening and diagnosis as well as on true disease.")

elif page == "Ask the data":
    st.title("Ask the data")
    st.write("Answers come from the computed results, not from a language model, so they cannot invent figures.")

    icu_change = (m.groupby(["country_name", "pandemic_phase"]).icu_occupancy_pct.mean().unstack()
                  .pipe(lambda d: d["Acute Pandemic"] - d["Pre-Pandemic"]).sort_values(ascending=False))
    ed_q = m.groupby("year_quarter").ed_4hr_pct.mean()
    wait = m.groupby(["country_name", "year"]).elective_wait_weeks.mean().unstack()
    wait_chg = wait[2021] - wait[2019]
    burn = wf.groupby("survey_year").burnout_index.mean()
    r = wf[["vacancy_rate_pct", "burnout_index"]].corr().iloc[0, 1]
    spend = m.groupby(["country_name", "year"]).health_spend_per_capita_usd.mean().unstack()
    uk_sp = spend.loc["United Kingdom"].mean()
    eu_sp = spend.loc[spend.index.isin(eu)].mean().mean()
    canc_c = m.groupby(["income_group", "year"]).cancer_incidence_per_100k.mean().unstack()

    def answer(question):
        t = set(re.findall(r"[a-z0-9]+", question.lower()))
        ng = scores.loc[NG]
        if "nigeria" in t:
            return (f"Nigeria ranks {rank_ng} of {N} on the strain index (1 is best recovered). Elective waits changed "
                    f"{ng.wait_change_19_24:+.1f} weeks from 2019 to 2024, ED 4-hour rate changed "
                    f"{ng.ed_change_19_24:+.1f} points, and ICU occupancy rose {ng.icu_surge_2020:+.1f} points in 2020. "
                    f"30-day readmissions changed {ng.readmission_change_19_24:+.1f} points. ({SYNTH})")
        if t & {"icu", "intensive", "critical"}:
            return (f"ICU occupancy rose most in {icu_change.index[0]} ({icu_change.iloc[0]:+.1f} points) in the acute "
                    f"phase. Nigeria rose {icu_change[NG]:+.1f} points, rank {list(icu_change.index).index(NG)+1} of "
                    f"{len(icu_change)}. ({SYNTH})")
        if t & {"emergency", "ed", "4hr", "trough"}:
            return (f"The ED 4-hour rate across countries was lowest in {ed_q.idxmin()} at {ed_q.min():.1f}%. ({SYNTH})")
        if t & {"wait", "waits", "elective", "backlog"}:
            return (f"Between 2019 and 2021 the median elective wait rose {wait_chg.median():.1f} weeks, and only "
                    f"{(wait_chg.abs() <= 2).sum()} of {len(wait_chg)} countries moved by 2 weeks or less. ({SYNTH})")
        if t & {"burnout", "staff", "vacancy", "vacancies", "workforce"}:
            return (f"Burnout peaked in {burn.idxmax()} at {burn.max():.1f}. Vacancies and burnout are correlated "
                    f"(r = {r:.2f}), an association rather than proof of cause. ({SYNTH})")
        if t & {"spend", "spending", "cost", "funding"}:
            return (f"Over 2018 to 2024, UK health spending averaged ${uk_sp:,.0f} per person per year, against an EU "
                    f"average of ${eu_sp:,.0f}. ({SYNTH})")
        if t & {"cancer", "diabetes", "cardiovascular", "heart"}:
            return ("Cardiovascular and cancer rates are crude all-age rates, so older populations show higher values. "
                    "Diabetes is age-adjusted. Recorded cancer incidence depends on screening and diagnosis. "
                    f"High-income cancer incidence: {canc_c.loc['High income', 2024]:.1f} per 100,000 in 2024. ({SYNTH})")
        return ("I can answer about Nigeria, ICU, emergency department waits, elective waits, burnout and vacancies, "
                "health spending, and disease trends. Try one of those words.")

    q = st.text_input("Your question", placeholder="e.g. How did Nigeria recover compared with others?")
    if q:
        st.success(answer(q))
    st.caption("Suggested: 'What happened to ICU occupancy?', 'Did elective waits recover?', 'When did burnout peak?'")

elif page == "Policy summary":
    st.title("Policy summary")
    st.write("Plain-text summary. Also saved as policy_summary.txt when the notebook is run.")
    path = os.path.join(DATA_DIR, "policy_summary.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            st.text(f.read())
    else:
        st.info("policy_summary.txt not found in the data folder. Run the Colab notebook first and copy the file here.")

elif page == "Method and limits":
    st.title("Method and limits")
    st.markdown("""
- **Data:** five CSV files. Every performance, workforce and spending figure is simulated. Country names and reference attributes are real.
- **Pandemic phases:** from the dataset's date table (acute phase 2020 Q2 to 2021 Q3).
- **Strain index:** average of three standardised measures (elective waits 2019 to 2024, ED 4-hour rate 2019 to 2024 inverted, ICU surge 2020 vs 2019). Higher means more strained.
- **Predictive model:** the notebook trains a gradient boosting model on held-out countries. It is weak (R squared about 0.11) and is not used in this dashboard for recommendations.
- **SDG 12:** the dataset has no supply, waste, procurement or carbon columns. SDG 12 is measured through proxies only (readmissions, length of stay, spending, vacancies).
- **Limits:** associations do not establish cause. No policy variables are present, so no outcome can be attributed to a policy.
""")
    st.warning(SYNTH)
