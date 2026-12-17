<p align="center">
  <img src="assets/svg/agronova_hero.svg" alt="AgroNova AI Architecture from Regional Plot Context and Live Weather to Structured What + Why Agronomy Output" width="880"/>
</p>

# AgroNova AI

<p align="center">
  <strong>Regional Smart Farming Assistant with Structured Causal Reasoning and Offline SMS Delivery</strong><br/>
  <sub>SDG 2 Zero Hunger &amp; SDG 13 Climate Action &nbsp;|&nbsp; CRS: Artificial Intelligence &nbsp;|&nbsp; Course: Generative A.I (IDAI103)</sub>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-14532D?style=flat-square&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/Streamlit-Web_App-16A34A?style=flat-square&logo=streamlit&logoColor=white" alt="Streamlit"/>
  <img src="https://img.shields.io/badge/Gemini_API-Flash_%26_Pro-0D9488?style=flat-square&logo=googlegemini&logoColor=white" alt="Gemini API"/>
  <img src="https://img.shields.io/badge/Light_%26_Dark-Theme_Parity-0284C7?style=flat-square" alt="Light Dark Parity"/>
</p>

**Student:** Parth Pravinbhai Gajera | **Candidate Registration No.:** `1000544` | **School:** Aspee Nutan Academy / WACP International

### Runnable Artifacts & Navigation

| Artifact | Purpose | Direct Link |
| :--- | :--- | :--- |
| **Main Web App** | Split-Rail Agronomy Workbench (`Field Advisory Desk`, `15 FA1 Prompts & 6-Country Validation`, `Usage Telemetry & Checklist Audit`) | [app.py](app.py) |
| **Dependencies** | Lean deployment package list (`streamlit`, `google-genai`, `google-generativeai`, `altair`, `pandas`, `requests`) | [requirements.txt](requirements.txt) |
| **Theme Configuration** | Dual Light (`#F4F7F1`) and Forest Obsidian Dark (`#0C140F`) theme parity | [.streamlit/config.toml](.streamlit/config.toml) |
| **Visual Assets** | Downsampled 3D agronomy pillars, farmer personas, and SVG visuals | [assets/](assets/) |
| **Live App URL** | Hosted Streamlit Community Cloud deployment | *Pending final Streamlit Cloud link & partner Welcome hook* |

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 1. Transforming FA1 Ideation into Working Software

AgroNova AI converts the `4`-quadrant FA1 ideation storyboard (`5` core modules and all **`15` prompts `1A` through `5C`**) into an original **Asymmetrical Split-Rail Agronomy Workbench** calibrated for smallholder testing across **India**, **Ghana**, and **Canada**, plus **Kenya**, **Tamil Nadu**, and **Brazil** validation personas.

```mermaid
flowchart LR
    U["Farm Context (Country, Soil, Stage, Scale)"] --> W["5-Day Open-Meteo Forecast"]
    U --> P["Structured Prompt Compiler (1A to 5C)"]
    W --> P
    P --> G["Gemini Engine (3.8 / 4 Series + /v1beta Auto-Discovery)"]
    G --> B["What + Why Bento Cards, Diff View & Altair Weather Chart"]
    B --> S["120-Token Offline SMS + KVK Safety Gate + 5-Point Checklist"]
```

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 2. Output Formatting & Agronomic Reasoning (`What + Why`)

Raw generative paragraphs overwhelm non-technical farmers with conversational filler. Our `build_agronova_prompts()` and `parse_agronova_json()` pipeline enforces a strict JSON schema so Gemini separates every suggestion cleanly before reaching the interface:

1. **Structured Action Cards:** Each card pairs **What to Do** (`<= 18` words) with an explicit causal **Why It Works** explanation tied to soil texture, heat, frost, or moisture conservation.
2. **Canonical Regional Format Benchmark (`Input: "What to grow in Rajasthan in August?"`):**
   - **Pearl Millet (Bajra HHB-67):** Plant in `45 cm` spaced furrows after rain. *Why:* Drought-resistant roots tolerate sandy Aridisol moisture stress above `40 C`.
   - **Cluster Bean (Guar RGC-1038):** Intercrop alongside Bajra rows without heavy urea. *Why:* Ideal for sandy soil, tolerates erratic rainfall, and fixes natural nitrogen.
   - **Green Gram (Moong IPM 2-3):** Seed on lighter strips with crop-residue mulch. *Why:* Quick `60-65` day cycle matures inside short monsoon windows.
3. **Before vs. After Formatting Diff:** An interactive view toggle lets evaluators inspect unformatted prose directly next to AgroNova's cleaned action bullets.
4. **Offline Feature-Phone SMS Digest (`<= 120` Tokens):** Condenses urgent guidance under `80` words with a live token/character meter and one-click `.txt` and `.md` field sheet export.

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 3. Model Validation, Parameter Tuning & Multi-Country Grounding

### Iterative Prompt Optimization (`v1` -> `v2` -> `v3`)

