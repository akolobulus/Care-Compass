# Care-Compass

**An AI-assisted planning dashboard that helps health planners examine resource use in health care (SDG 12): compare capacity pressure, pandemic recovery and supply-delivery signals, and see exactly where the evidence stops.**

GitHub: [akolobulus/Care-Compass](https://github.com/akolobulus/Care-Compass) | Track: Health | Team: Akolo Bulus (lead), Amarachi Grace Onyeabor, Hettithanthrige Vidun Tharumika Ariyawansha

> **Data notice.** The health-system panel (32 countries, 212 fictional regions, 2018 to 2024) is simulated training data. Country names and reference attributes are real; every performance, workforce and spending figure is not. Nothing here is real-world evidence. The shipment and demand files are separate sources and are never joined to the panel.

---

## At a glance

| Area | Summary |
|---|---|
| Users | Government health planners, hospital managers, health analysts and supply-chain teams |
| Problem | Capacity, recovery and supply evidence sits in separate files and periods. Reconciling it by hand is slow and easy to over-interpret. |
| Solution | A dashboard with validated calculations, a Nigeria peer profile, a shipment-timing view, an executive report and a facts-based question box |
| AI and data | Reproducible calculations, an association model tested with whole countries held out, optional Groq answers grounded in matched facts, and automated tests |
| Optional chat model | `openai/gpt-oss-120b` via Groq; account plan, access and usage limits determine availability and cost |
| SDG 12 link | Tracks resource-use signals and explains what facility data would be needed to measure waste directly |
| Key design choice | Incompatible sources stay separate, and each view says what the evidence can and cannot show |
| Status | Working local Streamlit prototype. Pitch video and slides remain to be produced; real-world impact has not been measured. |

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
| Analyst merges files by hand for each report | Repeatable pipeline: `compute_facts.py` regenerates figures from the supplied CSV files |
| Questions go to an analyst and wait in a queue | Planner asks a plain-English question and gets an answer based on matched computed facts |
| Reports mix measured findings with guesses | Findings are identified as measured patterns, associations or data gaps |
| Missing data is discovered after a decision | Missing stock, expiry, waste, utility and emissions data is identified up front |

### Target users and the questions they ask

| User | Question Care-Compass answers |
|---|---|
| State or federal planner | Which countries were most strained, which recovered, and where does Nigeria sit against lower-middle-income peers? |
| Hospital manager | How did emergency access, waits, intensive-care occupancy and readmissions move, and what does workforce pressure look like? |
| Supply-chain officer | How reliable was historical delivery timing by mode and product group, and how much freight-cost data is missing? |
| Analyst or researcher | Which patterns are associated, and what evidence would be needed to claim more? |

---

## 2. The solution and user journey

1. **Open the executive summary.** Read the headline findings in plain English, each with a source caption and the data notice.
2. **Compare countries.** See the relative capacity-strain measure and the most stable and most strained groups.
3. **Zoom into Nigeria.** Yearly measures, peer gaps (lower-middle-income and lowest-strain group) and workforce trends.
4. **Check resource-use signals.** Compare length of stay, readmissions, intensive-care occupancy and spending without treating them as direct measures of waste.
5. **Check supply evidence.** Historical shipment timing by year, mode and product group, plus the unverified demand file with its gaps stated.
6. **Ask a question.** The question box answers from computed facts and says when the data cannot answer.
7. **Export.** Download the executive report and the CSV summaries for review.

---

## 3. Relevance to SDG 12: responsible consumption and production

**The link.** Health care consumes medicines, consumables, power and water, and generates clinical and pharmaceutical waste. SDG 12 calls for responsible resource use. Care-Compass compares measured capacity, access, workforce and spending signals, and identifies the additional records needed to assess waste. These comparisons do not prove that a resource is being used inefficiently or explain why.

| SDG 12 target | Why it matters in health care | What Care-Compass does today | What it needs to go further |
|---|---|---|---|
| **12.2** Efficient use of natural resources | Beds, staff and budgets are scarce; capacity measures need local context | Compares capacity strain, intensive-care occupancy, length of stay and spending per person, with a Nigeria peer profile | Facility-level utilisation and cost data |
| **12.4** Environmentally sound management of chemicals and wastes | Expired medicines and clinical waste are hazardous and costly | Identifies the stock, expiry and disposal records needed; the current files do not contain them | Verified facility expiry and disposal records |
| **12.5** Reduce waste through prevention and reuse | Readmissions and longer stays can be useful signals for review, but are not necessarily avoidable | Tracks thirty-day readmissions and average hospital stay as indicators to examine, not proof of waste | Cost per episode and clinical-pathway data |
| **12.7** Sustainable public procurement | Delivery timing alone cannot establish procurement quality, stock-outs or waste | Analyses historical delivery timing and freight-cost coverage, with clear limits | Order, lead-time, consumption and stock-on-hand data |

**How it helps in practice**

- **Supports capacity review.** Strain and recovery comparisons help planners see where measured pressure differs. Decisions about beds and staff still require local demand, access and service information.
- **Highlights signals to examine.** Readmissions and length of stay are included as resource-use indicators. The available data cannot determine whether any individual episode or stay was avoidable.
- **Makes evidence limits visible.** Shipment timing is not treated as stock availability, and the dashboard does not claim to prevent over-ordering or waste.
- **Makes waste measurable next.** The dashboard lists the exact records (stock, consumption, expiry, disposal, water, electricity, clinical waste, emissions) required to measure SDG 12 progress directly.

**What we do not claim.** None of the supplied files shows stock-outs, expired medicines, clinical waste, unnecessary procurement, utility use or emissions. Care-Compass reports resource-use signals and defines the data to close the gap; it does not claim to have measured waste.

**Measurement ladder**

| Level | Evidence | Status |
|---|---|---|
| Efficiency signals | Length of stay, readmissions, intensive-care occupancy, spending and delivery timing | Available in the prototype |
| Supply waste | Facility stock-on-hand, consumption, expiry and disposal records | Needed for a pilot |
| Environmental footprint | Water, electricity, clinical waste and emissions | Future data requirement |

SDG 3 (good health and well-being) is the companion goal: using resources responsibly protects capacity for patients.

---

## 4. What is new here (innovation)

- **Evidence boundaries as a feature.** Most dashboards merge everything into one score. Care-Compass deliberately does not combine sources without compatible time and location keys, and shows why. This is a defensible approach for decisions in public health.
- **Fact-grounded question box.** Answers are drawn from `facts.json`, so numbers trace back to a calculation. The chat does not invent figures.
- **Whole-country validation.** The association model is tested by holding out entire countries, a stricter check than random splits, and is explicitly labelled as not a forecast.
- **Source reconciliation built in.** Alternate shipment CSVs are matched by record ID and selected fields, and shared lines are counted once.
- **Nigeria-first, globally comparable.** A focused country profile sits inside a 32-country comparison, so a ministry sees its own position and its peers.

---

## 5. How it works (technical implementation)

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
| `scripts/compute_facts.py` | Validated joins, phase comparisons, strain index, Nigeria peer gaps, shipment timing and reconciliation | `tests/test_facts.py` |
| `scripts/train_model.py` | Association model with countries held out during validation; writes metrics | Model metrics regenerated by the script |
| `backend/chat.py` | Answers from matched computed facts and states data gaps; Groq is optional | `tests/test_chat.py` |
| `backend/report.py` | Builds the executive report | `tests/test_report.py` |
| `app/app.py` | Streamlit pages, glossary and source-aware charts | `tests/test_app.py` |

**Realistic by design.** The calculations and computed-facts chat work without an external service. Groq can optionally provide natural-language answers using `openai/gpt-oss-120b`; only the question and matched calculated facts are sent, never the source CSV files.

---

## 6. What the data shows (simulated scenario)

The following comparisons are generated from `facts.json`. They describe the simulated scenario and are not real-world estimates.

| Measure | Nigeria | Lower-middle-income peer average | Period |
|---|---:|---:|---|
| Intensive-care occupancy change from pre-pandemic period to acute phase | +18.4 percentage points | +16.0 percentage points | Pre-pandemic average compared with 2020 Q2 to 2021 Q3 average |
| Planned operation waiting-time change | +2.9 weeks | +3.1 weeks | 2019 to 2024 |
| Emergency care within four hours change | -10.1 percentage points | -10.0 percentage points | 2019 to 2024 |
| Emergency readmission change within thirty days | -0.7 percentage points | +0.2 percentage points | 2019 to 2024 |

Other calculated signals:

- The association model's average error was 3.32 weeks when tested on countries withheld from training, compared with 3.65 weeks for always guessing the training average. Its score was 0.12. This is an association model, not a decision forecast.
- Across regions, the staff burnout score was highest in 2022 at 72.3, and the vacancy rate was highest that year at 11.1%. Vacancy and burnout were associated (r = 0.58); this does not establish cause.
- The separate historical shipment file covers 2006 to 2015 and 43 countries. Of its dated lines, 88.5% arrived on or before schedule. It does not show whether a health facility had the right stock available.
- The separate demand file has no supplied unit or geographic field. Its records are not verified clinical need and are not joined to the health-system panel.

Patterns to examine, not explanations:

- Nigeria ranked 27 of 32 on the relative strain score, where the ranking compares only the countries in this simulated panel.
- Nigeria's measured emergency access fell while planned waiting time rose between 2019 and 2024. The overall emergency-access change was close to the peer average, while the waiting-time increase was slightly smaller.
- Nigeria's readmission measure moved downward while the peer average moved upward. That contrast does not show why the values changed or whether any admission was avoidable.
- Intensive-care occupancy rose sharply between the pre-pandemic and acute-phase averages in Nigeria. This is a measured change, not evidence about the actions taken or the cause.
- Delivery timing, demand records and the simulated health panel cover different periods and do not share reliable location keys. They are reported separately rather than combined into a supply-efficiency score.

---

## 7. Impact and scalability

**Who could benefit**

- Direct users are planners and managers at ministries, state health boards, hospital groups and development partners. Patients may benefit if future pilots show that better evidence improves planning decisions.
- The health comparison contains country reference attributes, but no real-world impact or adoption has been measured.

**Why it scales**

- Schema-driven: another country or region could be supported after its data structure, definitions and governance are reviewed in a pilot.
- Evidence boundaries scale trust: each new data source is added with its own caveats instead of an unsafe merge.
- Low cost: open-source stack, runs locally, can be hosted on any standard service.

**Measurable impact (pilot plan)**

| Metric | How we would measure it |
|---|---|
| Time to produce a planning brief | Minutes taken by a planner with and without Care-Compass in a usability session |
| Question coverage | Share of planner questions answered correctly from computed facts |
| Data gaps closed | Facility-level fields (stock, expiry, disposal) connected after a pilot |
| SDG 12 indicators | Readmission rate and length of stay; later, expired-stock share and clinical waste per bed day |
| Decisions informed | Planning decisions that cite dashboard evidence |

No real-world impact or adoption has been measured yet. These are the planned measures for a pilot with intended users and governed local data.

**Roadmap**

1. Usability sessions with planners and hospital managers.
2. Connect facility stock, consumption, order, lead-time, expiry and disposal records for one state.
3. Add water, electricity, clinical-waste and emissions measures for environmental impact.
4. Publish a hosted demo and extend to state and facility levels.

---

## 8. User experience

- Plain-English labels, a glossary, chart captions and a simulated-data notice on every page.
- A logical flow from summary to comparison to Nigeria to supply evidence to questions to export.
- Honest empty states: when data cannot answer, the page says so.
- Next step: usability sessions with health planners and hospital managers.

---

## 9. Try it in three minutes

```
pip install -r requirements.txt
python scripts/compute_facts.py
python scripts/train_model.py
pytest -q
streamlit run app/app.py
```

For Groq, configure `GROQ_API_KEY` and `GROQ_MODEL=openai/gpt-oss-120b` in the workspace-root `.env` file. `.env.example` contains the settings; `.env` is ignored by Git and must not be committed. Groq lists this model at $0.15 per million input tokens and $0.60 per million output tokens on the Developer plan. The Free plan is $0 but has limits and may not provide access to every model. Confirm the plan and model access in Groq Console before using it. For hosted Streamlit, add both variables to app secrets. The Ask the data page shows the selected model after an answer.

Suggested walkthrough for judges:

1. Executive summary: read the headline findings.
2. Country comparison: find the most strained and most stable groups.
3. Nigeria view: compare Nigeria with its peers.
4. Supply and demand evidence view: note the stated limits.
5. Question box: ask "How has emergency access recovered?" and "Which countries were most strained?"

---

## 10. Judging criteria at a glance

| Criterion (weight) | What Care-Compass shows | Where to look |
|---|---|---|
| Problem relevance and understanding (20%) | Problem tied to SDG 12, named users and a workflow changing from manual reconciliation to repeatable analysis | Sections 1, 2 and 3 |
| Innovation and creativity (20%) | Evidence boundaries, facts-based chat, whole-country validation and source reconciliation | Sections 3 and 4 |
| Technical implementation (20%) | Streamlit prototype, reproducible scripts, tests, validated joins and held-out model | Sections 5 and 9 |
| Impact and scalability (20%) | Cross-country prototype, pilot plan, SDG 12 measurement ladder and measurable success metrics | Sections 3 and 7 |
| User experience and design (10%) | Plain English, glossary, captions, logical journey and honest empty states | Sections 2 and 8 |
| Presentation and pitch (10%) | Two-minute script and slide outline | Section 12 |

---

## 11. Hackathon submission answers (within the portal limits)

**Project Name**

```
Care-Compass
```

**One-line Problem Statement**

```
Health planners cannot compare capacity strain, pandemic recovery and supply-delivery reliability in one clear view, or identify the missing operational data needed to assess waste before acting.
```

**Project Description** (835/1000)

```
Care-Compass is an AI-assisted planning dashboard that supports SDG 12 (responsible consumption and production) in health care. It gives ministries and hospital managers a repeatable alternative to manual spreadsheet comparisons and a plain-English question box grounded in calculated facts. It compares capacity strain across countries, profiles Nigeria against peers, tracks resource-use signals such as length of stay and readmissions, and examines historical shipment timing and freight-cost coverage. A separate demand file is labelled as unverified scenario data. The sources are kept separate where time and location keys do not match. The dashboard identifies stock, expiry, waste and utility data that a future pilot would need; it does not claim to measure waste or change procurement decisions. Health figures are simulated.
```

**Methodology / Project Brief** (1377/1500)

```
1 Validate. Check keys between performance, workforce, country and date tables (212 regions, 28 quarters, 32 countries).
2 Measure. Compute phase comparisons (pre, acute, recovery, post), a relative capacity-strain index, Nigeria yearly trends and peer gaps, and workforce pressure.
3 Model. Fit an association model with whole countries held out during validation, labelled "association model, not a forecast for decisions".
4 Shipments. Measure scheduled versus recorded delivery dates by year, country, mode and product group. Reconcile the alternate CSV by record ID and selected fields, counting shared lines once, and report freight-cost coverage.
5 Demand. Summarise the demand file separately, with unit, location and item mapping marked unknown.
6 SDG 12 signals. Track length of stay, 30-day readmissions, ICU occupancy and spending per person as indicators to review, not direct measures of waste or efficiency. Sources lack compatible time and location keys, so they are not merged into one score. Every chart names its source and shows the simulated-data notice.
7 Explain. The executive report and question box quote only computed facts from facts.json, describe associations not causes, and list data gaps.
8 Verify. Automated tests cover findings, reconciliation, chat, report and page loading.
Next: facility stock, consumption, expiry, waste and utility data.
```

**Biggest technical challenge faced?** (369/500)

```
Joining sources that describe different places and times. We validated every health-panel key, reconciled duplicate shipment extracts counting shared lines once, kept the unverified demand file separate, and tested the model with whole countries held out. The chat and report quote only computed facts, and missing evidence is shown rather than filled with assumptions.
```

**What winning means to the team** (336/500)

```
Winning would take Care-Compass from prototype to pilot. We would test it with health planners and hospital managers, connect governed facility stock, expiry and waste data so SDG 12 progress in healthcare can be measured, and start with Nigerian states. It would back a transparent approach: show the evidence, and show where it stops.
```

**What inspired this problem choice?** (465/500)

```
The Health Track asks how providers can expand capacity, keep essential supplies available and cut avoidable waste. Planners often work from fragmented files with no clear view of what is missing, a pressing reality for health systems like Nigeria's, where our team lead is based. SDG 12 asks for less waste and smarter resource use, yet health planners cannot see either clearly. We wanted a tool that makes evidence easier to read and states where the data stops.
```

**Team Bio** (231/250)

```
Three builders making plain-English health-planning tools. Team Lead Akolo Bulus (software developer, Lagos), with Amarachi Grace Onyeabor and Hettithanthrige Vidun Tharumika Ariyawansha, building Care-Compass for the Health Track.
```

**Demo Link:** none yet. Publish through an approved host if judges need browser access.

**GitHub:** [https://github.com/akolobulus/Care-Compass](https://github.com/akolobulus/Care-Compass)

**Prototype:** run `streamlit run app/app.py` (entry point [`app/app.py`](app/app.py)).

---

## 12. Pitch

### Video script (about 222 words, fits the 2-minute limit)

```
Health planners are asked to expand capacity, keep essential supplies available and cut waste, which is what SDG 12 is about, with evidence scattered across spreadsheets that were never built to talk to each other.

Care-Compass fixes the workflow. In one dashboard, a planner sees which of 32 countries were most strained by the pandemic, which recovered, and how Nigeria compares with its peers: intensive-care occupancy, emergency four-hour access, waiting times, staffing and spending.

Instead of digging through files, they ask a plain-English question and get an answer drawn only from computed facts. No invented numbers.

[Demo: open the Nigeria view, then ask, "How has emergency access recovered?"]

A second view analyses historical shipments, comparing scheduled and actual delivery dates. A demand file appears as unverified scenario data, because it has no unit or location.

Here is our key design choice. We refuse to merge sources that do not belong together. Delivery timing is not stock on a shelf, and the health data is simulated, so Care-Compass shows associations, never causes, and names the data still missing.

This supports SDG 12, responsible consumption. Today it tracks efficiency signals like readmissions and length of stay. Plug in verified stock, expiry and waste records, and the same pipeline measures waste directly, in any health system.

Care-Compass: see the evidence, and see where it stops.
```

Record with faces on camera, show the live dashboard during the bracketed demo line, and keep the file within the portal limit (MP4, MOV, MKV or WEBM).

### Slide outline (PDF or PPT, up to 5MB)

| Slide | Content | Time |
|---|---|---:|
| 1 | The challenge: capacity, supplies and waste, with a verified number from Section 6 | 15s |
| 2 | Target users, the workflow it changes and the SDG 12 link | 15s |
| 3 | Care-Compass in a dashboard screenshot | 15s |
| 4 | Demo or screenshots: country comparison, Nigeria and question box | 30s |
| 5 | How it works: pipeline diagram and tests | 15s |
| 6 | SDG 12: resource-use signals today, waste data needed next and what we refuse to claim | 15s |
| 7 | Pilot measures, roadmap and global potential | 15s |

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