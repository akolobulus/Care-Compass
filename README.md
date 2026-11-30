# Care-Compass

**An AI-assisted planning dashboard that helps health planners see capacity pressure, pandemic recovery and supply-delivery signals in one place, and see exactly where the evidence stops.**

GitHub: [akolobulus/Care-Compass](https://github.com/akolobulus/Care-Compass) | Track: Health | Team: Akolo Bulus (lead), Amarachi Grace Onyeabor, Hettithanthrige Vidun Tharumika Ariyawansha

> **Data notice.** The health-system panel (32 countries, 212 fictional regions, 2018 to 2024) is simulated training data. Country names and reference attributes are real; every performance, workforce and spending figure is not. Nothing here is real-world evidence. The shipment and demand files are separate sources and are never joined to the panel.

---

## At a glance

| | |
|---|---|
| **Users** | Government health planners (federal and state), hospital managers, health analysts, supply-chain and procurement officers |
| **Problem** | Capacity, recovery and supply evidence sits in separate files and periods. Reconciling it by hand is slow, error-prone and easy to over-interpret |
| **Solution** | One dashboard with validated calculations, a Nigeria peer profile, a shipment-timing view, an executive report and a question box that answers only from computed facts |
| **AI and data** | Reproducible pipeline, association model validated with whole countries held out, fact-grounded question answering, automated tests |
| **Key design choice** | Evidence boundaries: incompatible sources are kept apart and each page says what it can and cannot prove |
| **Status** | Working local prototype (Streamlit). Pitch video and slide deck still to be produced. No real-world impact measured yet |

---

## 1. The problem and who it affects

Health systems must serve more patients while keeping essential supplies available and limiting waste. The pandemic showed how fast that breaks: intensive-care units ran full, emergency targets were missed and waiting lists grew. Every extra unit of capacity also consumes supplies, power and water and creates clinical waste.

Planners trying to respond face three workplace problems:

1. **Fragmented evidence.** Performance panels, shipment records and demand files use different keys, periods and units.
2. **Manual reconciliation.** Stitching them together in spreadsheets is slow and hides errors, such as duplicate shipment lines.
3. **Over-claiming risk.** Delivered on time is not the same as in stock at a clinic, and a correlation is not a cause. Decisions built on those leaps are fragile.

### Why this is an AI-driven workplace transformation problem

The planner's job is to turn scattered data into a defensible decision. Care-Compass changes how that work is done:

| Today | With Care-Compass |
|---|---|
| Analyst merges files by hand, once, for one report | Repeatable pipeline: `compute_facts.py` regenerates every figure from the raw CSVs |
| Questions go to an analyst and wait in a queue | Planner asks a plain-English question and gets an answer quoted from computed facts |
| Reports mix measured findings with guesses | Every statement is a computed fact, an association, or a flagged data gap |
| Missing data is discovered after a decision | Missing data (stock, expiry, waste, utilities, emissions) is listed up front as the next step |

### Target users and the questions they ask

| User | Question Care-Compass answers |
|---|---|
| State or federal planner | Which countries were most strained, which recovered, and where does Nigeria sit against lower-middle-income peers? |
| Hospital manager | How did emergency access, waits, ICU occupancy and readmissions move, and what does workforce pressure look like? |
| Supply-chain officer | How reliable was historical delivery timing by mode and product group, and how much freight-cost data is missing? |
| Analyst or researcher | Which patterns are associated, which are not, and what evidence would be needed to claim more? |

---

## 2. The solution and user journey

1. **Open the executive summary.** Read the headline findings in plain English, each with a source caption and the data notice.
2. **Compare countries.** See the relative capacity-strain measure and the most stable and most strained groups.
3. **Zoom into Nigeria.** Yearly measures, peer gaps (lower-middle-income and lowest-strain group) and workforce trends.
4. **Check supply evidence.** Historical shipment timing by year, mode and product group, plus the unverified demand file with its gaps stated.
5. **Ask a question.** The question box answers from computed facts and says when the data cannot answer.
6. **Export.** Download the executive report and the CSV summaries for review.

---

## 3. What is new here (innovation)

- **Evidence boundaries as a feature.** Most dashboards merge everything into one score. Care-Compass deliberately does not combine sources without compatible time and location keys, and shows why. This is a defensible approach for decisions in public health.
- **Fact-grounded question box.** Answers are drawn from `facts.json`, so numbers trace back to a calculation. The chat does not invent figures.
- **Whole-country validation.** The association model is tested by holding out entire countries, a stricter check than random splits, and is explicitly labelled as not a forecast.
- **Source reconciliation built in.** Alternate shipment CSVs are matched by record ID and selected fields, and shared lines are counted once.
- **Nigeria-first, globally comparable.** A focused country profile sits inside a 32-country comparison, so a ministry sees its own position and its peers.

---

## 4. How it works (technical implementation)

```mermaid
flowchart LR
  A[Health panel CSVs<br/>simulated] --> V[Validate keys and joins]
  S[Shipment CSVs<br/>historical] --> R[Reconcile duplicates<br/>count shared lines once]
  D[Demand CSV<br/>unverified] --> U[Descriptive summary only]
  V --> F[compute_facts.py<br/>facts.json and exports]
  R --> F
  U --> F
  V --> M[train_model.py<br/>country-held-out validation]
  F --> UI[Streamlit dashboard]
  F --> C[Fact-grounded question box]
  F --> P[Executive report]
  M --> UI
```

| Component | What it does | Evidence it works |
|---|---|---|
| `scripts/compute_facts.py` | Validated joins, phase comparisons, strain index, Nigeria peer gaps, shipment timing, reconciliation | `tests/test_facts.py` |
| `scripts/train_model.py` | Association model, whole countries held out, writes `metrics.json` | Metrics file regenerated on each run |
| `backend/chat.py` | Answers from computed facts, states data gaps | `tests/test_chat.py` |
| `backend/report.py` | Longer executive report | `tests/test_report.py` |
| `app/app.py` | Streamlit pages, glossary, source-aware charts | `tests/test_app.py` (page loading) |

**Realistic by design.** CSV in, CSV and JSON out, no external service or paid API required. It runs on a laptop, which matters where connectivity and budgets are limited.

---

## 5. What the data shows (simulated scenario)

Headline patterns from the simulated panel. Cross-check each against the dashboard before presenting.

| Measure | Pre-pandemic | Acute phase | Latest |
|---|---:|---:|---:|
| ICU occupancy (all countries) | 72.3% | 81.8% | 72.0% (2024 Q4) |
| ED 4-hour access | 81.1% | 77.4% | 72.2% (2024 Q4); low of 64.6% in 2022 Q3 |
| Elective wait (weeks) | 9.2 | 15.2 | 11.3 (2024 Q4) |
| Nigeria excess mortality (per 100k per quarter) | -0.6 | 24.0 | 8.4 (post-pandemic phase) |
| Nigeria ED 4-hour access | 77.9% | 73.8% | 67.5% (post-pandemic phase) |

- Emergency flow is the slowest part of the system to heal: ICU pressure returned to baseline on average, while ED 4-hour access is still about 9 points below it.
- Nigeria's simulated spending is about 72 USD per person per year against about 4,781 for the United Kingdom, with 0.40 doctors per 1,000 people. In the simulated data, ICU pressure and staff burnout have eased since their peaks, but emergency access and elective waits have not.
- Across the 32 countries, higher spending and staffing density are associated with smaller elective backlogs (rank correlations about -0.4). Income drives both, so this is an association, not a cause.

---

## 6. Impact and scalability

**Who could benefit**

- The comparison covers 32 countries with a combined population of about 4.9 billion (2023 reference figures), including Nigeria at about 228 million.
- Direct users are planners and managers at ministries, state health boards, hospital groups and development partners. Indirect beneficiaries are the patients their capacity and supply decisions affect.

**Why it scales**

- Schema-driven: any country or region that supplies the same CSV structure should load with minimal changes (to be confirmed in a pilot).
- Evidence boundaries scale trust: each new data source is added with its own caveats instead of an unsafe merge.
- Low cost: open-source stack, runs locally, can be hosted on any standard service.

**Measurable impact (pilot plan)**

| Metric | How we would measure it |
|---|---|
| Time to produce a planning brief | Minutes taken by a planner with and without Care-Compass, in a usability session |
| Question coverage | Share of planner questions answered correctly from computed facts |
| Data gaps closed | Number of facility-level fields (stock, expiry, disposal) connected after the pilot |
| Decisions informed | Planning decisions where the dashboard evidence was cited |

No real-world impact or adoption has been measured yet. These are the planned measures for a pilot with intended users and governed local data.

**Roadmap**

1. Usability sessions with planners and hospital managers.
2. Connect facility stock, consumption, order, lead-time, expiry and disposal records for one state.
3. Add water, electricity, clinical-waste and emissions measures for environmental impact.
4. Publish a hosted demo and extend to state and facility levels.

---

## 7. User experience

- Plain-English labels, a glossary, chart captions and a simulated-data notice on every page.
- A logical flow from summary to comparison to Nigeria to supply evidence to questions to export.
- Honest empty states: when data cannot answer, the page says so.
- Next step: usability sessions with health planners and hospital managers.

---

## 8. Try it in three minutes

```bash
pip install -r requirements.txt
python scripts/compute_facts.py
python scripts/train_model.py
pytest -q
streamlit run app/app.py
```

Suggested walkthrough for judges:

1. Executive summary: read the headline findings.
2. Country comparison: find the most strained and most stable groups.
3. Nigeria view: compare Nigeria with its peers.
4. Supply and demand evidence view: note the stated limits.
5. Question box: ask "How has emergency access recovered?" and "Which countries were most strained?"

---

## 9. Judging criteria at a glance

| Criterion (weight) | What Care-Compass shows | Where to look |
|---|---|---|
| Problem relevance and understanding (20%) | Clear problem, named users and their questions, a workflow that changes from manual reconciliation to repeatable, fact-grounded analysis | Sections 1 and 2 |
| Innovation and creativity (20%) | Evidence boundaries, fact-grounded chat, whole-country validation, built-in source reconciliation | Section 3 |
| Technical implementation (20%) | Working Streamlit prototype, reproducible scripts, tests, validated joins, held-out model | Sections 4 and 8 |
| Impact and scalability (20%) | 32 countries, schema-driven reuse, low cost, a pilot plan with measurable metrics | Section 6 |
| User experience and design (10%) | Plain English, glossary, captions, logical journey, honest empty states | Sections 2 and 7 |
| Presentation and pitch (10%) | Two-minute script and slide outline | Section 11 |

---

## 10. Hackathon submission answers (within the portal limits)

**Project Name**

```
Care-Compass
```

**One-line Problem Statement**

```
Health planners cannot compare capacity strain, pandemic recovery and supply-delivery reliability in one clear view, and cannot tell which operational data is still missing before they act.
```

**Project Description** (930/1000)

```
Care-Compass is an AI-assisted planning dashboard for health ministries and hospital managers. It replaces manual spreadsheet reconciliation with a repeatable pipeline and a plain-English question box that answers only from computed facts. It ranks 32 countries by capacity strain and recovery (ICU occupancy, emergency 4-hour access, elective waits, readmissions, workforce pressure, spending), profiles Nigeria against income-group peers, and analyses historical shipment timing from scheduled versus recorded dates. A separate demand file is shown as unverified scenario data. The sources cover different periods and places, so Care-Compass refuses to merge them into a misleading score and states what each can and cannot prove. It also reports where verified facility stock, expiry, waste and utility data are needed. Health figures are simulated training data. Built with Python and Streamlit, it runs locally and is tested.
```

**Methodology / Project Brief** (1246/1500)

```
1 Validate. Check keys between performance, workforce, country and date tables (212 regions, 28 quarters, 32 countries).
2 Measure. Compute phase comparisons (pre, acute, recovery, post), a relative capacity-strain index, Nigeria yearly trends and peer gaps, and workforce pressure.
3 Model. Fit an association model with whole countries held out during validation, labelled "association model, not a forecast for decisions".
4 Shipments. Measure scheduled versus recorded delivery dates by year, country, mode and product group. Reconcile the alternate CSV by record ID and selected fields, counting shared lines once, and report freight-cost coverage.
5 Demand. Summarise the demand file separately, with unit, location and item mapping marked unknown.
6 Guardrails. Sources lack compatible time and location keys, so they are never merged into one causal or efficiency score. Every chart names its source and shows the simulated-data notice.
7 Explain. The executive report and question box quote only computed facts from facts.json, describe associations not causes, and list data gaps.
8 Verify. Automated tests cover findings, reconciliation, chat, report and page loading.
Next: facility stock, consumption, expiry, waste and utility data.
```

**Biggest technical challenge faced?** (369/500)

```
Joining sources that describe different places and times. We validated every health-panel key, reconciled duplicate shipment extracts counting shared lines once, kept the unverified demand file separate, and tested the model with whole countries held out. The chat and report quote only computed facts, and missing evidence is shown rather than filled with assumptions.
```

**What winning means to the team** (315/500)

```
Winning would let us take Care-Compass from prototype to pilot. We would test it with health planners and hospital managers, connect governed facility-level stock, expiry and resource-use data, and adapt it for Nigerian states first. It would back a transparent approach: show the evidence, and show where it stops.
```

**What inspired this problem choice?** (373/500)

```
The Health Track asks how providers can expand capacity, keep essential supplies available and cut avoidable waste. Planners often work from fragmented files with no clear view of what is missing, a pressing reality for health systems like Nigeria's, where our team lead is based. We wanted a tool that makes evidence easier to read and states plainly where the data stops.
```

**Team Bio** (231/250)

```
Three builders making plain-English health-planning tools. Team Lead Akolo Bulus (software developer, Lagos), with Amarachi Grace Onyeabor and Hettithanthrige Vidun Tharumika Ariyawansha, building Care-Compass for the Health Track.
```

**Demo Link:** none yet. Publish through an approved host if judges need browser access.

**GitHub:** [https://github.com/akolobulus/Care-Compass](https://github.com/akolobulus/Care-Compass)

**Prototype:** run `streamlit run app/app.py` (entry point [`app/app.py`](https://claude.ai/chat/app/app.py)).

---

## 11. Pitch

### Video script (about 207 words, fits the 2-minute limit)

```
Health planners are asked to expand capacity, keep essential supplies available and cut waste, with evidence scattered across spreadsheets that were never built to talk to each other.

Care-Compass fixes the workflow. In one dashboard, a planner sees which of 32 countries were most strained by the pandemic, which recovered, and how Nigeria compares with its peers: intensive-care occupancy, emergency four-hour access, waiting times, staffing and spending.

Instead of digging through files, they ask a plain-English question and get an answer drawn only from computed facts. No invented numbers.

[Demo: open the Nigeria view, then ask, "How has emergency access recovered?"]

A second view analyses historical shipments, comparing scheduled and actual delivery dates. A demand file appears as unverified scenario data, because it has no unit or location.

Here is our key design choice. We refuse to merge sources that do not belong together. Delivery timing is not stock on a shelf, and the health data is simulated, so Care-Compass shows associations, never causes, and names the data still missing.

That honesty is what makes it usable. Plug in verified facility stock, expiry and consumption records, and the same pipeline scales from one country to any health system.

Care-Compass: see the evidence, and see where it stops.
```

Record with faces on camera, show the live dashboard during the bracketed demo line, and keep the file within the portal limit (MP4, MOV, MKV or WEBM).

### Slide outline (PDF or PPT, up to 5MB)

| Slide | Content | Time |
|---|---|---:|
| 1 | The challenge: capacity, supplies and waste, with one striking number from Section 5 | 15s |
| 2 | Who it is for and the workflow it changes (table from Section 1) | 15s |
| 3 | Care-Compass in one screenshot of the dashboard | 15s |
| 4 | Live demo or screenshots: country comparison, Nigeria, question box | 30s |
| 5 | How it works: pipeline diagram and tests | 15s |
| 6 | Evidence boundaries: what we measure and what we refuse to claim | 15s |
| 7 | Impact and scale: 32 countries, pilot metrics, roadmap | 15s |

Check every figure on a slide against the live dashboard, and keep the data notice visible.

---

## Project layout

```
app/app.py                  Streamlit dashboard
backend/chat.py, report.py  Question box and executive report
datasets/                   Health panel, shipment and demand CSVs
scripts/                    compute_facts.py, train_model.py
tests/                      test_app, test_chat, test_facts, test_report
exports/                    Generated CSV summaries
facts.json, metrics.json    Generated facts and model validation
```

## What the evidence can and cannot support

- **Can:** cross-country comparison of capacity, access, workforce and spending patterns in a simulated scenario; historical delivery timing; descriptive summaries of the demand file.
- **Cannot:** facility stock-outs, expired medicines, clinical waste, unnecessary procurement, utility use or emissions. Delivery on schedule is not stock at a care site; freight costs are missing for some lines and not inflation-adjusted; the demand file has no unit or location; the data records no policy interventions, so it cannot say why systems recovered.

## Remaining work

- Verify provenance and meaning of the shipment and demand files.
- Obtain facility-level stock, consumption, order, lead-time, stock-out, expiry and disposal records.
- Add water, electricity, clinical-waste and emissions measures.
- Establish compatible location and time keys, governance and privacy safeguards before linking sources.
- Test with intended users and measure operational impact before making real-world claims.
- Record the pitch video and upload the slides.