| Version | Design Approach | Observed Weakness | Refinement Applied |
| :--- | :--- | :--- | :--- |
| **`v1`** | Open narrative query from FA1 | Returned generic essays missing sandy-soil limits | Added XML `<FARM_PROFILE>` boundaries & 5-pillar specialization |
| **`v2`** | Standard bullet formatting | Advice listed actions without agronomic causes | Enforced paired `What + Why` causality per item |
| **`v3`** | Strict JSON schema & safety gate | High `temperature=0.9` risked fabricated spray ratios | Defaulted `temperature=0.20`, KVK/MoFA verification gate, & `120`-tok SMS |

### Multi-Region Validation Matrix (`India · Ghana · Canada + Cross-Checks`)

| Pilot Persona | Region & Stress Case | External Agricultural Authority Check | Output & Format Result |
| :--- | :--- | :--- | :--- |
| **Ramesh Patel** | **India** (Rajasthan August Arid Kharif) | [ICAR / CAZRI Jodhpur](https://cazri.icar.gov.in/) | Correct Bajra, Guar, Moong drought trio with clear Aridisol reasoning |
| **Kwame Mensah** | **Ghana** (Northern Region / Tamale Maize) | [Ghana MoFA / CSIR-SARI](https://mofa.gov.gh/) | Morning whorl scouting, local ash/neem IPM, and tied rain-capture ridges |
| **Claire Tremblay** | **Canada** (Southern Ontario `-2 C` Frost) | [AAFC / OMAFRA Ontario](https://www.ontario.ca/page/agriculture-and-food) | Pre-dusk bare soil wetting, spun-bond covers, zero freeze-morning tillage |
| **Amina Wanjiku** | **Kenya** (Kitui Dryland Sorghum Soil) | [KALRO / FAO Drylands](https://www.fao.org/) | Zai pit infiltration and residue mulch matching dry red clay |
| **Kavitha Selvam** | **India** (Thanjavur Paddy Stem Borer) | [TNAU Agritech Portal](https://agritech.tnau.ac.in/) | Neem biological control prioritized before synthetic escalation |
| **Lucas Oliveira** | **Brazil** (Western Bahia Acidic Ferralsol) | [EMBRAPA Cerrado Guide](https://www.embrapa.br/) | Soy + *Brachiaria* cover rotation mitigating `pH 5.2` soil stress |

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 4. Usage Monitoring & 5-Point Feedback Checklist

Every session starts clean (`0` seeded telemetry records) and tracks real queries across:
- **Live Execution Telemetry (`Usage Telemetry & Checklist Audit` tab):** Logs timestamp, pilot country, prompt ID (`1A` to `5C`), active Gemini model (`gemini-3.8-flash`, `gemini-4-hydrogen`, `gemini-4-carbon`, `gemini-4-neon`, `gemini-3.5-flash-lite` via `google-genai` SDK + `/v1beta/models` auto-discovery), temperature, latency, and downloadable `.csv` logs.
- **Interactive 5-Point Quality Evaluation Checklist:** Evaluators rate region specificity, valid `Why` logic, layperson simplicity, conciseness, and dosage safety directly beneath each generated plan.

### Quick Setup
1. Install dependencies: `pip install -r requirements.txt`
2. Add your key in `.env` (`GEMINI_API_KEY=...`) or Streamlit Cloud Secrets (use *Preview Offline Sample* anytime to inspect the full Bento UI without spending API quota).
3. Launch locally: `streamlit run app.py` *(Partner welcome screen hook supported cleanly via `welcome_page.py` / `?view=welcome` + shared `st.session_state["farm_profile"]`).*

<p align="center"><img src="assets/svg/section_divider.svg" alt="" width="780"/></p>

## 5. Application Walkthrough & Verified Screenshots

<p align="center">
  <img src="assets/screenshots/studio_tour.gif" alt="AgroNova AI walkthrough across Light Dashboard, 3D Pillars, Structured What Why Output, Dark Mode, and Prompt Lab" width="760"/>
</p>

| AgroNova Studio (Light `#F4F7F1`) | Structured `What + Why` Output & Altair Matrix |
| :---: | :---: |
| <a href="assets/screenshots/dashboard_light.png"><img src="assets/screenshots/dashboard_light.png" alt="AgroNova AI Light Dashboard" width="420"/></a> | <a href="assets/screenshots/structured_bento_light.png"><img src="assets/screenshots/structured_bento_light.png" alt="AgroNova AI Structured What Why Bento Cards" width="420"/></a> |
| **Forest Obsidian Dark Mode (`#0C140F`)** | **Mobile Responsive View (`412px`)** |
| <a href="assets/screenshots/dashboard_dark.png"><img src="assets/screenshots/dashboard_dark.png" alt="AgroNova AI Dark Mode Dashboard" width="420"/></a> | <a href="assets/screenshots/mobile_responsive.png"><img src="assets/screenshots/mobile_responsive.png" alt="AgroNova AI Mobile Responsive View" width="260"/></a> |
