# Care-Compass

GitHub repository: [akolobulus/Care-Compass](https://github.com/akolobulus/Care-Compass)

**A global health-planning dashboard for understanding capacity pressure, recovery and supply-delivery signals.**

Care-Compass turns complex health-system files into an executive-friendly, plain-English view. It helps planners compare measured patterns, examine Nigeria in peer context, and identify what evidence is still needed before decisions about capacity, essential supplies or resource use can be made.

The prototype brings together complementary datasets without pretending that they form one joined operational record:

- The health-system panel supports cross-country comparisons of hospital access, capacity, workforce, spending and selected health outcomes. Its performance, workforce and spending figures are simulated training data.
- The historical shipment file supports analysis of scheduled versus recorded delivery dates, shipment modes, product groups and recorded freight costs. Its period does not overlap the health-system panel.
- The separate demand file is presented only as unverified scenario data. It has no supplied demand unit or location, and its free-text item descriptions are not documented as a mapping to the medical-item labels.

Every dashboard page shows the simulated-data notice. Every chart names its source and includes the notice. The shipment and demand datasets are kept separate from the simulated health panel; none of the supplied files proves facility stock-outs, expired medicines, clinical waste, unnecessary procurement, utility use or emissions.

## What the prototype does

- Calculates a relative cross-country capacity-strain measure and highlights the most stable and most strained groups.
- Shows Nigeria's yearly measures and comparisons with lower-middle-income peers and the lowest-strain group.
- Tracks emergency access, planned-operation waits, intensive-care occupancy, readmissions, beds, hospital stays, spending, workforce pressure and selected disease measures.
- Summarizes historical delivery timing for all included countries and for Nigeria, with yearly, shipment-mode and product-group views.
- Compares the two shipment CSV versions for record IDs and selected fields, while counting the shared records only once.
- Shows the demand file with its missing unit, missing geography and unclear item-description mapping made explicit.
- Provides a longer executive report, a glossary, source-aware charts and a facts-based question box.
- Evaluates an association model using country-held-out validation. It is labelled **“association model, not a forecast for decisions.”**

## Fit to the Health Track

| Judging area | What Care-Compass demonstrates | Evidence or next step |
|---|---|---|
| Problem relevance and understanding | Connects capacity strain, pandemic recovery, workforce pressure and historical delivery timing to questions faced by health planners and hospital managers. | Add verified facility-level stock, consumption, order, expiry and resource-use records to assess availability, avoidable procurement and environmental impact. |
| Innovation and creativity | Brings country comparisons, a Nigeria trend profile, a longer executive report and a question box grounded in computed facts into one plain-English workflow. | Validate the workflow with planners and extend the evidence model when compatible operational data becomes available. |
| Technical implementation | Reproducible CSV calculations, validated joins, source reconciliation, generated facts and exports, country-held-out model testing and automated Streamlit page checks. | Model validation is exploratory; it is not operational forecasting. Shipment and demand sources are analyzed separately rather than forced into an invalid join. |
| Impact and scalability | Designed as a reusable global comparison and planning prototype, with Nigeria as a focused country profile. | No real-world impact or adoption has been measured. Test with intended users and locally governed data before operational use. |
| User experience and product design | Plain-English labels, a glossary, chart captions, peer context, an executive download and a dedicated supply-and-demand evidence page. | Conduct usability sessions with health planners and hospital managers. |
| Presentation and pitch | This README includes copy-ready submission text, a short pitch script and a slide outline. | Record the video and create and upload the slide deck; neither asset is included in this workspace. |

### What the current evidence can support

The health panel supports comparisons of measured capacity, access, workforce and spending patterns in a simulated scenario. The shipment file supports historical, line-level delivery-timing comparisons and a view of which records include freight-cost values. The demand file supports only descriptive summaries of the values and status labels it contains.

Delivery before or on a scheduled date is not the same as stock being available at a care site. Freight costs are missing from some shipment lines and historical dollar values are not adjusted for inflation. The demand file has no supplied unit or country/facility field. These limits prevent a valid claim about clinical availability, shortages, waste, procurement efficiency or environmental impact.

The data also does not record policy decisions or interventions. The dashboard describes measured patterns and associations; it does not invent policy explanations or claim that one measure caused another. The shipment and demand files are not joined to the health panel because their dates and geographic keys do not support a defensible link.

## Run the prototype

From the project directory:

```bash
pip install -r requirements.txt
python scripts/compute_facts.py
python scripts/train_model.py
pytest -q
streamlit run app/app.py
```

The app runs locally in the browser. The analysis writes `facts.json` and CSV summaries under `exports/`; model training writes `metrics.json` and the saved model under `model/`.

## Hackathon submission answers

### Project information

**Project Name**

```text
Care-Compass
```

**One-line Problem Statement**

```text
Health planners need a clear, comparable way to see where capacity pressure, recovery and supply-delivery reliability appear in available data—and where missing operational evidence blocks action.
```

**Project Description**

```text
Care-Compass is a global health-planning dashboard that turns cross-country health-system measures and historical shipment records into a plain-English planning view. It helps government planners and hospital managers examine pandemic capacity strain, recovery, workforce pressure, hospital resources and supply-delivery timing, with a Nigeria-focused profile and global comparisons. The dashboard calculates yearly trends, peer gaps and an association model that is explicitly not a decision forecast. It compares scheduled and actual delivery dates and reports recorded freight-cost coverage. A separate demand dataset is shown only as unverified scenario evidence because its unit, location and item-description mapping are not supplied. The sources cover different periods and are not merged. The tool highlights where verified facility stock, expiry, waste, utilities and emissions data would support the next planning steps.
```

**Methodology / Project Brief**

```text
Care-Compass builds a repeatable evidence workflow for global health planning. It validates links between health-system performance, country and time records; calculates country comparisons, a relative capacity-strain index, Nigeria's yearly measures, peer gaps and workforce trends; and tests an association model with entire countries held out during validation. A separate historical shipment file is measured from scheduled to actual delivery date and summarized by year, country, shipment mode and product group. The pipeline reconciles its alternate CSV against record IDs and selected fields and counts each shared line once. A demand file is summarized independently with its unknown unit, absent geography and undocumented item-description mapping made explicit. Since the sources do not share compatible time and location keys, the pipeline does not combine them into a single causal or efficiency score. Dashboard charts cite their source and show the simulated-health-data notice. The facts-based chat and executive report quote computed facts, describe associations rather than causes and identify data gaps. The next step is facility-level stock, consumption, order, expiry, waste and utility data to measure availability, over-ordering and environmental impacts.
```

### Pitch and voting assets

**Pitch Video** — required upload

Suggested on-camera script:

```text
Health planners are asked to protect care capacity, improve access and make essential supplies more reliable—often while working with fragmented evidence. Care-Compass gives them a clear, plain-English way to examine those signals across countries, with a focused view of Nigeria.

The dashboard follows hospital access, intensive-care use, waiting times, readmissions, staffing, spending and recovery in the supplied health-system panel. It also examines a separate historical shipment file, comparing scheduled and recorded delivery dates and showing where freight-cost information is missing. A demand file is presented transparently as scenario data because its unit and location are not supplied.

Our key design choice is not to force these sources into a misleading combined score. The health panel is simulated, and the shipment records cover a different period. The dashboard therefore reports patterns and associations, not causes or policy effects. It does not claim to measure stock-outs, expired medicines, waste or emissions.

Care-Compass is a working global planning prototype: it helps decision-makers see the evidence, compare patterns and identify the operational data needed for the next step. With verified facility stock, consumption, purchasing, expiry and resource-use records, this workflow can grow into a stronger tool for availability and resource-efficiency planning.
```

Present the script on camera, keep the finished video within the platform's time limit, and upload an accepted video format.

**Presentation Slides** — required upload

Suggested deck:

- **The planning challenge:** capacity pressure, recovery and essential-supply availability.
- **The solution:** Care-Compass and its intended users.
- **What the evidence shows:** use current charts from the dashboard, keeping the simulated health panel separate from the historical shipment extract.
- **How it works:** calculated facts, cross-country comparisons, country-held-out model evaluation and facts-based chat.
- **Responsible interpretation:** delivery timing is not facility stock; the demand file has no unit or location; associations are not causes.
- **The path to impact:** connect verified facility inventory, consumption, purchasing, expiry, waste, water and energy data, then validate with planners.

Use the live dashboard to verify every figure on the slides and keep the relevant data notice visible.

**Demo Link (Optional)**  
The prototype currently runs locally; there is no public demo URL in this workspace. Publish it through an approved hosting service if judges need browser access.

**GitHub (Optional)**  
Repository URL supplied for this project: [https://github.com/akolobulus/Care-Compass](https://github.com/akolobulus/Care-Compass). The requested local commit can be prepared here; publishing it requires a push from an authorized environment.

**Prototype (Optional)**  
Run the Streamlit app using the instructions above. Main entry point: [`app/app.py`](app/app.py).

### Innovation story

**Biggest technical challenge faced?**

```text
The main challenge was making several datasets useful without implying they describe the same place and time. We validated the health-system joins, reconciled duplicate shipment extracts, counted shared shipment records once and kept unverified demand data separate. We built reports and chat around calculated facts and made missing policy, inventory and environmental evidence visible instead of filling gaps with assumptions.
```

**What would winning mean to the team?**

```text
Winning would help us take Care-Compass from a working prototype to a tool shaped with health planners and hospital managers. We want to build on the global comparisons, connect responsibly governed operational data and help teams ask sharper questions about capacity, supply reliability and resource use. It would recognize a practical, transparent approach to health-system planning.
```

**What inspired this problem choice?**

```text
The Health Track asks how providers can expand capacity, improve essential-supply availability and reduce avoidable waste. We were inspired to make the available evidence easier to interpret while showing where the data stops. By pairing capacity analysis with separate historical delivery signals—and clearly identifying what is still missing—we can help planners focus the next data and improvement work.
```

### POD information

**Team Bio**

```text
A three-person team building a global, plain-English health-planning prototype. Team Lead: Akolo Bulus. Members: Amarachi Grace ONYEABOR and Hettithanthrige Vidun Tharumika Ariyawansha.
```

**POD Members**

- **Akolo Bulus** — Team Lead
- **Amarachi Grace ONYEABOR** — Member
- **Hettithanthrige Vidun Tharumika Ariyawansha** — Member

**LinkedIn profiles (Optional):** Not provided. Add each member's verified profile link if they want it included.

**Team Photo (Optional):** No team photo is present in the workspace.

## Project layout

```text
app/
  app.py
backend/
  chat.py
  report.py
datasets/
  country.csv
  date.csv
  health_system.csv
  fact_health_performance.csv
  workforce.csv
  SCMS Dataset.csv
  Suppy_Chain_Shipment_Data.csv
  medical_dataset.csv
scripts/
  compute_facts.py
  train_model.py
tests/
  test_app.py
  test_chat.py
  test_facts.py
  test_report.py
exports/                 Generated CSV summaries
facts.json               Generated facts used by the app and chat
metrics.json             Generated model validation results
```

## Verification and remaining work

Automated tests cover the expected health-system findings, shipment-source reconciliation, demand-data caveats, chat responses, report content and dashboard page loading. Re-run the commands above after changing any source data.

The following work is needed before treating this as an operational supply-efficiency solution:

- Verify the provenance and intended meaning of the supplied shipment and demand files.
- Obtain current facility-level stock-on-hand, consumption, order, lead-time, stock-out, expiry and disposal records.
- Add comparable water, electricity, clinical-waste and emissions measures if environmental impact is to be assessed.
- Establish compatible location and time keys, data governance and privacy safeguards before linking sources.
- Test the workflow with intended users and evaluate operational impact before making real-world claims.
- Record the pitch video and upload the slide deck required by the submission portal.
